from collections.abc import Callable
from dataclasses import dataclass
from os import getenv
from pathlib import Path
from typing import Protocol

import httpx

from app.ingestion.http import ExtractError, fetch
from app.ingestion.parsers import atom_entries, parse_local_document, read_json
from app.sources.schemas import Source


class SourceAdapter(Protocol):
    def extract(self, source: Source) -> dict[str, object]: ...


def _metadata(data: object, *keys: str) -> dict[str, object]:
    if not isinstance(data, dict):
        raise ExtractError("unexpected_provider_schema")
    return {
        key: value
        for key in keys
        if isinstance((value := data.get(key)), (str, bool, int))
        and (not isinstance(value, str) or len(value) <= 2000)
    }


def _bearer(variable: str) -> dict[str, str]:
    token = getenv(variable)
    return {"Authorization": f"Bearer {token}"} if token else {}


@dataclass
class JsonAdapter:
    client: httpx.Client
    endpoint: Callable[[str], str]
    normalize: Callable[[object, str], dict[str, object]]
    token_variable: str

    def extract(self, source: Source) -> dict[str, object]:
        external_id = source.external_id
        if external_id is None:
            raise ExtractError("missing_external_id")
        content = fetch(
            self.client, self.endpoint(external_id), _bearer(self.token_variable)
        )
        return self.normalize(read_json(content), external_id)


@dataclass
class ArxivAdapter:
    client: httpx.Client

    def extract(self, source: Source) -> dict[str, object]:
        external_id = source.external_id
        if external_id is None:
            raise ExtractError("missing_external_id")
        content = fetch(
            self.client, f"https://export.arxiv.org/api/query?id_list={external_id}"
        )
        entry, *_ = atom_entries(content)
        entry_url = str(entry.get("id", ""))
        actual_id = entry_url.removeprefix("http://arxiv.org/abs/").removeprefix(
            "https://arxiv.org/abs/"
        )
        if actual_id != external_id and not (
            actual_id.startswith(external_id + "v")
            and actual_id.removeprefix(external_id + "v").isdecimal()
        ):
            raise ExtractError("identity_mismatch")
        return _metadata(dict(entry), "id", "title", "published", "updated")


@dataclass
class ManualAdapter:
    raw_root: Path

    def extract(self, source: Source) -> dict[str, object]:
        metadata: dict[str, object] = {"id": source.id, "url": str(source.url)}
        if source.local_file:
            if source.content_policy != "full_text_allowed":
                raise ExtractError("policy_disallows_document")
            root = self.raw_root.resolve()
            path = (root / source.local_file).resolve()
            if not path.is_relative_to(root):
                raise ExtractError("invalid_local_path")
            metadata["sections"] = parse_local_document(path)
        return metadata


def huggingface_model(data: object, external_id: str) -> dict[str, object]:
    metadata = _metadata(data, "id", "sha", "lastModified", "pipeline_tag", "gated")
    if metadata.get("id") != external_id:
        raise ExtractError("identity_mismatch")
    return metadata


def github_repository(data: object, external_id: str) -> dict[str, object]:
    metadata = _metadata(data, "id", "full_name", "html_url", "pushed_at")
    if metadata.get("full_name") != external_id:
        raise ExtractError("identity_mismatch")
    return metadata


def openrouter_model(data: object, external_id: str) -> dict[str, object]:
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        raise ExtractError("unexpected_provider_schema")
    for model in data["data"]:
        if isinstance(model, dict) and model.get("id") == external_id:
            # Provider fields stay observations; created is not a release date.
            return _metadata(model, "id", "name", "context_length", "created")
    raise ExtractError("model_absent_from_provider")


def source_adapters(client: httpx.Client, raw_root: Path) -> dict[str, SourceAdapter]:
    return {
        "manual_reviewed": ManualAdapter(raw_root),
        "huggingface": JsonAdapter(
            client,
            lambda repo: f"https://huggingface.co/api/models/{repo}",
            huggingface_model,
            "HF_TOKEN",
        ),
        "openrouter": JsonAdapter(
            client,
            lambda _: "https://openrouter.ai/api/v1/models",
            openrouter_model,
            "OPENROUTER_API_KEY",
        ),
        "github": JsonAdapter(
            client,
            lambda repo: f"https://api.github.com/repos/{repo}",
            github_repository,
            "GITHUB_TOKEN",
        ),
        "arxiv": ArxivAdapter(client),
    }
