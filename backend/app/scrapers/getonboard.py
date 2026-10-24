import argparse
import asyncio
import logging
import os
import re
import time
from datetime import datetime, timezone
from decimal import Decimal
from html import unescape

import httpx

from app.models.job import ExperienceLevel, Source
from app.scrapers.base import BaseScraper
from app.scrapers.schemas import JobData

logger = logging.getLogger(__name__)

API_BASE = "https://www.getonbrd.com/api/v0"
HTTP_TIMEOUT = 30.0
USER_AGENT = "JobPulse/0.1"
MAX_RETRIES = 3
RETRY_BACKOFF = 0.5
MAX_PAGES = 50
PER_PAGE = 120
COUNTRIES = ("CL", "AR", "CO", "MX", "PE", "UY", "ES")

SENIORITY_MAP: dict[str, ExperienceLevel] = {
    "intern": ExperienceLevel.INTERN,
    "junior": ExperienceLevel.JUNIOR,
    "semi senior": ExperienceLevel.MID,
    "senior": ExperienceLevel.SENIOR,
    "lead": ExperienceLevel.LEAD,
    "principal/arch": ExperienceLevel.PRINCIPAL,
}


async def _request(client: httpx.AsyncClient, url: str) -> dict:
    delay = RETRY_BACKOFF
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = await client.get(url)
        except httpx.TransportError:
            if attempt == MAX_RETRIES:
                raise
            logger.warning(
                "Network error on %s (attempt %d/%d)", url, attempt, MAX_RETRIES
            )
        else:
            if response.status_code < 500:
                response.raise_for_status()
                return response.json()
            if attempt == MAX_RETRIES:
                response.raise_for_status()
            logger.warning(
                "Server error %d on %s (attempt %d/%d)",
                response.status_code,
                url,
                attempt,
                MAX_RETRIES,
            )
        await asyncio.sleep(delay)
        delay *= 2
    raise RuntimeError(f"Request failed after {MAX_RETRIES} attempts: {url}")


def _strip_html(text: str | None) -> str | None:
    if text is None:
        return None
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return unescape(text)


def _build_company_map(included: list[dict]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for item in included or []:
        if item.get("type") == "company":
            attrs = item.get("attributes", {})
            mapping[str(item["id"])] = attrs.get("name", str(item["id"]))
    return mapping


class GetOnBoardScraper(BaseScraper):
    source = Source.GETONBOARD

    def __init__(
        self,
        max_pages: int = MAX_PAGES,
        per_page: int = PER_PAGE,
        countries: list[str] | None = None,
    ) -> None:
        self._seniority_map: dict[int, ExperienceLevel] | None = None
        self.max_pages = max_pages
        self.per_page = per_page
        self.countries = countries or list(COUNTRIES)

    def _make_client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=HTTP_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
        )

    async def _load_seniorities(
        self, client: httpx.AsyncClient
    ) -> dict[int, ExperienceLevel]:
        if self._seniority_map is not None:
            return self._seniority_map
        data = await _request(client, f"{API_BASE}/seniorities")
        mapping: dict[int, ExperienceLevel] = {}
        for item in data.get("data", []):
            name: str = (item.get("attributes", {}) or {}).get("name", "")
            level = SENIORITY_MAP.get(name.strip().lower())
            if level is not None:
                mapping[int(item["id"])] = level
        self._seniority_map = mapping
        return mapping

    async def fetch(self) -> list[dict]:
        async with self._make_client() as client:
            await self._load_seniorities(client)

            all_jobs: list[dict] = []
            for country in self.countries:
                all_jobs.extend(await self._fetch_country(client, country))
            return all_jobs

    async def _fetch_country(
        self, client: httpx.AsyncClient, country: str
    ) -> list[dict]:
        jobs: list[dict] = []
        page = 1
        total_pages = 1

        while page <= total_pages:
            if page > self.max_pages:
                logger.warning(
                    "Stopping pagination for %s at max_pages=%d (server reported %d)",
                    country,
                    self.max_pages,
                    total_pages,
                )
                break
            url = (
                f"{API_BASE}/search/jobs?country_code={country}"
                f"&per_page={self.per_page}&page={page}&expand[]=company"
            )
            resp = await _request(client, url)
            company_map = _build_company_map(resp.get("included", []))

            for job in resp.get("data", []):
                company_ref = (
                    (job.get("attributes", {}) or {}).get("company", {}) or {}
                ).get("data") or {}
                company_id = str(company_ref["id"]) if company_ref.get("id") else None
                job["_company_name"] = (
                    company_map.get(company_id) if company_id else None
                )
                jobs.append(job)

            total_pages = resp.get("meta", {}).get("total_pages", 1)
            page += 1

        return jobs

    def parse(self, raw: list[dict]) -> list[dict]:
        return [item for item in raw if item.get("type") == "job"]

    def normalize(self, parsed: list[dict]) -> list[JobData]:
        if self._seniority_map is None:
            raise RuntimeError("Seniorities not loaded; run fetch() first")
        seniority_map = self._seniority_map
        result: list[JobData] = []

        for item in parsed:
            attrs = item.get("attributes", {}) or {}
            links = item.get("links", {}) or {}

            title = (attrs.get("title") or "").strip()
            if not title:
                continue

            company_name = item.get("_company_name")

            published_ts = attrs.get("published_at")
            posted_at = None
            if isinstance(published_ts, (int, float)):
                posted_at = datetime.fromtimestamp(published_ts, tz=timezone.utc)

            seniority_data = (attrs.get("seniority") or {}).get("data") or {}
            seniority_id = seniority_data.get("id")
            experience_level = (
                seniority_map.get(int(seniority_id)) if seniority_id else None
            )

            raw_min = attrs.get("min_salary")
            raw_max = attrs.get("max_salary")

            salary_min = (
                Decimal(str(raw_min)).quantize(Decimal("0.01"))
                if raw_min is not None
                else None
            )
            salary_max = (
                Decimal(str(raw_max)).quantize(Decimal("0.01"))
                if raw_max is not None
                else None
            )

            countries = attrs.get("countries") or []
            remote_modality = attrs.get("remote_modality") or ""
            location_parts = [str(c) for c in countries]
            if remote_modality and remote_modality != "no_remote":
                location_parts.append(remote_modality.replace("_", " ").title())
            location = ", ".join(location_parts) if location_parts else None

            raw_url = links.get("public_url")
            source_url = str(raw_url) if raw_url else None

            description = _strip_html(attrs.get("description"))

            result.append(
                JobData(
                    title=title,
                    company_name=company_name,
                    description=description,
                    location=location,
                    salary_min=salary_min,
                    salary_max=salary_max,
                    currency=None,
                    employment_type=None,
                    experience_level=experience_level,
                    source=Source.GETONBOARD,
                    external_id=str(item["id"]) if item.get("id") else None,
                    source_url=source_url,
                    posted_at=posted_at,
                    raw_data=item,
                )
            )

        return result


def _countries_from_env() -> list[str]:
    raw = os.getenv("GETONBOARD_COUNTRIES", "")
    if not raw:
        return list(COUNTRIES)
    countries = [code.strip().upper() for code in raw.split(",") if code.strip()]
    return countries or list(COUNTRIES)


async def _run() -> None:
    from app.db.session import get_session_factory
    from app.scrapers.service import ScraperService

    scraper = GetOnBoardScraper(countries=_countries_from_env())
    logger.info("Scraping GetOnBoard (countries: %s)...", ", ".join(scraper.countries))
    start = time.perf_counter()

    try:
        data = await scraper.scrape()
    except Exception:
        logger.exception("Scraping failed")
        return

    logger.info("Found: %d", len(data))

    factory = get_session_factory()
    async with factory() as session:
        service = ScraperService(session)
        seen = await service.persist(data)
        deactivated = await service.mark_missing_inactive(Source.GETONBOARD, seen)
        logger.info("Deactivated: %d", deactivated)

    logger.info("Done in %.1f s", time.perf_counter() - start)


async def _loop(interval: int) -> None:  # pragma: no cover - long running loop
    while True:
        await _run()
        logger.info("Sleeping %d s until next run", interval)
        await asyncio.sleep(interval)


def main() -> None:  # pragma: no cover - CLI entry point
    parser = argparse.ArgumentParser(description="GetOnBoard scraper")
    parser.add_argument(
        "--loop",
        action="store_true",
        help="run forever, scraping every --interval seconds",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=3600,
        help="seconds between runs in --loop mode (default: 3600)",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%H:%M:%S",
    )
    if args.loop:
        asyncio.run(_loop(args.interval))
    else:
        asyncio.run(_run())


if __name__ == "__main__":
    main()
