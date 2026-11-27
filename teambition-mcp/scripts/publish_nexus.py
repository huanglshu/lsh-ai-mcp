#!/usr/bin/env python3
"""Build and publish teambition-mcp to the configured Nexus PyPI repository."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY_FILE = PROJECT_ROOT.parent / "pipy-registry"


class PublishError(RuntimeError):
    """Raised when publishing cannot continue safely."""


def parse_registry_file(path: Path) -> dict[str, str]:
    if not path.is_file():
        raise PublishError(f"Registry file not found: {path}")

    values: dict[str, str] = {}
    for line_number, raw_line in enumerate(
        path.read_text(encoding="utf-8-sig").splitlines(), start=1
    ):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise PublishError(
                f"Unsupported registry config at {path}:{line_number}; "
                "expected 'key: value'."
            )
        key, value = line.split(":", 1)
        key = key.strip().lower()
        value = value.strip()
        if not key:
            raise PublishError(f"Empty registry key at {path}:{line_number}.")
        values[key] = value

    missing = [key for key in ("url", "username", "password") if not values.get(key)]
    if missing:
        raise PublishError(
            f"Registry file is missing required fields: {', '.join(missing)}"
        )
    return values


def validate_repository_url(raw_url: str) -> str:
    parsed = urlsplit(raw_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise PublishError("Registry URL must be an absolute HTTP(S) URL.")

    path = parsed.path.rstrip("/") + "/"
    return urlunsplit((parsed.scheme, parsed.netloc, path, parsed.query, ""))


def read_project_version(project_root: Path) -> str:
    pyproject_path = project_root / "pyproject.toml"
    content = pyproject_path.read_text(encoding="utf-8")
    project_section = content.split("[project]", 1)
    if len(project_section) != 2:
        raise PublishError(f"[project] section not found in {pyproject_path}")
    match = re.search(r'(?m)^version\s*=\s*"([^"]+)"', project_section[1])
    if not match:
        raise PublishError(f"Project version not found in {pyproject_path}")
    return match.group(1)


def run(command: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> None:
    print("+", " ".join(redact_command(command)))
    subprocess.run(command, cwd=cwd, env=env, check=True)


def redact_command(command: list[str]) -> list[str]:
    redacted: list[str] = []
    for argument in command:
        parsed = urlsplit(argument)
        if parsed.scheme in {"http", "https"} and parsed.username:
            host = parsed.hostname or ""
            port = f":{parsed.port}" if parsed.port else ""
            redacted.append(
                urlunsplit(
                    (
                        parsed.scheme,
                        f"<redacted>@{host}{port}",
                        parsed.path,
                        parsed.query,
                        parsed.fragment,
                    )
                )
            )
        else:
            redacted.append(argument)
    return redacted


def clear_output_dir(output_dir: Path, project_root: Path) -> None:
    resolved_output = output_dir.resolve()
    resolved_project = project_root.resolve()
    if resolved_output != resolved_project / "dist":
        raise PublishError(
            f"Refusing to clear output outside the project's dist directory: "
            f"{resolved_output}"
        )
    if resolved_output.exists():
        shutil.rmtree(resolved_output)


def find_distributions(output_dir: Path, version: str) -> list[Path]:
    expected_version = version.replace("-", "_")
    artifacts = sorted(
        path
        for path in output_dir.iterdir()
        if path.is_file()
        and (
            path.suffix == ".whl"
            or path.name.endswith((".tar.gz", ".zip"))
        )
        and (
            re.match(rf"^teambition_mcp-{re.escape(expected_version)}-", path.name)
            or path.name.startswith(f"teambition_mcp-{expected_version}.")
        )
    )
    if not artifacts:
        raise PublishError(f"No distributions for version {version} in {output_dir}")
    return artifacts


def parser() -> argparse.ArgumentParser:
    argument_parser = argparse.ArgumentParser(
        description="Build teambition-mcp and upload it to Nexus."
    )
    argument_parser.add_argument(
        "--registry-file",
        type=Path,
        default=DEFAULT_REGISTRY_FILE,
        help=f"Nexus credential file (default: {DEFAULT_REGISTRY_FILE})",
    )
    argument_parser.add_argument(
        "--skip-build",
        action="store_true",
        help="Upload existing artifacts instead of rebuilding dist/.",
    )
    argument_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Build and validate artifacts without uploading.",
    )
    return argument_parser


def main() -> int:
    args = parser().parse_args()

    try:
        registry = parse_registry_file(args.registry_file.resolve())
        repository_url = validate_repository_url(registry["url"])
        simple_index = repository_url + "simple/"
        version = read_project_version(PROJECT_ROOT)
        output_dir = PROJECT_ROOT / "dist"

        print(f"Package: teambition-mcp {version}")
        print(f"Repository: {repository_url}")
        print(f"Simple index: {simple_index}")
        print("Credentials: loaded from registry file (values hidden)")

        if not args.skip_build:
            clear_output_dir(output_dir, PROJECT_ROOT)
            output_dir.mkdir(parents=True, exist_ok=True)
            run(
                [
                    "uv",
                    "build",
                    "--no-cache",
                    "--wheel",
                    "--sdist",
                    "--out-dir",
                    str(output_dir),
                ],
                cwd=PROJECT_ROOT,
            )

        artifacts = find_distributions(output_dir, version)
        print("Artifacts:")
        for artifact in artifacts:
            print(f"  - {artifact}")

        if args.dry_run:
            print("Dry run complete; nothing was uploaded.")
            return 0

        upload_env = os.environ.copy()
        upload_env.update(
            {
                "TWINE_USERNAME": registry["username"],
                "TWINE_PASSWORD": registry["password"],
                "TWINE_REPOSITORY_URL": repository_url,
                "TWINE_NON_INTERACTIVE": "true",
            }
        )
        upload_command = [
            "uv",
            "run",
            "--no-project",
            "--with",
            "twine>=6,<7",
            "python",
            "-m",
            "twine",
            "upload",
            "--non-interactive",
            "--disable-progress-bar",
        ]
        upload_command.extend(str(path) for path in artifacts)
        run(upload_command, cwd=PROJECT_ROOT, env=upload_env)

        print("Upload complete.")
        print(
            "Install the wheel with your Nexus index, or configure an MCP client "
            "to launch the installed teambition-mcp command."
        )
        return 0
    except (PublishError, FileNotFoundError, subprocess.CalledProcessError) as exc:
        print(f"Publish failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
