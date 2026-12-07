from collections.abc import Sequence
from functools import cached_property
from importlib import import_module
from math import isfinite
from typing import Protocol, cast

MODEL = "BAAI/bge-m3"
REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
DIMENSION = 1024


class Encoder(Protocol):
    version: str

    def tokenize(self, value: str) -> list[int]: ...
    def decode(self, tokens: list[int]) -> str: ...
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class _Tokenizer(Protocol):
    def encode(self, value: str, *, add_special_tokens: bool) -> list[int]: ...
    def decode(self, ids: list[int], *, skip_special_tokens: bool) -> str: ...


class _Matrix(Protocol):
    def tolist(self) -> list[list[float]]: ...


class _Transformer(Protocol):
    tokenizer: _Tokenizer

    def encode(
        self,
        texts: list[str],
        *,
        batch_size: int,
        normalize_embeddings: bool,
        show_progress_bar: bool,
    ) -> _Matrix: ...


class BgeEncoder:
    version = f"{MODEL}@{REVISION}"

    @cached_property
    def _encoder(self) -> _Transformer:
        sentence_transformer = import_module(
            "sentence_transformers"
        ).SentenceTransformer
        return cast(
            _Transformer,
            sentence_transformer(
                MODEL, revision=REVISION, device="cpu", trust_remote_code=False
            ),
        )

    def tokenize(self, value: str) -> list[int]:
        return self._encoder.tokenizer.encode(value, add_special_tokens=False)

    def decode(self, tokens: list[int]) -> str:
        return self._encoder.tokenizer.decode(tokens, skip_special_tokens=True)

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self._encoder.encode(
            texts, batch_size=8, normalize_embeddings=True, show_progress_bar=False
        ).tolist()


def validate_vector(vector: Sequence[float]) -> None:
    if (
        len(vector) != DIMENSION
        or not all(isfinite(value) for value in vector)
        or not 0.99 <= sum(value**2 for value in vector) <= 1.01
    ):
        raise ValueError(
            "El embedding debe estar normalizado y tener 1024 dimensiones."
        )
