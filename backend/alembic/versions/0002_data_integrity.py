"""data integrity

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-14

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.dedup import compute_dedup_key

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()

    op.alter_column("jobs", "company_id", nullable=True)
    op.alter_column(
        "jobs",
        "raw_data",
        comment=(
            "Uso exclusivo para almacenar la respuesta original del scraper. "
            "No debe utilizarse como fuente principal para consultas de la aplicacion."
        ),
    )
    op.drop_index("ix_jobs_source_scraped_at", table_name="jobs")
    op.create_index("ix_job_source_scraped_at", "jobs", ["source", "scraped_at"])

    bind.execute(
        sa.text(
            """
        WITH ranked AS (
            SELECT id, name,
                   ROW_NUMBER() OVER (PARTITION BY name ORDER BY created_at, id) AS rn
            FROM companies
        ),
        keepers AS (SELECT id, name FROM ranked WHERE rn = 1),
        dupes AS (SELECT id, name FROM ranked WHERE rn > 1)
        UPDATE jobs SET company_id = k.id
        FROM dupes d JOIN keepers k ON k.name = d.name
        WHERE jobs.company_id = d.id
            """
        )
    )
    bind.execute(
        sa.text(
            """
        WITH ranked AS (
            SELECT id,
                   ROW_NUMBER() OVER (PARTITION BY name ORDER BY created_at, id) AS rn
            FROM companies
        )
        DELETE FROM companies WHERE id IN (SELECT id FROM ranked WHERE rn > 1)
            """
        )
    )

    op.drop_index("ix_companies_name", table_name="companies")
    op.create_unique_constraint("uq_companies_name", "companies", ["name"])

    op.add_column("jobs", sa.Column("dedup_key", sa.String(64), nullable=True))

    rows = bind.execute(
        sa.text(
            "SELECT id, source, external_id, source_url, title, company_id, posted_at "
            "FROM jobs ORDER BY created_at, id"
        )
    ).fetchall()

    seen: set[str] = set()
    for row in rows:
        key = compute_dedup_key(
            source=row.source,
            external_id=row.external_id,
            source_url=row.source_url,
            title=row.title,
            company_id=row.company_id,
            posted_at=row.posted_at,
        )
        if key in seen:
            bind.execute(sa.text("DELETE FROM jobs WHERE id = :id"), {"id": row.id})
        else:
            seen.add(key)
            bind.execute(
                sa.text("UPDATE jobs SET dedup_key = :key WHERE id = :id"),
                {"key": key, "id": row.id},
            )

    op.alter_column("jobs", "dedup_key", nullable=False)
    op.create_unique_constraint(
        "uq_job_source_dedup_key", "jobs", ["source", "dedup_key"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_job_source_dedup_key", "jobs", type_="unique")
    op.drop_column("jobs", "dedup_key")
    op.drop_constraint("uq_companies_name", "companies", type_="unique")
    op.create_index("ix_companies_name", "companies", ["name"])
    op.drop_index("ix_job_source_scraped_at", table_name="jobs")
    op.create_index("ix_jobs_source_scraped_at", "jobs", ["source", "scraped_at"])
    op.alter_column("jobs", "raw_data", comment=None)
    op.alter_column("jobs", "company_id", nullable=False)
