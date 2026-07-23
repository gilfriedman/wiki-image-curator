import requests

from src.models import ArticleInfo

API_URL = "https://he.wikipedia.org/w/api.php"
USER_AGENT = "WikiImageCurator/0.1 (educational project; https://github.com/)"
REQUEST_TIMEOUT_SECONDS = 15
PLACEHOLDER_IMAGE_MARKERS = ("no free image", "replace this image")


class ArticleNotFoundError(Exception):
    def __init__(self, title: str) -> None:
        super().__init__(f'Article not found: "{title}"')
        self.title = title


def fetch_article(title: str) -> ArticleInfo:
    page = _fetch_page(title)
    if page.get("missing"):
        raise ArticleNotFoundError(title)
    return _to_article_info(page)


def _fetch_page(title: str) -> dict:
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "redirects": "1",
        "titles": title,
        "prop": "extracts|pageprops|pageimages|info",
        "exintro": "1",
        "explaintext": "1",
        "ppprop": "wikibase_item",
        "piprop": "name",
        "inprop": "url",
    }
    response = requests.get(
        API_URL,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()["query"]["pages"][0]


def _to_article_info(page: dict) -> ArticleInfo:
    return ArticleInfo(
        title=page["title"],
        page_id=page["pageid"],
        url=page["fullurl"],
        summary=page.get("extract", ""),
        wikidata_id=page.get("pageprops", {}).get("wikibase_item"),
        has_lead_image=_has_real_lead_image(page.get("pageimage")),
    )


def _has_real_lead_image(image_filename: str | None) -> bool:
    if not image_filename:
        return False
    normalized = image_filename.replace("_", " ").lower()
    return not any(marker in normalized for marker in PLACEHOLDER_IMAGE_MARKERS)
