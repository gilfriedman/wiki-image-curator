from pydantic import BaseModel


class ArticleInfo(BaseModel):
    title: str
    page_id: int
    url: str
    summary: str
    wikidata_id: str | None
    has_lead_image: bool


class Coordinates(BaseModel):
    latitude: float
    longitude: float


class InstanceOf(BaseModel):
    id: str
    label: str | None


class WikidataEntity(BaseModel):
    entity_id: str
    label: str | None
    description: str | None
    aliases: list[str]
    instance_of: list[InstanceOf]
    coordinates: Coordinates | None
    image: str | None
    commons_category: str | None
