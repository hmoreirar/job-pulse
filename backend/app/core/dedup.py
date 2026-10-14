import hashlib
import uuid
from datetime import datetime


def compute_dedup_key(
    *,
    source: str,
    external_id: str | None,
    source_url: str | None,
    title: str,
    company_id: uuid.UUID | str | None,
    posted_at: datetime | None,
) -> str:
    if external_id:
        basis = f"external:{source}:{external_id}"
    elif source_url:
        basis = f"url:{source}:{source_url}"
    else:
        posted = posted_at.isoformat() if posted_at is not None else ""
        company = str(company_id) if company_id is not None else ""
        basis = f"content:{source}:{company}:{title}:{posted}"
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()
