try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    import tomli as tomllib

from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field

CONFIG_PATH = Path(__file__).resolve().parent.parent / "config.toml"

DEFAULT_PHOTO_MIME_TYPES = [
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
    "image/tiff",
]


class CommonsConfig(BaseModel):
    photo_mime_types: list[str] = Field(default_factory=lambda: list(DEFAULT_PHOTO_MIME_TYPES))


class Config(BaseModel):
    commons: CommonsConfig = Field(default_factory=CommonsConfig)


@lru_cache
def get_config() -> Config:
    if not CONFIG_PATH.exists():
        return Config()
    with CONFIG_PATH.open("rb") as config_file:
        return Config(**tomllib.load(config_file))
