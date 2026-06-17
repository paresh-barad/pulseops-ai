#!/bin/bash
set -e

echo "Waiting for database..."
until python -c "
import asyncio
import os
import sys
from sqlalchemy.ext.asyncio import create_async_engine

async def check():
    url = os.environ.get('DATABASE_URL', '')
    if not url:
        sys.exit(1)
    engine = create_async_engine(url)
    try:
        async with engine.connect() as conn:
            await conn.execute(__import__('sqlalchemy').text('SELECT 1'))
    except Exception:
        sys.exit(1)
    finally:
        await engine.dispose()

asyncio.run(check())
" 2>/dev/null; do
  sleep 2
done

echo "Running database migrations..."
alembic upgrade head

echo "Starting application..."
exec "$@"
