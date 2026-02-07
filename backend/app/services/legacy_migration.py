"""
Legacy Data Migration — Migrate existing documents to the dual-KB structure.

This script handles:
1. Moving existing `documents` rows to `company_documents` (CoKB)
2. Re-tagging existing Qdrant points with `kb_type: "cokb"` via payload update

This is a one-time migration, safe to run multiple times (idempotent).

Usage:
  python -m app.services.legacy_migration
  python -m app.services.legacy_migration --dry-run
"""

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config import settings
from app.models import Document, Analysis, CompanyDataSet, CompanyDocument

logger = logging.getLogger(__name__)


async def migrate_legacy_documents(dry_run: bool = False) -> dict:
    """
    Migrate legacy Document rows into CompanyDocument rows.

    For each Analysis that has a document_id but no dataset_id:
    1. Create a CompanyDataSet in 'locked' status
    2. Create a CompanyDocument from the legacy Document
    3. Link the Analysis to the new dataset

    Args:
        dry_run: If True, log what would be done without making changes.

    Returns:
        Summary of migration actions.
    """
    engine = create_async_engine(settings.DATABASE_URL)
    async_session = async_sessionmaker(engine, class_=AsyncSession)

    summary = {
        "analyses_migrated": 0,
        "datasets_created": 0,
        "documents_migrated": 0,
        "skipped": 0,
        "errors": 0,
        "dry_run": dry_run,
    }

    async with async_session() as db:
        try:
            # Find analyses with a document_id but no dataset_id
            result = await db.execute(
                select(Analysis)
                .where(
                    Analysis.document_id.isnot(None),
                    Analysis.dataset_id.is_(None),
                )
            )
            analyses = result.scalars().all()
            logger.info(f"Found {len(analyses)} analyses to migrate")

            for analysis in analyses:
                try:
                    # Fetch the legacy document
                    doc_result = await db.execute(
                        select(Document).where(Document.id == analysis.document_id)
                    )
                    legacy_doc = doc_result.scalar_one_or_none()

                    if not legacy_doc:
                        logger.warning(f"Document {analysis.document_id} not found for analysis {analysis.id}")
                        summary["skipped"] += 1
                        continue

                    if dry_run:
                        logger.info(
                            f"[DRY RUN] Would migrate: analysis={analysis.id[:8]}, "
                            f"doc={legacy_doc.filename or legacy_doc.id[:8]}"
                        )
                        summary["analyses_migrated"] += 1
                        summary["datasets_created"] += 1
                        summary["documents_migrated"] += 1
                        continue

                    # Create a CompanyDataSet
                    dataset = CompanyDataSet(
                        analysis_id=analysis.id,
                        status="locked",
                        mandatory_fields_complete=True,
                        confirmed_at=datetime.now(timezone.utc),
                    )
                    db.add(dataset)
                    await db.flush()  # Get the generated ID

                    # Create a CompanyDocument from the legacy Document
                    company_doc = CompanyDocument(
                        dataset_id=dataset.id,
                        filename=legacy_doc.filename,
                        file_type=legacy_doc.source_type or "pdf",
                        raw_content=legacy_doc.raw_content,
                        extracted_data=legacy_doc.extracted_data,
                        extraction_status=legacy_doc.extraction_status,
                        page_count=legacy_doc.page_count,
                        embedding_status=legacy_doc.embedding_status,
                        embedded_at=legacy_doc.embedded_at,
                    )
                    db.add(company_doc)

                    # Link analysis to dataset
                    analysis.dataset_id = dataset.id

                    summary["analyses_migrated"] += 1
                    summary["datasets_created"] += 1
                    summary["documents_migrated"] += 1

                except Exception as e:
                    logger.error(f"Error migrating analysis {analysis.id}: {e}")
                    summary["errors"] += 1

            if not dry_run:
                await db.commit()
                logger.info("Migration committed to database")

        except Exception as e:
            logger.error(f"Migration query failed: {e}", exc_info=True)
            if not dry_run:
                await db.rollback()
        finally:
            await engine.dispose()

    logger.info(f"Migration complete: {summary}")
    return summary


async def retag_qdrant_points(dry_run: bool = False) -> dict:
    """
    Re-tag existing Qdrant points in the legacy collection with kb_type metadata.

    Points in `pisqui_documents` (legacy single collection) are tagged as
    `kb_type: "cokb"` since they contain user-uploaded company data.

    Args:
        dry_run: If True, log what would be done.

    Returns:
        Summary of re-tagging actions.
    """
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.models import SetPayload

    summary = {
        "points_found": 0,
        "points_tagged": 0,
        "errors": 0,
        "dry_run": dry_run,
    }

    try:
        client = AsyncQdrantClient(
            url=settings.QDRANT_URL,
            api_key=getattr(settings, "QDRANT_API_KEY", None),
        )

        # Check if legacy collection exists
        collections = await client.get_collections()
        existing = [c.name for c in collections.collections]
        legacy_collection = "pisqui_documents"

        if legacy_collection not in existing:
            logger.info(f"Legacy collection '{legacy_collection}' does not exist — nothing to migrate")
            return summary

        # Scroll through all points and update payload
        offset = None
        batch_size = 100
        while True:
            scroll_result = await client.scroll(
                collection_name=legacy_collection,
                limit=batch_size,
                offset=offset,
                with_payload=True,
            )
            points, next_offset = scroll_result

            if not points:
                break

            summary["points_found"] += len(points)

            for point in points:
                # Only tag if not already tagged
                if point.payload.get("kb_type"):
                    continue

                if dry_run:
                    logger.info(f"[DRY RUN] Would tag point {point.id} with kb_type=cokb")
                else:
                    try:
                        await client.set_payload(
                            collection_name=legacy_collection,
                            payload={"kb_type": "cokb"},
                            points=[point.id],
                        )
                    except Exception as e:
                        logger.error(f"Error tagging point {point.id}: {e}")
                        summary["errors"] += 1
                        continue

                summary["points_tagged"] += 1

            offset = next_offset
            if offset is None:
                break

        await client.close()

    except Exception as e:
        logger.error(f"Qdrant re-tagging failed: {e}", exc_info=True)
        summary["errors"] += 1

    logger.info(f"Qdrant re-tagging complete: {summary}")
    return summary


async def run_full_migration(dry_run: bool = False) -> dict:
    """Run both migration steps."""
    logger.info(f"Starting full legacy migration (dry_run={dry_run})")

    db_result = await migrate_legacy_documents(dry_run=dry_run)
    qdrant_result = await retag_qdrant_points(dry_run=dry_run)

    return {
        "database_migration": db_result,
        "qdrant_retagging": qdrant_result,
    }


# CLI entry point
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Migrate legacy documents to dual-KB structure")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Log what would be done without making changes",
    )
    parser.add_argument(
        "--db-only", action="store_true",
        help="Only migrate database rows (skip Qdrant re-tagging)",
    )
    parser.add_argument(
        "--qdrant-only", action="store_true",
        help="Only re-tag Qdrant points (skip database migration)",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)

    if args.db_only:
        result = asyncio.run(migrate_legacy_documents(dry_run=args.dry_run))
    elif args.qdrant_only:
        result = asyncio.run(retag_qdrant_points(dry_run=args.dry_run))
    else:
        result = asyncio.run(run_full_migration(dry_run=args.dry_run))

    print(f"\nMigration result: {result}")
