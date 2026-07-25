from src.models import (
    ArticleInfo,
    CandidateImage,
    CandidateImages,
    DiscoveryStrategy,
    RankedImage,
    RankedImages,
    SignalScore,
)
from src.pipeline import CurationResult
from src.report import render_report


def _result(images: list[RankedImage]) -> CurationResult:
    return CurationResult(
        article=ArticleInfo(
            title="תל אביב",
            page_id=1,
            url="https://he.wikipedia.org/wiki/Tel_Aviv",
            summary="A city.",
            wikidata_id="Q33935",
            has_lead_image=False,
        ),
        entity=None,
        candidates=CandidateImages(
            chosen_strategy=DiscoveryStrategy.COMMONS_CATEGORY, attempts=[], images=[]
        ),
        ranking=RankedImages(images=images),
    )


def _ranked_image() -> RankedImage:
    return RankedImage(
        image=CandidateImage(
            filename="File:Tel Aviv skyline.jpg",
            image_url="https://example.org/img.jpg",
            description_url="https://commons.wikimedia.org/wiki/File:Tel_Aviv_skyline.jpg",
            width=1600,
            height=1200,
            mime="image/jpeg",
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


def test_report_handles_empty_ranking():
    html = render_report(_result([]))
    assert "No candidate images found." in html
