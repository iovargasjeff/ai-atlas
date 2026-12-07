from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

Slug = Annotated[str, Field(pattern=r"^[a-z0-9]+(?:[._-][a-z0-9]+)*$")]
CanonicalSlug = Annotated[
    str, Field(pattern=r"^[a-z0-9_-]+/[a-z0-9]+(?:[._-][a-z0-9]+)*$")
]
NonEmpty = Annotated[str, Field(min_length=1)]


class ManifestRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(ManifestRecord):
    id: Slug
    publisher: NonEmpty
    url: HttpUrl
    kind: Literal["official_announcement", "paper", "model_card", "provider_catalog"]
    adapter: Literal["manual_reviewed", "huggingface", "openrouter", "github", "arxiv"]
    content_policy: Literal[
        "pending_review", "metadata_only", "summary_only", "full_text_allowed"
    ]
    enabled: bool = False
