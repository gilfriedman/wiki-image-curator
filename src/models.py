from pydantic import BaseModel


class ArticleInfo(BaseModel):
    title: str
    page_id: int
    url: str
    summary: str
    wikidata_id: str | None
    has_lead_image: bool
