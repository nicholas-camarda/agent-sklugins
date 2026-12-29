from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Callable

from .cli_parsers import build_parser
from .commands_assess import assess_command
from .commands_dry_run import dry_run
from .commands_publish import publish_preview
from .skill_validate import validate_skill


def _validate_command(_args: argparse.Namespace) -> dict[str, Any]:
    scripts_dir = Path(__file__).resolve().parents[1]
    return validate_skill(scripts_dir)


_COMMAND_HANDLERS: dict[str, Callable[[argparse.Namespace], dict[str, Any]]] = {
    "assess": assess_command,
    "dry-run": dry_run,
    "publish-preview": publish_preview,
    "validate": _validate_command,
}


def command_payload(args: argparse.Namespace) -> dict[str, Any]:
    handler = _COMMAND_HANDLERS.get(args.command)
    if handler is None:
        raise ValueError(f"Unsupported command: {args.command}")
    return handler(args)
