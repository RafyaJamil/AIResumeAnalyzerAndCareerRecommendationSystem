"""CLI entry point to verify database connectivity, pgvector, and seed initial catalogs."""

from __future__ import annotations

import asyncio

from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import dispose_db_engine, get_session_factory, init_db_engine
from app.modules.career_recommendation.knowledge_base import seed_career_knowledge_base
from app.modules.learning_plan.resources_catalog import seed_learning_resources


async def seed_all() -> dict[str, object]:
    settings = get_settings()
    init_db_engine(settings)
    session_factory = get_session_factory()
    try:
        async with session_factory() as session:
            ext = (
                await session.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector'"))
            ).scalar_one_or_none()
            table_count = (
                await session.execute(
                    text("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")
                )
            ).scalar_one()
            kb_counts = await seed_career_knowledge_base(session)
            resources_created = await seed_learning_resources(session)
            return {
                "pgvector_extension": ext,
                "public_tables": int(table_count),
                "knowledge_base": kb_counts,
                "resources_created": resources_created,
            }
    finally:
        await dispose_db_engine()


if __name__ == "__main__":
    import json

    print(json.dumps(asyncio.run(seed_all()), indent=2))
