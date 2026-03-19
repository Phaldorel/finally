import os

from .mock import process_chat_mock
from .service import process_chat


def get_chat_handler():
    """Return the mock or real LLM chat handler based on LLM_MOCK env var."""
    if os.getenv("LLM_MOCK", "false").lower() == "true":
        return process_chat_mock
    return process_chat
