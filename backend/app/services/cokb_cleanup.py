"""
CoKB Lifecycle Management — Cleanup expired per-analysis Qdrant collections.

Retention policy:
- Per-analysis CoKB Qdrant collections are deleted after COKB_RETENTION_DAYS.
- PostgreSQL records (company_documents, company_kpis) are kept for audit.
- Only collections whose analysis was completed/failed AND older than retention period are deleted.

Usage:
  From CLI:      python -m app.services.cokb_cleanup
  From code:     await cleanup_expired_cokb_collections()
  As background: Schedule via cron or FastAPI startup/periodic task
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config import settings
from app.models import Analysis
from app.services.kb_service import KnowledgeBaseService

logger = logging.getLogger(__name__)


async def cleanup_expired_cokb_collections(
    retention_days: int = None,
    dry_run: bool = False,
) -> dict:
    """
    Delete CoKB Qdrant collections for analyses older than the retention period.

    PostgreSQL records (company_documents, company_kpis, company_data_sets)
    are kept for audit — only the Qdrant vector collection is removed.

    Args:
        retention_days: Override default retention period (from settings).
        dry_run: If True, log what would be deleted without actually deleting.

    Returns:
        Summary dict with counts of collections processed/deleted/errors.
    """
    retention = retention_days or settings.COKB_RETENTION_DAYS
    cutoff = datetime.now(timezone.utc) - timedelta(days=retention)

    engine = create_async_engine(settings.DATABASE_URL)
    async_session = async_sessionmaker(engine, class_=AsyncSession)

    kb_service = KnowledgeBaseService()

    summary = {
        "retention_days": retention,
        "cutoff_date": cutoff.isoformat(),
        "candidates": 0,
        "deleted": 0,
        "errors": 0,
        "dry_run": dry_run,
    }

    async with async_session() as db:
        try:
            # Find completed/failed analyses older than cutoff with a dataset
            result = await db.execute(
                select(Analysis)
                .where(
                    Analysis.status.in_(["completed", "failed"]),
                    Analysis.completed_at < cutoff,
                    Analysis.dataset_id.isnot(None),
                )
            )
            analyses = result.scalars().all()
            summary["candidates"] = len(analyses)

            logger.info(
                f"CoKB cleanup: {len(analyses)} candidate analyses "
                f"(retention={retention}d, cutoff={cutoff.date()})"
            )

            for analysis in analyses:
                collection_name = f"{settings.COKB_COLLECTION_PREFIX}{analysis.id}"
                try:
                    if dry_run:
                        logger.info(f"[DRY RUN] Would delete: {collection_name}")
                    else:
                        await kb_service.delete_cokb_collection(analysis.id)
                        logger.info(f"Deleted CoKB collection: {collection_name}")
                    summary["deleted"] += 1
                except Exception as e:
                    logger.error(f"Error deleting {collection_name}: {e}")
                    summary["errors"] += 1

        except Exception as e:
            logger.error(f"CoKB cleanup query failed: {e}", exc_info=True)
        finally:
            await engine.dispose()

    logger.info(
        f"CoKB cleanup complete: {summary['deleted']} deleted, "
        f"{summary['errors']} errors out of {summary['candidates']} candidates"
    )
    return summary


# CLI entry point
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Cleanup expired CoKB Qdrant collections")
    parser.add_argument(
        "--retention-days", type=int, default=None,
        help=f"Override retention period (default: {settings.COKB_RETENTION_DAYS} days)",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Log what would be deleted without actually deleting",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    result = asyncio.run(
        cleanup_expired_cokb_collections(
            retention_days=args.retention_days,
            dry_run=args.dry_run,
        )
    )
    print(f"\nCleanup summary: {result}")
