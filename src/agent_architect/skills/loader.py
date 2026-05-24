import os
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Practice:
    id: str
    name: str
    domain: str
    severity: str
    criteria: str
    applies_to: tuple[str, ...]


@dataclass(frozen=True)
class SkillsLibrary:
    version: str
    practices: tuple[Practice, ...]

    def by_domain(self, domain: str) -> tuple[Practice, ...]:
        return tuple(p for p in self.practices if p.domain == domain)

    def for_source(self, source: str) -> tuple[Practice, ...]:
        return tuple(p for p in self.practices if source in p.applies_to)


def load_skills_library(skills_dir: str | os.PathLike) -> SkillsLibrary:
    root = Path(skills_dir)
    manifest_path = root / "manifest.yaml"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"skills manifest not found: {manifest_path}")

    manifest = yaml.safe_load(manifest_path.read_text())
    version = manifest["version"]
    domain_files = manifest.get("domains", [])

    practices: list[Practice] = []
    for domain_file in domain_files:
        path = root / domain_file
        if not path.is_file():
            raise FileNotFoundError(f"skills domain file not found: {path}")
        data = yaml.safe_load(path.read_text())
        for entry in data.get("practices", []):
            practices.append(
                Practice(
                    id=entry["id"],
                    name=entry["name"],
                    domain=entry["domain"],
                    severity=entry["severity"],
                    criteria=entry["criteria"],
                    applies_to=tuple(entry.get("applies_to", ("GITLAB_PR",))),
                )
            )

    return SkillsLibrary(version=version, practices=tuple(practices))
