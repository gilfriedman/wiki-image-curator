from src.models import (
    ArticleInfo,
    CandidateImage,
    CandidateImages,
    Coordinates,
    DiscoveryStrategy,
    WikidataEntity,
)
from src.ranking import rank_candidates


def _article() -> ArticleInfo:
    return ArticleInfo(
        title="Tel Aviv",
        page_id=1,
        url="https://he.wikipedia.org/wiki/Tel_Aviv",
        summary="A city in Israel.",
        wikidata_id="Q33935",
        has_lead_image=False,
    )


def _entity(coordinates: Coordinates | None = None) -> WikidataEntity:
    return WikidataEntity(
        entity_id="Q33935",
        label="Tel Aviv",
        english_label="Tel Aviv",
        description="city in Israel",
        aliases=["Tel Aviv-Yafo"],
        instance_of=[],
        coordinates=coordinates,
        image=None,
        commons_category="Tel Aviv",
    )


def _image(
    filename: str,
    width: int | None = 1600,
    height: int | None = 1200,
    coordinates: Coordinates | None = None,
) -> CandidateImage:
    return CandidateImage(
        filename=filename,
        image_url=f"https://example.org/{filename}",
        description_url=f"https://example.org/desc/{filename}",
        width=width,
        height=height,
        mime="image/jpeg",
        coordinates=coordinates,
    )


def _wrap(images: list[CandidateImage]) -> CandidateImages:
    return CandidateImages(
        chosen_strategy=DiscoveryStrategy.COMMONS_CATEGORY, attempts=[], images=images
    )


def _signal(item, name: str):
    return next(signal for signal in item.signals if signal.name == name)


def test_title_similarity_rewards_matching_filename():
    images = [_image("File:Random_sunset.jpg"), _image("File:Tel_Aviv_skyline.jpg")]
    ranked = rank_candidates(_wrap(images), _article(), _entity())

    assert ranked.images[0].image.filename == "File:Tel_Aviv_skyline.jpg"
    assert _signal(ranked.images[0], "title_similarity").score == 1.0
    assert _signal(ranked.images[1], "title_similarity").score == 0.0


def test_title_similarity_matches_alias():
    ranked = rank_candidates(_wrap([_image("File:Tel_Aviv-Yafo_beach.jpg")]), _article(), _entity())
    assert _signal(ranked.images[0], "title_similarity").score == 1.0


def test_resolution_is_capped_at_one():
    ranked = rank_candidates(_wrap([_image("x.jpg", width=4000, height=3000)]), _article(), _entity())
    assert _signal(ranked.images[0], "resolution").score == 1.0


def test_low_resolution_scores_below_one():
    ranked = rank_candidates(_wrap([_image("x.jpg", width=400, height=300)]), _article(), _entity())
    assert _signal(ranked.images[0], "resolution").score < 1.0


def test_panorama_is_penalized_on_aspect_ratio():
    square = _image("x.jpg", width=1000, height=1000)
    panorama = _image("y.jpg", width=6000, height=1000)
    ranked = rank_candidates(_wrap([square, panorama]), _article(), _entity())

    square_score = _signal(next(item for item in ranked.images if item.image.filename == "x.jpg"), "aspect_ratio").score
    panorama_score = _signal(next(item for item in ranked.images if item.image.filename == "y.jpg"), "aspect_ratio").score
    assert square_score == 1.0
    assert panorama_score < square_score


def test_geo_signal_absent_without_coordinates():
    ranked = rank_candidates(_wrap([_image("x.jpg")]), _article(), _entity())
    assert all(signal.name != "geo_proximity" for signal in ranked.images[0].signals)


def test_closer_image_ranks_higher_on_geo():
    article_location = Coordinates(latitude=32.08, longitude=34.78)
    near = _image("near.jpg", coordinates=Coordinates(latitude=32.081, longitude=34.781))
    far = _image("far.jpg", coordinates=Coordinates(latitude=40.0, longitude=-74.0))
    ranked = rank_candidates(_wrap([far, near]), _article(), _entity(article_location))

    near_geo = _signal(next(item for item in ranked.images if item.image.filename == "near.jpg"), "geo_proximity").score
    far_geo = _signal(next(item for item in ranked.images if item.image.filename == "far.jpg"), "geo_proximity").score
    assert near_geo > far_geo


def test_missing_dimensions_drop_size_signals_without_penalty():
    ranked = rank_candidates(
        _wrap([_image("File:Tel_Aviv.jpg", width=None, height=None)]), _article(), _entity()
    )
    signal_names = {signal.name for signal in ranked.images[0].signals}
    assert signal_names == {"title_similarity"}
    assert ranked.images[0].total_score == 1.0


def test_no_references_drop_title_signal():
    article = ArticleInfo(
        title="", page_id=1, url="u", summary="s", wikidata_id=None, has_lead_image=False
    )
    ranked = rank_candidates(_wrap([_image("File:Something.jpg")]), article, None)
    assert all(signal.name != "title_similarity" for signal in ranked.images[0].signals)
