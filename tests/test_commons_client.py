from src.clients.commons_client import _merge
from src.models import CandidateImage, DiscoveryStrategy


def _image(filename: str) -> CandidateImage:
    return CandidateImage(
        filename=filename,
        image_url=f"https://example.org/{filename}",
        description_url=f"https://commons.wikimedia.org/wiki/{filename}",
        width=800,
        height=600,
        mime="image/jpeg",
    )


def test_merge_tags_each_image_with_its_strategy():
    by_url: dict[str, CandidateImage] = {}
    _merge([_image("A.jpg")], DiscoveryStrategy.COMMONS_CATEGORY, by_url)
    _merge([_image("B.jpg")], DiscoveryStrategy.TEXT_SEARCH, by_url)

    images = list(by_url.values())
    assert [image.sources for image in images] == [
        [DiscoveryStrategy.COMMONS_CATEGORY],
        [DiscoveryStrategy.TEXT_SEARCH],
    ]


def test_merge_deduplicates_and_unions_sources():
    by_url: dict[str, CandidateImage] = {}
    _merge([_image("shared.jpg")], DiscoveryStrategy.COMMONS_CATEGORY, by_url)
    _merge([_image("shared.jpg")], DiscoveryStrategy.TEXT_SEARCH, by_url)

    assert len(by_url) == 1
    shared = next(iter(by_url.values()))
    assert shared.sources == [
        DiscoveryStrategy.COMMONS_CATEGORY,
        DiscoveryStrategy.TEXT_SEARCH,
    ]


def test_merge_does_not_duplicate_source_within_a_strategy():
    by_url: dict[str, CandidateImage] = {}
    _merge(
        [_image("x.jpg"), _image("x.jpg")], DiscoveryStrategy.COMMONS_CATEGORY, by_url
    )

    shared = next(iter(by_url.values()))
    assert shared.sources == [DiscoveryStrategy.COMMONS_CATEGORY]
