from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional
import os
import json
import importlib.util


@dataclass(slots=True)
class AppConfig:
    user_agent: str = "ScrapeIndexerBot/1.0"
    respect_robots: bool = True
    max_depth: int = 2
    concurrency: int = 4
    per_domain_delay: float = 1.0
    max_retries: int = 3
    backoff_factor: float = 0.5
    timeout_seconds: float = 15.0
    allowed_domains: list[str] = field(default_factory=list)

    output_jsonl: Path = Path("output/chunks.jsonl")
    output_sqlite: Optional[Path] = None

    chunk_max_chars: int = 2000
    chunk_overlap_chars: int = 200

    vector_backend: str = "chroma"
    vector_collection: str = "scraped_chunks"
    embedding_backend: str = "sentence-transformers"
    embedding_model: str = "all-MiniLM-L6-v2"

    log_level: str = "INFO"

    @classmethod
    def from_sources(
        cls,
        config_path: Optional[Path] = None,
        env_path: Optional[Path] = None,
    ) -> "AppConfig":
        data: dict[str, object] = {}
        data.update(_load_env(env_path))
        if config_path:
            data.update(_load_yaml(config_path))
        return cls(**_normalize_config(data))

    def to_dict(self) -> dict[str, object]:
        return {
            "user_agent": self.user_agent,
            "respect_robots": self.respect_robots,
            "max_depth": self.max_depth,
            "concurrency": self.concurrency,
            "per_domain_delay": self.per_domain_delay,
            "max_retries": self.max_retries,
            "backoff_factor": self.backoff_factor,
            "timeout_seconds": self.timeout_seconds,
            "allowed_domains": self.allowed_domains,
            "output_jsonl": str(self.output_jsonl),
            "output_sqlite": str(self.output_sqlite) if self.output_sqlite else None,
            "chunk_max_chars": self.chunk_max_chars,
            "chunk_overlap_chars": self.chunk_overlap_chars,
            "vector_backend": self.vector_backend,
            "vector_collection": self.vector_collection,
            "embedding_backend": self.embedding_backend,
            "embedding_model": self.embedding_model,
            "log_level": self.log_level,
        }


def _normalize_config(data: dict[str, object]) -> dict[str, object]:
    normalized: dict[str, object] = {}
    for key, value in data.items():
        normalized[key] = value
    if "allowed_domains" in normalized and isinstance(normalized["allowed_domains"], str):
        normalized["allowed_domains"] = [
            domain.strip()
            for domain in str(normalized["allowed_domains"]).split(",")
            if domain.strip()
        ]
    if "output_jsonl" in normalized:
        normalized["output_jsonl"] = Path(str(normalized["output_jsonl"]))
    if "output_sqlite" in normalized and normalized["output_sqlite"]:
        normalized["output_sqlite"] = Path(str(normalized["output_sqlite"]))
    return normalized


def _load_env(env_path: Optional[Path]) -> dict[str, object]:
    values: dict[str, object] = {}
    path = env_path or Path(".env")
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip().lower()] = value.strip().strip("\"")
    for key, value in os.environ.items():
        values[key.lower()] = value
    return _map_keys(values)


def _load_yaml(path: Path) -> dict[str, object]:
    if not path.exists():
        raise FileNotFoundError(path)
    yaml_spec = importlib.util.find_spec("yaml")
    if yaml_spec is None:
        raise RuntimeError("PyYAML is required to load YAML configuration files.")
    import yaml

    return yaml.safe_load(path.read_text()) or {}


def _map_keys(raw: dict[str, object]) -> dict[str, object]:
    mapping = {
        "user_agent": "user_agent",
        "respect_robots": "respect_robots",
        "max_depth": "max_depth",
        "concurrency": "concurrency",
        "per_domain_delay": "per_domain_delay",
        "max_retries": "max_retries",
        "backoff_factor": "backoff_factor",
        "timeout_seconds": "timeout_seconds",
        "allowed_domains": "allowed_domains",
        "output_jsonl": "output_jsonl",
        "output_sqlite": "output_sqlite",
        "chunk_max_chars": "chunk_max_chars",
        "chunk_overlap_chars": "chunk_overlap_chars",
        "vector_backend": "vector_backend",
        "vector_collection": "vector_collection",
        "embedding_backend": "embedding_backend",
        "embedding_model": "embedding_model",
        "log_level": "log_level",
    }
    mapped: dict[str, object] = {}
    for key, value in raw.items():
        normalized_key = key.lower()
        if normalized_key in mapping:
            mapped[mapping[normalized_key]] = _coerce_value(value)
    return mapped


def _coerce_value(value: object) -> object:
    if isinstance(value, str):
        lowered = value.lower()
        if lowered in {"true", "false"}:
            return lowered == "true"
        if lowered.isdigit():
            return int(lowered)
        try:
            return float(value)
        except ValueError:
            return value
    return value
