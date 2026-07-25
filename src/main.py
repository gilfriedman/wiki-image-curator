import sys

from src.clients.wikipedia_client import ArticleNotFoundError
from src.models import (
    ArticleInfo,
    CandidateImage,
    CandidateImages,
    DiscoveryAttempt,
    DiscoveryStrategy,
    InstanceOf,
    RankedImages,
    WikidataEntity,
)
from src.pipeline import curate

STRATEGY_LABELS = {
    DiscoveryStrategy.COMMONS_CATEGORY: "commons_category",
    DiscoveryStrategy.TEXT_SEARCH: "text_search",
}


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m src.main <article title>")
        sys.exit(1)

    try:
        result = curate(sys.argv[1])
    except ArticleNotFoundError as error:
        print(error)
        sys.exit(1)

    print_article(result.article)
    if result.entity:
        print_entity(result.entity)
    print_candidates(result.candidates)
    print_ranking(result.ranking)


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


def print_candidates(candidates: CandidateImages) -> None:
    print("")
    print("Candidate images (Commons)")
    print("  Strategy attempts:")
    _print_attempts(candidates)
    print(f"  Chosen: {_format_chosen(candidates)}")
    print("")
    for index, image in enumerate(candidates.images, start=1):
        print(f"  {index:>2}. {image.filename}   {_format_dimensions(image)}  {image.mime}")
        print(f"      {_hyperlink(image.description_url, image.description_url)}")


def _print_attempts(candidates: CandidateImages) -> None:
    attempt_by_strategy = {attempt.strategy: attempt for attempt in candidates.attempts}
    for index, strategy in enumerate(DiscoveryStrategy, start=1):
        attempt = attempt_by_strategy.get(strategy)
        label = STRATEGY_LABELS[strategy]
        print(f"    [{index}] {label:<16} {_format_attempt(attempt)}")


def _format_attempt(attempt: DiscoveryAttempt | None) -> str:
    if attempt is None:
        return "(skipped — a previous strategy succeeded)"
    if attempt.query is None:
        return f"→ SKIPPED ({attempt.note})"
    status = "✓ CHOSEN" if attempt.succeeded else "✗ FAILED"
    result_word = "images" if attempt.succeeded else "results"
    return f'"{attempt.query}"   → {attempt.count} {result_word}   {status}'


def _format_chosen(candidates: CandidateImages) -> str:
    if candidates.chosen_strategy is None:
        return "none — no candidate images found"
    label = STRATEGY_LABELS[candidates.chosen_strategy]
    total = _chosen_count(candidates)
    shown = len(candidates.images)
    suffix = f" (showing {shown})" if total > shown else ""
    return f"{label} — {total} candidates{suffix}"


def _chosen_count(candidates: CandidateImages) -> int:
    for attempt in candidates.attempts:
        if attempt.strategy == candidates.chosen_strategy:
            return attempt.count
    return len(candidates.images)


def print_ranking(ranking: RankedImages) -> None:
    print("")
    print("Ranked candidates (rule-based)")
    if not ranking.images:
        print("  (no candidates to rank)")
        return
    for index, item in enumerate(ranking.images, start=1):
        link = _hyperlink(item.image.filename, item.image.image_url)
        print(f"  {index:>2}. [{item.total_score:.2f}] {link}")
        for signal in item.signals:
            print(
                f"        {signal.name:<16} {signal.score:.2f} (w={signal.weight:.2f})"
                f"  {signal.explanation}"
            )


def _hyperlink(label: str, url: str) -> str:
    return f"\033]8;;{url}\033\\{label}\033]8;;\033\\"


def _format_dimensions(image: CandidateImage) -> str:
    if image.width and image.height:
        return f"{image.width}x{image.height}"
    return "?x?"


if __name__ == "__main__":
    main()
