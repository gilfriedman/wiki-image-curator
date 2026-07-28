from src.models import (
    ArticleInfo,
    CandidateImage,
    CandidateImages,
    DiscoveryAttempt,
    DiscoveryStrategy,
    InstanceOf,
    RankedImage,
    RankedImages,
    SignalScore,
    WikidataEntity,
)
from src.pipeline import CurationResult
from src.report import render_report


def _result(
    images: list[RankedImage],
    entity: WikidataEntity | None = None,
    attempts: list[DiscoveryAttempt] | None = None,
) -> CurationResult:
    return CurationResult(
        article=ArticleInfo(
            title="תל אביב",
            page_id=1,
            url="https://he.wikipedia.org/wiki/Tel_Aviv",
            summary="A city.",
            wikidata_id="Q33935",
            has_lead_image=False,
        ),
        entity=entity,
        candidates=CandidateImages(attempts=attempts or [], images=[]),
        ranking=RankedImages(images=images),
    )


def _ranked_image(
    sources: list[DiscoveryStrategy] | None = None,
) -> RankedImage:
    return RankedImage(
        image=CandidateImage(
            filename="File:Tel Aviv skyline.jpg",
            image_url="https://example.org/img.jpg",
            description_url="https://commons.wikimedia.org/wiki/File:Tel_Aviv_skyline.jpg",
            width=1600,
            height=1200,
            mime="image/jpeg",
            sources=sources or [DiscoveryStrategy.COMMONS_CATEGORY],
        ),
        total_score=0.87,
        signals=[
            SignalScore(name="title_similarity", score=1.0, weight=0.45, explanation="match")
        ],
    )


def test_report_includes_title_and_card():
    html = render_report(_result([_ranked_image()]))

    assert "תל אביב" in html
    assert 'href="https://he.wikipedia.org/wiki/Tel_Aviv"' in html
    assert "Tel Aviv skyline.jpg" in html
    assert "0.87" in html
    assert "Special:FilePath/Tel%20Aviv%20skyline.jpg" in html
    assert "commons.wikimedia.org/wiki/File:Tel_Aviv_skyline.jpg" in html
    assert 'class="source">Commons category</span>' in html


def test_report_shows_multiple_source_badges():
    image = _ranked_image(
        sources=[DiscoveryStrategy.COMMONS_CATEGORY, DiscoveryStrategy.TEXT_SEARCH]
    )
    html = render_report(_result([image]))

    assert 'class="source">Commons category</span>' in html
    assert 'class="source">Text search</span>' in html


def test_report_shows_discovery_summary_per_strategy():
    attempts = [
        DiscoveryAttempt(
            strategy=DiscoveryStrategy.COMMONS_CATEGORY,
            query="Category:Tel Aviv",
            succeeded=True,
            count=50,
            note=None,
        ),
        DiscoveryAttempt(
            strategy=DiscoveryStrategy.TEXT_SEARCH,
            query="Tel Aviv",
            succeeded=True,
            count=67,
            note=None,
        ),
    ]
    html = render_report(_result([_ranked_image()], attempts=attempts))

    assert 'class="discovery"' in html
    assert "Commons category <b>50</b>" in html
    assert "Text search <b>67</b>" in html


def test_report_includes_article_metadata():
    html = render_report(_result([_ranked_image()]))

    assert "Page ID" in html
    assert 'href="https://www.wikidata.org/wiki/Q33935"' in html
    assert "Lead image" in html


def test_report_includes_entity_metadata():
    entity = WikidataEntity(
        entity_id="Q342147",
        label="זכריה",
        english_label="Zechariah",
        description="דף פירושונים",
        aliases=[],
        instance_of=[InstanceOf(id="Q4167410", label="דף פירושונים")],
        coordinates=None,
        image=None,
        commons_category="Zechariah",
    )
    html = render_report(_result([], entity=entity))

    assert "Wikidata entity" in html
    assert "דף פירושונים" in html
    assert "Q4167410" in html
    assert 'href="https://commons.wikimedia.org/wiki/Category:Zechariah"' in html


def test_report_omits_entity_block_when_missing():
    html = render_report(_result([]))
    assert "Wikidata entity" not in html


def test_report_handles_empty_ranking():
    html = render_report(_result([]))
    assert "No candidate images found." in html
