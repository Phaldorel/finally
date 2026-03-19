#!/usr/bin/env bash
set -e

CONTAINER_NAME="finally-app"
IMAGE_NAME="finally"

start() {
  # Build if --build flag or image doesn't exist
  if [ "$1" = "--build" ] || ! docker image inspect "$IMAGE_NAME" &>/dev/null; then
    echo "Building Docker image..."
    docker build -t "$IMAGE_NAME" .
  fi

  # Stop existing container if running
  docker rm -f "$CONTAINER_NAME" 2>/dev/null || true

  echo "Starting FinAlly..."
  docker run -d \
    --name "$CONTAINER_NAME" \
    -p 8000:8000 \
    -v finally-data:/app/db \
    --env-file .env \
    "$IMAGE_NAME"

  # Poll health endpoint
  echo "Waiting for app to be ready..."
  for i in $(seq 1 60); do
    if curl -sf http://localhost:8000/api/health &>/dev/null; then
      echo "FinAlly is ready at http://localhost:8000"
      # Open browser
      if command -v open &>/dev/null; then
        open http://localhost:8000
      elif command -v xdg-open &>/dev/null; then
        xdg-open http://localhost:8000
      fi
      exit 0
    fi
    sleep 1
  done
  echo "ERROR: App did not start within 60 seconds"
  exit 1
}

stop() {
  echo "Stopping FinAlly..."
  docker rm -f "$CONTAINER_NAME" 2>/dev/null || echo "Container not running"
  echo "Stopped. Data volume preserved."
}

restart() {
  stop
  start "$@"
}

case "$1" in
  start) start "$2" ;;
  stop) stop ;;
  restart) restart "$2" ;;
  *) echo "Usage: $0 {start|stop|restart} [--build]"; exit 1 ;;
esac
