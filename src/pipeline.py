from pydantic import BaseModel

from src.clients.commons_client import discover_candidates
from src.clients.wikidata_client import fetch_entity
from src.clients.wikipedia_client import fetch_article
from src.models import (
    ArticleInfo,
    CandidateImages,
    RankedImages,
    WikidataEntity,
)
from src.ranking import rank_candidates


class CurationResult(BaseModel):
    article: ArticleInfo
    entity: WikidataEntity | None
    candidates: CandidateImages
    ranking: RankedImages


def curate(title: str) -> CurationResult:
    article = fetch_article(title)
    entity = fetch_entity(article.wikidata_id) if article.wikidata_id else None
    candidates = discover_candidates(
        commons_category=entity.commons_category if entity else None,
        search_terms=_build_search_terms(article, entity),
        coordinates=entity.coordinates if entity else None,
    )
    ranking = rank_candidates(candidates, article, entity)
    return CurationResult(
        article=article, entity=entity, candidates=candidates, ranking=ranking
    )


def _build_search_terms(article: ArticleInfo, entity: WikidataEntity | None) -> list[str]:
    terms = [entity.english_label if entity else None, article.title]
    unique_terms: list[str] = []
    for term in terms:
        if term and term not in unique_terms:
            unique_terms.append(term)
    return unique_terms
