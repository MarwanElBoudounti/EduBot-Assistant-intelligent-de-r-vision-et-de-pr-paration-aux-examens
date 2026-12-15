"""Stable names for the n8n integration. HTTP stays in services.n8n."""

from services.n8n import (
    N8NClient,
    N8NError,
    check_connection,
    get_request_status,
    ingest_document,
    send_chat_message,
)

__all__ = [
    "N8NClient",
    "N8NError",
    "check_connection",
    "get_request_status",
    "ingest_document",
    "send_chat_message",
]
