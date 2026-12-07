import argparse
from datetime import date
from os import getenv
from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import model_validator
from sqlalchemy.engine import Engine

from app.catalog.repository import save_model, save_source
from app.catalog.schemas import ModelSeed
from app.core.db import get_engine
from app.sources.schemas import ManifestRecord, Source


class SourceManifest(ManifestRecord):
    schema_version: Literal[1]
    sources: list[Source]


class ModelManifest(ManifestRecord):
    schema_version: Literal[1]
    reviewed_on: date
    models: list[ModelSeed]

    @model_validator(mode="after")
    def validate_unique_models(self) -> Self:
        if len({model.slug for model in self.models}) != len(self.models):
            raise ValueError("Cada slug canónico debe aparecer una sola vez.")
        return self


def load_seed_files(directory: Path) -> tuple[SourceManifest, ModelManifest]:
    sources = SourceManifest.model_validate(
        yaml.safe_load((directory / "sources.yaml").read_text(encoding="utf-8"))
    )
    models = ModelManifest.model_validate(
        yaml.safe_load((directory / "models.yaml").read_text(encoding="utf-8"))
    )
    policies = {source.id: source.content_policy for source in sources.sources}
    if len(policies) != len(sources.sources):
        raise ValueError("Cada identificador de fuente debe aparecer una sola vez.")
    for model in models.models:
        if policies.get(model.event.source_id) != "summary_only":
            raise ValueError(
                f"La referencia del resumen de {model.slug} debe estar revisada."
            )
        if model.license_source_id and policies.get(model.license_source_id) in (
            None,
            "pending_review",
        ):
            raise ValueError(
                f"La evidencia de licencia de {model.slug} debe estar revisada."
            )
    return sources, models


def seed_catalog(
    engine: Engine, sources: SourceManifest, models: ModelManifest
) -> None:
    with engine.begin() as connection:
        for source in sources.sources:
            save_source(connection, source, models.reviewed_on)
        for model in models.models:
            save_model(connection, model, models.reviewed_on)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cargar el catálogo histórico revisado"
    )
    parser.add_argument("--seeds", type=Path, default=Path("../../data/seeds"))
    arguments = parser.parse_args()
    sources, models = load_seed_files(arguments.seeds)
    database_url = getenv("ETL_DATABASE_URL") or getenv("DATABASE_URL")
    if not database_url:
        parser.error("Configura ETL_DATABASE_URL o DATABASE_URL.")
    seed_catalog(get_engine(database_url), sources, models)
    print(f"{len(models.models)} fichas revisadas procesadas.")


if __name__ == "__main__":
    main()
