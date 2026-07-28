from enum import Enum

from pydantic import BaseModel, Field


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
    english_label: str | None
    description: str | None
    aliases: list[str]
    instance_of: list[InstanceOf]
    coordinates: Coordinates | None
    image: str | None
    commons_category: str | None


class DiscoveryStrategy(str, Enum):
    COMMONS_CATEGORY = "commons_category"
    TEXT_SEARCH = "text_search"
    GEOSEARCH = "geosearch"


class CandidateImage(BaseModel):
    filename: str
    image_url: str
    description_url: str
    width: int | None
    height: int | None
    mime: str
    coordinates: Coordinates | None = None
    sources: list[DiscoveryStrategy] = Field(default_factory=list)


class DiscoveryAttempt(BaseModel):
    strategy: DiscoveryStrategy
    query: str | None
    succeeded: bool
    count: int
    note: str | None


class CandidateImages(BaseModel):
    attempts: list[DiscoveryAttempt]
    images: list[CandidateImage]


class SignalScore(BaseModel):
    name: str
    score: float
    weight: float
    explanation: str


class RankedImage(BaseModel):
    image: CandidateImage
    total_score: float
    signals: list[SignalScore]


class RankedImages(BaseModel):
    images: list[RankedImage]
