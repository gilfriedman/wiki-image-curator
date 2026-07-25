import math
import re

from src.models import (
    ArticleInfo,
    CandidateImage,
    CandidateImages,
    Coordinates,
    RankedImage,
    RankedImages,
    SignalScore,
    WikidataEntity,
)

TITLE_WEIGHT = 0.45
RESOLUTION_WEIGHT = 0.20
ASPECT_RATIO_WEIGHT = 0.15
GEO_WEIGHT = 0.20

TARGET_MEGAPIXELS = 2.0
COMFORTABLE_ASPECT_RATIO = 1.6
ASPECT_RATIO_FALLOFF = 3.0
GEO_HALF_SCORE_KM = 5.0
EARTH_RADIUS_KM = 6371.0

WORD_PATTERN = re.compile(r"[A-Za-z0-9֐-׿]+")
FILE_EXTENSION_PATTERN = re.compile(r"\.[A-Za-z0-9]+$")


def rank_candidates(
    candidates: CandidateImages,
    article: ArticleInfo,
    entity: WikidataEntity | None,
) -> RankedImages:
    references = _reference_terms(article, entity)
    article_coordinates = entity.coordinates if entity else None
    ranked = [
        _rank_image(image, references, article_coordinates) for image in candidates.images
    ]
    ranked.sort(key=lambda item: item.total_score, reverse=True)
    return RankedImages(images=ranked)


def _rank_image(
    image: CandidateImage,
    references: list[str],
    article_coordinates: Coordinates | None,
) -> RankedImage:
    signals = [
        _title_signal(image, references),
        _resolution_signal(image),
        _aspect_ratio_signal(image),
        _geo_signal(image, article_coordinates),
    ]
    computed = [signal for signal in signals if signal is not None]
    return RankedImage(image=image, total_score=_weighted_total(computed), signals=computed)


def _weighted_total(signals: list[SignalScore]) -> float:
    weight_sum = sum(signal.weight for signal in signals)
    if weight_sum == 0:
        return 0.0
    return sum(signal.score * signal.weight for signal in signals) / weight_sum


def _reference_terms(article: ArticleInfo, entity: WikidataEntity | None) -> list[str]:
    terms = [article.title]
    if entity:
        terms += [entity.label, entity.english_label, *entity.aliases]
    return [term for term in terms if term]


def _title_signal(image: CandidateImage, references: list[str]) -> SignalScore | None:
    if not references:
        return None
    filename_words = _words(_clean_filename(image.filename))
    best_ratio = 0.0
    best_reference = references[0]
    for reference in references:
        ratio = _word_overlap(filename_words, _words(reference))
        if ratio > best_ratio:
            best_ratio = ratio
            best_reference = reference
    return SignalScore(
        name="title_similarity",
        score=best_ratio,
        weight=TITLE_WEIGHT,
        explanation=f'{best_ratio:.0%} word overlap with "{best_reference}"',
    )


def _word_overlap(filename_words: set[str], reference_words: set[str]) -> float:
    if not reference_words:
        return 0.0
    return len(filename_words & reference_words) / len(reference_words)


def _clean_filename(filename: str) -> str:
    without_prefix = filename.split(":", 1)[-1]
    without_extension = FILE_EXTENSION_PATTERN.sub("", without_prefix)
    return without_extension.replace("_", " ")


def _words(text: str) -> set[str]:
    return {match.lower() for match in WORD_PATTERN.findall(text)}


def _resolution_signal(image: CandidateImage) -> SignalScore | None:
    if not image.width or not image.height:
        return None
    megapixels = image.width * image.height / 1_000_000
    return SignalScore(
        name="resolution",
        score=min(megapixels / TARGET_MEGAPIXELS, 1.0),
        weight=RESOLUTION_WEIGHT,
        explanation=f"{megapixels:.1f} MP",
    )


def _aspect_ratio_signal(image: CandidateImage) -> SignalScore | None:
    if not image.width or not image.height:
        return None
    ratio = max(image.width / image.height, image.height / image.width)
    return SignalScore(
        name="aspect_ratio",
        score=_aspect_ratio_score(ratio),
        weight=ASPECT_RATIO_WEIGHT,
        explanation=f"{image.width}x{image.height} (ratio {ratio:.1f}:1)",
    )


def _aspect_ratio_score(ratio: float) -> float:
    if ratio <= COMFORTABLE_ASPECT_RATIO:
        return 1.0
    return max(0.0, 1.0 - (ratio - COMFORTABLE_ASPECT_RATIO) / ASPECT_RATIO_FALLOFF)


def _geo_signal(
    image: CandidateImage, article_coordinates: Coordinates | None
) -> SignalScore | None:
    if article_coordinates is None or image.coordinates is None:
        return None
    distance_km = _haversine_km(article_coordinates, image.coordinates)
    return SignalScore(
        name="geo_proximity",
        score=GEO_HALF_SCORE_KM / (GEO_HALF_SCORE_KM + distance_km),
        weight=GEO_WEIGHT,
        explanation=f"{distance_km:.1f} km from article location",
    )


def _haversine_km(first: Coordinates, second: Coordinates) -> float:
    lat1, lon1, lat2, lon2 = map(
        math.radians, [first.latitude, first.longitude, second.latitude, second.longitude]
    )
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    inner = math.sin(delta_lat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(inner))
