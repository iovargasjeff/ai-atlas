from datetime import date
from typing import Literal, Self

from pydantic import Field, model_validator

from app.sources.schemas import CanonicalSlug, ManifestRecord, NonEmpty, Slug

Modality = Literal["text", "image", "video"]


class Event(ManifestRecord):
    event_type: Literal["announced", "published", "released", "hub_registered"]
    date: date
    precision: Literal["day", "month", "year"]
    source_id: Slug

    @model_validator(mode="after")
    def validate_precision(self) -> Self:
        if self.precision != "day" and self.date.day != 1:
            raise ValueError("Una fecha parcial se almacena con el primer día.")
        if self.precision == "year" and self.date.month != 1:
            raise ValueError("Una fecha anual se almacena con enero como marcador.")
        return self


class ModelSeed(ManifestRecord):
    slug: CanonicalSlug
    organization: Slug
    publisher: NonEmpty
    family: Slug
    family_name: NonEmpty
    name: NonEmpty
    version: NonEmpty
    variant: Slug | None = None
    inputs: list[Modality] = Field(min_length=1)
    outputs: list[Modality] = Field(min_length=1)
    aliases: list[NonEmpty] = Field(default_factory=list)
    event: Event
    summary: NonEmpty
    license_id: NonEmpty | None = None
    license_source_id: Slug | None = None
    weights_access: Literal["public", "gated", "unavailable"] | None = None

    @model_validator(mode="after")
    def validate_identity_and_evidence(self) -> Self:
        if self.slug.split("/")[0] != self.organization:
            raise ValueError("El slug canónico debe pertenecer a la organización.")
        if (self.license_id is None) != (self.license_source_id is None):
            raise ValueError("Cada licencia conocida requiere una fuente.")
        return self
