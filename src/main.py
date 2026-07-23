import sys

from src.clients.wikipedia_client import ArticleNotFoundError, fetch_article
from src.models import ArticleInfo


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


def print_article(article: ArticleInfo) -> None:
    print(f"Title:          {article.title}")
    print(f"Page ID:        {article.page_id}")
    print(f"URL:            {article.url}")
    print(f"Wikidata ID:    {article.wikidata_id or '(none)'}")
    print(f"Lead image:     {'yes' if article.has_lead_image else 'no'}")
    print(f"Summary:        {article.summary}")


if __name__ == "__main__":
    main()
