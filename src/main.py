import sys

from src.clients.wikidata_client import fetch_entity
from src.clients.wikipedia_client import ArticleNotFoundError, fetch_article
from src.models import ArticleInfo, InstanceOf, WikidataEntity


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m src.main <article title>")
        sys.exit(1)

    title = sys.argv[1]
    try:
        article = fetch_article(title)
    except ArticleNotFoundError as error:
        print(error)
        sys.exit(1)

    print_article(article)
    if article.wikidata_id:
        print_entity(fetch_entity(article.wikidata_id))


def print_article(article: ArticleInfo) -> None:
    print(f"Title:          {article.title}")
    print(f"Page ID:        {article.page_id}")
    print(f"URL:            {article.url}")
    print(f"Wikidata ID:    {article.wikidata_id or '(none)'}")
    print(f"Lead image:     {'yes' if article.has_lead_image else 'no'}")
    print(f"Summary:        {article.summary}")


def print_entity(entity: WikidataEntity) -> None:
    print("")
    print("Wikidata entity:")
    print(f"  Label:        {entity.label or '(none)'}")
    print(f"  Description:  {entity.description or '(none)'}")
    print(f"  Aliases:      {', '.join(entity.aliases) or '(none)'}")
    print(f"  Instance of:  {_format_instance_of(entity)}")
    print(f"  Coordinates:  {_format_coordinates(entity)}")
    print(f"  Image (P18):  {entity.image or '(none)'}")
    print(f"  Commons cat:  {entity.commons_category or '(none)'}")


def _format_instance_of(entity: WikidataEntity) -> str:
    if not entity.instance_of:
        return "(none)"
    return ", ".join(_format_instance(item) for item in entity.instance_of)


def _format_instance(item: InstanceOf) -> str:
    if item.label:
        return f"{item.label} ({item.id})"
    return item.id


def _format_coordinates(entity: WikidataEntity) -> str:
    if entity.coordinates is None:
        return "(none)"
    return f"{entity.coordinates.latitude}, {entity.coordinates.longitude}"


if __name__ == "__main__":
    main()
