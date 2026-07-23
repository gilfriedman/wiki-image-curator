import requests

from src.models import Coordinates, InstanceOf, WikidataEntity

API_URL = "https://www.wikidata.org/w/api.php"
USER_AGENT = "WikiImageCurator/0.1 (educational project; https://github.com/)"
REQUEST_TIMEOUT_SECONDS = 15
PREFERRED_LANGUAGES = ["he", "en"]


def fetch_entity(entity_id: str) -> WikidataEntity:
    entity = _fetch_entity(entity_id)
    return _to_wikidata_entity(entity_id, entity)


def _fetch_entity(entity_id: str) -> dict:
    params = {
        "action": "wbgetentities",
        "format": "json",
        "ids": entity_id,
        "props": "labels|descriptions|aliases|claims",
        "languages": "|".join(PREFERRED_LANGUAGES),
    }
    response = requests.get(
        API_URL,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()["entities"][entity_id]


def _to_wikidata_entity(entity_id: str, entity: dict) -> WikidataEntity:
    claims = entity.get("claims", {})
    labels = entity.get("labels", {})
    return WikidataEntity(
        entity_id=entity_id,
        label=_pick_language_value(labels),
        english_label=_value_for_language(labels, "en"),
        description=_pick_language_value(entity.get("descriptions", {})),
        aliases=_collect_aliases(entity.get("aliases", {})),
        instance_of=_build_instance_of(claims),
        coordinates=_to_coordinates(_claim_values(claims, "P625")),
        image=_first(_claim_values(claims, "P18")),
        commons_category=_first(_claim_values(claims, "P373")),
    )


def _build_instance_of(claims: dict) -> list[InstanceOf]:
    entity_ids = [value["id"] for value in _claim_values(claims, "P31")]
    labels = _resolve_labels(entity_ids)
    return [InstanceOf(id=entity_id, label=labels.get(entity_id)) for entity_id in entity_ids]


def _resolve_labels(entity_ids: list[str]) -> dict[str, str | None]:
    if not entity_ids:
        return {}
    params = {
        "action": "wbgetentities",
        "format": "json",
        "ids": "|".join(entity_ids),
        "props": "labels",
        "languages": "|".join(PREFERRED_LANGUAGES),
    }
    response = requests.get(
        API_URL,
        params=params,
        headers={"User-Agent": USER_AGENT},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    entities = response.json()["entities"]
    return {
        entity_id: _pick_language_value(entities.get(entity_id, {}).get("labels", {}))
        for entity_id in entity_ids
    }


def _pick_language_value(by_language: dict) -> str | None:
    for language in PREFERRED_LANGUAGES:
        if language in by_language:
            return by_language[language]["value"]
    return None


def _value_for_language(by_language: dict, language: str) -> str | None:
    entry = by_language.get(language)
    return entry["value"] if entry else None


def _collect_aliases(aliases_by_language: dict) -> list[str]:
    for language in PREFERRED_LANGUAGES:
        if language in aliases_by_language:
            return [alias["value"] for alias in aliases_by_language[language]]
    return []


def _claim_values(claims: dict, property_id: str) -> list:
    values = []
    for statement in claims.get(property_id, []):
        mainsnak = statement["mainsnak"]
        if mainsnak.get("snaktype") == "value":
            values.append(mainsnak["datavalue"]["value"])
    return values


def _to_coordinates(coordinate_values: list) -> Coordinates | None:
    if not coordinate_values:
        return None
    value = coordinate_values[0]
    return Coordinates(latitude=value["latitude"], longitude=value["longitude"])


def _first(values: list):
    return values[0] if values else None
