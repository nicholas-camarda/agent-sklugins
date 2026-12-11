from __future__ import annotations

from pathlib import Path

from .roots_env import HOME, CURRENT_SKILL_ROOT, resolve_root, onedrive_candidates

__all__ = [
    "CURRENT_SKILL_ROOT",
    "DEFAULT_BACKUP_ROOT",
    "DEFAULT_SCAN_ROOTS",
    "DOC_WIZARD_SCRIPT",
    "GENERAL_REPO_CLOUD_ROOT",
    "HOME",
    "LEGACY_ROOT",
    "ONEDRIVE_ROOT",
    "PROJECT_VAULT_ROOT",
    "PROJECTS_ROOT",
    "RESEARCH_ROOT",
    "RESIDENCY_ROOT",
    "RUNTIME_ROOT",
    "SIDEPROJECTS_ROOT",
    "WORKSPACES_ROOT",
]
from .roots_peers import peer_skill_script as _peer_skill_script

ONEDRIVE_ROOT = resolve_root("CODEX_ONEDRIVE_ROOT", *onedrive_candidates())
WORKSPACES_ROOT = resolve_root("CODEX_WORKSPACES_ROOT", HOME / "Workspaces")
PROJECT_VAULT_ROOT = resolve_root("CODEX_PROJECT_VAULT_ROOT", ONEDRIVE_ROOT / "Project Vault")
RESIDENCY_ROOT = resolve_root("CODEX_RESIDENCY_ROOT", ONEDRIVE_ROOT / "residency")

PROJECTS_ROOT = resolve_root("CODEX_PROJECTS_ROOT", HOME / "Projects")
RUNTIME_ROOT = resolve_root("CODEX_RUNTIME_ROOT", HOME / "ProjectsRuntime")
RESEARCH_ROOT = resolve_root("CODEX_RESEARCH_ROOT", ONEDRIVE_ROOT / "Research")
SIDEPROJECTS_ROOT = resolve_root("CODEX_SIDEPROJECTS_ROOT", ONEDRIVE_ROOT / "SideProjects")
GENERAL_REPO_CLOUD_ROOT = resolve_root("CODEX_CLOUD_PROJECTS_ROOT", ONEDRIVE_ROOT / "Projects")
LEGACY_ROOT = resolve_root("CODEX_LEGACY_ROOT", ONEDRIVE_ROOT / "Desktop" / "coding")
DEFAULT_SCAN_ROOTS = [WORKSPACES_ROOT, PROJECT_VAULT_ROOT, RESIDENCY_ROOT, LEGACY_ROOT]
DEFAULT_BACKUP_ROOT = WORKSPACES_ROOT / "_system" / "workspace-governor" / "backups"
DOC_WIZARD_SCRIPT = _peer_skill_script("documentation-wizard", "documentation_wizard.py")
