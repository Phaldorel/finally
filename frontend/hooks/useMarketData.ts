"use client";

import { useState, useEffect, useRef, useCallback } from "react";
import type {
  PriceData,
  PriceHistory,
  PortfolioData,
  ConnectionStatus,
} from "@/types";

const MAX_HISTORY = 300;

export function useMarketData() {
  const [prices, setPrices] = useState<Map<string, PriceData>>(new Map());
  const [priceHistory, setPriceHistory] = useState<
    Map<string, PriceHistory[]>
  >(new Map());
  const [portfolio, setPortfolio] = useState<PortfolioData | null>(null);
  const [connectionStatus, setConnectionStatus] =
    useState<ConnectionStatus>("connecting");
  const eventSourceRef = useRef<EventSource | null>(null);

  const connect = useCallback(() => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
    }

    setConnectionStatus("connecting");
    const es = new EventSource("/api/stream");
    eventSourceRef.current = es;

    es.addEventListener("price", (event) => {
      const data: PriceData = JSON.parse(event.data);
      setPrices((prev) => {
        const next = new Map(prev);
        next.set(data.ticker, data);
        return next;
      });
      setPriceHistory((prev) => {
        const next = new Map(prev);
        const history = next.get(data.ticker) || [];
        const entry: PriceHistory = {
          time: new Date(data.timestamp).getTime() / 1000,
          value: data.price,
        };
        const updated = [...history, entry];
        if (updated.length > MAX_HISTORY) {
          updated.shift();
        }
        next.set(data.ticker, updated);
        return next;
      });
    });

    es.addEventListener("portfolio", (event) => {
      const data: PortfolioData = JSON.parse(event.data);
      setPortfolio(data);
    });

    es.onopen = () => {
      setConnectionStatus("connected");
    };

    es.onerror = () => {
      setConnectionStatus("disconnected");
      es.close();
      setTimeout(() => {
        connect();
      }, 3000);
    };
  }, []);

  useEffect(() => {
    connect();
    return () => {
      eventSourceRef.current?.close();
    };
  }, [connect]);

  return { prices, priceHistory, portfolio, connectionStatus };
}
