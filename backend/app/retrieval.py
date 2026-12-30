"""Optional retrieval adapter. Only reviewed public content is indexed.
No automatic downloads, logging, generative answers or database connections.
"""

import hashlib
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Protocol

import numpy as np


class Encoder(Protocol):
    def encode(self, texts: list[str]): ...


def snapshot_digest(model: Path):
    """Hash a flattened, reviewed snapshot. Reject symlinks, pickle and executable code."""
    if not model.is_dir() or model.is_symlink():
        raise ValueError("A local model directory is required")
    digest = hashlib.sha256()
    safetensors = False
    for file in sorted(model.rglob("*")):
        if file.is_symlink():
            raise ValueError("Model snapshot must not contain symlinks")
        if file.is_file():
            if file.suffix.lower() in {
                ".bin",
                ".pkl",
                ".pickle",
                ".pt",
                ".pth",
                ".py",
                ".so",
                ".dll",
                ".exe",
            }:
                raise ValueError("Unsafe model artifact")
            safetensors = safetensors or file.suffix == ".safetensors"
            digest.update(str(file.relative_to(model)).encode() + b"\x00")
            with file.open("rb") as f:
                digest.update(hashlib.file_digest(f, "sha256").digest())
    if not safetensors:
        raise ValueError("Safetensors weights required")
    return digest.hexdigest()


def local_encoder(model: Path, expected_digest: str = "") -> Encoder:
    """Load only a matching, pre-vetted local multilingual E5 snapshot."""
    if (
        not re.fullmatch(r"[a-f0-9]{64}", expected_digest)
        or snapshot_digest(model) != expected_digest
    ):
        raise ValueError("Verified local snapshot digest required")
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        str(model.resolve()),
        local_files_only=True,
        trust_remote_code=False,
        model_kwargs={"use_safetensors": True},
        device="cpu",
    )


@dataclass(frozen=True)
class Article:
    key: str
    title: str
    summary: str
    jurisdiction: str
    audience: str
    section: str
    source: str
    approved: bool
    valid_until: date


def retrieve(
    cards: list[Article],
    question: str,
    *,
    encoder: Encoder,
    jurisdiction: str,
    audience: str,
    as_of: date,
    threshold: float,
) -> list[Article]:
    """For a tiny curated corpus. Select a threshold on held-out local examples."""
    if not 0 < threshold <= 1:
        raise ValueError("Choose a calibrated positive similarity cutoff")
    eligible = [
        c
        for c in cards
        if c.approved
        and c.valid_until >= as_of
        and c.jurisdiction == jurisdiction
        and c.audience == audience
        and c.source.startswith("https://")
        and c.section.strip()
    ]
    query = question.strip()
    if not eligible or not 0 < len(query) <= 160:
        return []
    texts = ["query: " + query] + ["passage: " + c.title + " " + c.summary for c in eligible]
    matrix = np.asarray(encoder.encode(texts), dtype=float)
    if matrix.ndim != 2 or len(matrix) != len(texts) or not np.isfinite(matrix).all():
        raise ValueError("Unexpected embeddings")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if (norms == 0).any():
        return []
    matrix = matrix / norms
    scores = matrix[1:] @ matrix[0]
    return [eligible[i] for i in np.argsort(-scores)[:3] if scores[i] >= threshold]
