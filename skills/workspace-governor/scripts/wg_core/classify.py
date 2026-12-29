from __future__ import annotations

from .metadata_parse import slugify

PROJECT_KINDS = (
    "research",
    "clinical_residency",
    "personal_project",
    "product_hardware",
    "life_admin",
    "archive",
)


def parse_classifications(values: list[str]) -> dict[str, dict[str, str]]:
    mappings: dict[str, dict[str, str]] = {}
    for raw in values:
        name, spec = raw.split("=", 1)
        kind, _, domain = spec.partition(":")
        normalized = kind.strip().lower()
        if normalized not in PROJECT_KINDS:
            raise ValueError(f"Invalid classification kind '{normalized}'")
        mappings[slugify(name)] = {"kind": normalized, "domain": slugify(domain) if domain else ""}
    return mappings


def parse_repo_kind(kind: str | None) -> str | None:
    if kind is None:
        return None
    normalized = kind.strip().lower()
    if normalized not in (*PROJECT_KINDS, "general"):
        raise ValueError("Repo kind must be a Project Vault category or general.")
    return normalized
