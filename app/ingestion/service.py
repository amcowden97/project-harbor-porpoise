"""Command-line entry point for the standalone ingestion worker."""

import asyncio
import logging

from app.config import get_settings
from app.database import get_engine
from app.ingestion.database_store import DatabaseVesselStore
from app.ingestion.manager import IngestionManager, create_source
from app.logging import configure_logging

logger = logging.getLogger(__name__)


async def run() -> None:
    """Consume the configured source and persist every accepted observation."""

    settings = get_settings()
    configure_logging(settings.logging.level)
    manager = IngestionManager(
        create_source(settings.ingestion),
        DatabaseVesselStore(
            get_engine(),
            expiry_seconds=(
                settings.ingestion.vessel_expiry_seconds
                if settings.ingestion.source == "live"
                else None
            ),
        ),
    )
    await manager.start()
    if manager._task is not None:
        await manager._task
    health = manager.health()
    logger.info("Ingestion worker finished: %s", health)
    if health["status"] == "failed":
        raise RuntimeError(str(health["last_error"]))


if __name__ == "__main__":
    asyncio.run(run())

