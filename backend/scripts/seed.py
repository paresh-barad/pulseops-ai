#!/usr/bin/env python3
"""
Seed PulseOps AI with demo data via the public API.

Usage:
    python -m scripts.seed
    API_BASE_URL=http://api:8000 python -m scripts.seed

Requires the API to be running and migrations applied.
"""

from __future__ import annotations

import asyncio
import os
import sys
from typing import Any

import httpx

from scripts.sample_data import DEMO_SERVICES, build_demo_dataset

BATCH_SIZE = 100
DEFAULT_API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")


async def wait_for_api(client: httpx.AsyncClient, retries: int = 30) -> None:
    for attempt in range(retries):
        try:
            response = await client.get("/health")
            if response.status_code == 200:
                ready = await client.get("/ready")
                if ready.status_code == 200:
                    print("✓ API is ready")
                    return
        except httpx.HTTPError:
            pass
        print(f"  Waiting for API ({attempt + 1}/{retries})…")
        await asyncio.sleep(2)
    raise RuntimeError("API did not become ready in time")


def _headers() -> dict[str, str]:
    api_key = os.getenv("API_KEY", "")
    if api_key:
        return {"X-API-Key": api_key}
    return {}


async def ingest_batch(client: httpx.AsyncClient, events: list[dict[str, Any]]) -> int:
    total = 0
    for offset in range(0, len(events), BATCH_SIZE):
        chunk = events[offset : offset + BATCH_SIZE]
        response = await client.post(
            "/api/v1/logs/batch",
            json={"events": chunk},
            headers=_headers(),
        )
        response.raise_for_status()
        total += response.json().get("ingested_count", len(chunk))
        print(f"  Ingested {total}/{len(events)} logs…")
    return total


async def trigger_alert_test(client: httpx.AsyncClient, service: str) -> dict[str, Any] | None:
    response = await client.post(
        "/api/v1/alerts/test",
        json={"service": service, "force": True},
        headers=_headers(),
    )
    if response.status_code == 404:
        print(f"  ⚠ Service '{service}' not found — skipping alert test")
        return None
    response.raise_for_status()
    return response.json()


async def main() -> int:
    base_url = DEFAULT_API_BASE.rstrip("/")
    print(f"PulseOps AI — seed script")
    print(f"API: {base_url}\n")

    async with httpx.AsyncClient(base_url=base_url, timeout=60.0) as client:
        await wait_for_api(client)

        print("Generating sample data…")
        events = build_demo_dataset()
        print(f"  {len(events)} events across services: {', '.join(DEMO_SERVICES)}")

        print("Ingesting logs (normal, warning, error spike)…")
        ingested = await ingest_batch(client, events)
        print(f"✓ Ingested {ingested} log events")

        print("Triggering alert workflow for demo incidents…")
        for service in ("auth-service", "payments-api"):
            result = await trigger_alert_test(client, service)
            if result:
                alert = result.get("alert", {})
                incident = result.get("incident", {})
                print(
                    f"  ✓ {service}: alert={alert.get('id', '?')[:8]}… "
                    f"incident={incident.get('id', '?')[:8]}…"
                )

        metrics = await client.get("/api/v1/metrics", params={"window_minutes": 60})
        if metrics.status_code == 200:
            platform = metrics.json().get("platform", {})
            print("\n--- Dashboard snapshot ---")
            print(f"  Total logs:    {platform.get('total_logs', 0)}")
            print(f"  Total errors:  {platform.get('total_errors', 0)}")
            print(f"  Health score:  {platform.get('health_score', 0):.1f}")
            print(f"  Error rate:    {platform.get('error_percentage', 0):.1f}%")

        alerts = await client.get("/api/v1/alerts", params={"limit": 10})
        if alerts.status_code == 200:
            count = len(alerts.json().get("items", []))
            print(f"  Alerts:        {count}")

        print("\n✓ Seed complete. Open http://localhost:5173 to view the dashboard.")
        return 0


if __name__ == "__main__":
    try:
        raise SystemExit(asyncio.run(main()))
    except KeyboardInterrupt:
        raise SystemExit(130)
    except Exception as exc:
        print(f"\n✗ Seed failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
