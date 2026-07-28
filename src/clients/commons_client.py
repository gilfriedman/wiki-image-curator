import requests

from src.config import get_config
from src.models import (
    CandidateImage,
    CandidateImages,
    Coordinates,
    DiscoveryAttempt,
    DiscoveryStrategy,
)

API_URL = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "WikiImageCurator/0.1 (educational project; https://github.com/)"
REQUEST_TIMEOUT_SECONDS = 15
FETCH_LIMIT = 50
GEOSEARCH_RADIUS_METERS = 500


def discover_candidates(
    commons_category: str | None,
    search_terms: list[str],
    coordinates: Coordinates | None,
) -> CandidateImages:
    attempts: list[DiscoveryAttempt] = []
    by_url: dict[str, CandidateImage] = {}

    _merge(_try_category(commons_category, attempts), DiscoveryStrategy.COMMONS_CATEGORY, by_url)
    _merge(_try_text_search(search_terms, attempts), DiscoveryStrategy.TEXT_SEARCH, by_url)
    _merge(_try_geosearch(coordinates, attempts), DiscoveryStrategy.GEOSEARCH, by_url)

    return CandidateImages(attempts=attempts, images=list(by_url.values()))


def _merge(
    images: list[CandidateImage],
    strategy: DiscoveryStrategy,
    by_url: dict[str, CandidateImage],
) -> None:
    for image in images:
        existing = by_url.get(image.description_url)
        if existing is None:
            image.sources = [strategy]
            by_url[image.description_url] = image
        elif strategy not in existing.sources:
            existing.sources.append(strategy)


def _try_category(
    commons_category: str | None, attempts: list[DiscoveryAttempt]
) -> list[CandidateImage]:
    if not commons_category:
        attempts.append(
            DiscoveryAttempt(
                strategy=DiscoveryStrategy.COMMONS_CATEGORY,
                query=None,
                succeeded=False,
                count=0,
                note="entity has no Commons category (P373)",
            )
        )
        return []

    images = _from_category(commons_category)
    attempts.append(
        DiscoveryAttempt(
            strategy=DiscoveryStrategy.COMMONS_CATEGORY,
            query=f"Category:{commons_category}",
            succeeded=bool(images),
            count=len(images),
            note=None,
        )
    )
    return images


def _try_text_search(
    search_terms: list[str], attempts: list[DiscoveryAttempt]
) -> list[CandidateImage]:
    if not search_terms:
        attempts.append(
            DiscoveryAttempt(
                strategy=DiscoveryStrategy.TEXT_SEARCH,
                query=None,
                succeeded=False,
                count=0,
                note="no search terms available",
            )
        )
        return []

    images = _from_text_search(search_terms)
    attempts.append(
        DiscoveryAttempt(
            strategy=DiscoveryStrategy.TEXT_SEARCH,
            query=" | ".join(search_terms),
            succeeded=bool(images),
            count=len(images),
            note=None,
        )
    )
    return images


def _try_geosearch(
    coordinates: Coordinates | None, attempts: list[DiscoveryAttempt]
) -> list[CandidateImage]:
    if coordinates is None:
        attempts.append(
            DiscoveryAttempt(
                strategy=DiscoveryStrategy.GEOSEARCH,
                query=None,
                succeeded=False,
                count=0,
                note="entity has no coordinates",
            )
        )
        return []

    images = _from_geosearch(coordinates)
    attempts.append(
        DiscoveryAttempt(
            strategy=DiscoveryStrategy.GEOSEARCH,
            query=f"{coordinates.latitude:.5f}, {coordinates.longitude:.5f} "
            f"(r={GEOSEARCH_RADIUS_METERS}m)",
            succeeded=bool(images),
            count=len(images),
            note=None,
        )
    )
    return images


def _from_geosearch(coordinates: Coordinates) -> list[CandidateImage]:
    return _query_candidates(
        {
            "generator": "geosearch",
            "ggscoord": f"{coordinates.latitude}|{coordinates.longitude}",
            "ggsradius": str(GEOSEARCH_RADIUS_METERS),
            "ggsnamespace": "6",
            "ggslimit": str(FETCH_LIMIT),
        }
    )


def _from_category(commons_category: str) -> list[CandidateImage]:
    return _query_candidates(
        {
            "generator": "categorymembers",
            "gcmtitle": f"Category:{commons_category}",
            "gcmtype": "file",
            "gcmlimit": str(FETCH_LIMIT),
        }
    )


def _from_text_search(search_terms: list[str]) -> list[CandidateImage]:
    images: list[CandidateImage] = []
    seen: set[str] = set()
    for term in search_terms:
        for image in _search_files(term):
            if image.description_url not in seen:
                seen.add(image.description_url)
                images.append(image)
    return images


def _search_files(term: str) -> list[CandidateImage]:
    return _query_candidates(
        {
            "generator": "search",
            "gsrsearch": term,
            "gsrnamespace": "6",
            "gsrlimit": str(FETCH_LIMIT),
        }
    )


def _query_candidates(generator_params: dict) -> list[CandidateImage]:
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "prop": "imageinfo|coordinates",
        "iiprop": "url|size|mime",
        **generator_params,
    }
    response = requests.get(
        API_URL,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    pages = response.json().get("query", {}).get("pages", [])
    return [candidate for page in pages if (candidate := _to_candidate(page))]


def _allowed_mime_types() -> set[str]:
    return set(get_config().commons.photo_mime_types)


def _to_candidate(page: dict) -> CandidateImage | None:
    image_info = page.get("imageinfo")
    if not image_info:
        return None
    info = image_info[0]
    mime = info.get("mime", "")
    if mime not in _allowed_mime_types():
        return None
    return CandidateImage(
        filename=page["title"],
        image_url=info["url"],
        description_url=info["descriptionurl"],
        width=info.get("width"),
        height=info.get("height"),
        mime=mime,
        coordinates=_to_coordinates(page),
    )


def _to_coordinates(page: dict) -> Coordinates | None:
    coordinates = page.get("coordinates")
    if not coordinates:
        return None
    first = coordinates[0]
    return Coordinates(latitude=first["lat"], longitude=first["lon"])
