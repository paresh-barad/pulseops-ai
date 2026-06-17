"""Async webhook dispatcher using httpx."""

from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class DeliveryResult:
    success: bool
    http_status: int | None
    response_body: dict[str, Any] | None
    simulated: bool
    error: str | None = None


class WebhookDispatcher:
    """Dispatches webhook payloads with simulation mode support."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def dispatch(
        self,
        url: str,
        payload: dict[str, Any],
        *,
        headers: dict[str, str] | None = None,
    ) -> DeliveryResult:
        if self._settings.webhook_simulation_mode:
            logger.info("webhook_simulated", url=url)
            return DeliveryResult(
                success=True,
                http_status=None,
                response_body={"simulated": True},
                simulated=True,
            )

        request_headers = {"Content-Type": "application/json", **(headers or {})}

        try:
            async with httpx.AsyncClient(timeout=self._settings.webhook_timeout_seconds) as client:
                response = await client.post(url, json=payload, headers=request_headers)

            body: dict[str, Any] | None = None
            try:
                body = response.json()
            except Exception:
                body = {"raw": response.text[:1000]}

            return DeliveryResult(
                success=response.is_success,
                http_status=response.status_code,
                response_body=body,
                simulated=False,
            )
        except Exception as exc:
            logger.error("webhook_dispatch_failed", url=url, error=str(exc))
            return DeliveryResult(
                success=False,
                http_status=None,
                response_body=None,
                simulated=False,
                error=str(exc),
            )
