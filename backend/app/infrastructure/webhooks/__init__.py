"""Webhook infrastructure package."""

from app.infrastructure.webhooks.dispatcher import DeliveryResult, WebhookDispatcher

__all__ = ["WebhookDispatcher", "DeliveryResult"]
