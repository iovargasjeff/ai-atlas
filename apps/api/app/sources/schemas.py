import re
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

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
    external_id: str | None = None
    local_file: str | None = None
    revision: Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")] | None = None

    @model_validator(mode="after")
    def validate_extraction(self) -> Self:
        if self.enabled and self.content_policy == "pending_review":
            raise ValueError("Una fuente pendiente debe estar deshabilitada.")
        if self.adapter != "manual_reviewed":
            pattern = (
                r"[0-9]{4}\.[0-9]{4,5}(?:v[1-9][0-9]*)?"
                if self.adapter == "arxiv"
                else r"[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9][A-Za-z0-9._-]*"
            )
            if not self.external_id or not re.fullmatch(pattern, self.external_id):
                raise ValueError(
                    "El adaptador requiere un identificador de proveedor válido."
                )
            if self.local_file:
                raise ValueError("Los archivos locales requieren revisión manual.")
        return self
