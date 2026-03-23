"""
Core scanning and resolution logic for n8n workflow dependencies.

Provides functions to:
  - Parse n8n workflow JSONs and extract node types
  - Map node types to npm package names
  - Distinguish built-in vs. community packages
  - Check installation status via n8n REST API or filesystem
  - Install missing packages via `n8n install`
"""

from __future__ import annotations

import json
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

# ── Constants ──────────────────────────────────────────────────────────────────

# Packages that ship with n8n — never need community installation
BUILTIN_PACKAGES: set[str] = {
    "n8n-nodes-base",
    "@n8n/n8n-nodes-langchain",
    "@n8n/n8n-nodes-ai",
}

DEFAULT_API_URL = "http://localhost:5678"
DEFAULT_N8N_NODES_DIR = Path.home() / ".n8n" / "nodes" / "node_modules"


# ── Data Classes ───────────────────────────────────────────────────────────────


@dataclass
class PackageInfo:
    """Information about a detected npm package."""

    name: str
    is_builtin: bool
    node_types: set[str] = field(default_factory=set)
    is_installed: bool | None = None  # None = not checked yet


@dataclass
class ScanResult:
    """Result of scanning workflows and checking package installation status."""

    total_workflows: int = 0
    packages: dict[str, PackageInfo] = field(default_factory=dict)

    @property
    def builtin_packages(self) -> list[PackageInfo]:
        return [p for p in self.packages.values() if p.is_builtin]

    @property
    def community_packages(self) -> list[PackageInfo]:
        return [p for p in self.packages.values() if not p.is_builtin]

    @property
    def missing_packages(self) -> list[PackageInfo]:
        return [p for p in self.community_packages if p.is_installed is False]

    @property
    def installed_packages(self) -> list[PackageInfo]:
        return [p for p in self.community_packages if p.is_installed is True]


# ── Package Name Extraction ────────────────────────────────────────────────────


def type_to_package(node_type: str) -> str | None:
    """
    Convert an n8n node type string to its npm package name.
    Returns None for unknown / internal types.

    Examples:
        "n8n-nodes-base.code"          -> "n8n-nodes-base"
        "@n8n/n8n-nodes-langchain.lm"  -> "@n8n/n8n-nodes-langchain"
        "n8n-nodes-mypkg.myNode"       -> "n8n-nodes-mypkg"
    """
    if not node_type or "." not in node_type:
        return None

    if node_type.startswith("@"):
        # Scoped package: @scope/pkg.NodeClass
        parts = node_type.rsplit(".", 1)
        return parts[0] if len(parts) == 2 else None
    else:
        # Unscoped: pkg.NodeClass
        return node_type.split(".")[0]


# ── Workflow Scanning ──────────────────────────────────────────────────────────


def scan_workflows(workflows_dir: Path) -> dict[str, set[str]]:
    """
    Walk all .json files in workflows_dir and collect every unique node type
    grouped by npm package.

    Returns: {package_name: {node_type, ...}}
    """
    packages: dict[str, set[str]] = {}

    for json_file in sorted(workflows_dir.glob("*.json")):
        try:
            wf = json.loads(json_file.read_text(encoding="utf-8"))
        except Exception:
            continue

        for node in wf.get("nodes", []):
            ntype = node.get("type", "")
            pkg = type_to_package(ntype)
            if pkg:
                packages.setdefault(pkg, set()).add(ntype)

    return packages


# ── Installation Checking ──────────────────────────────────────────────────────


def fetch_installed_via_api(api_url: str) -> set[str] | None:
    """
    Query the n8n REST API for installed community nodes.
    Returns a set of package names, or None if the API is unreachable.
    """
    url = api_url.rstrip("/") + "/rest/nodes"
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
            nodes_list = data.get("data", data) if isinstance(data, dict) else data
            return {
                item["name"]
                for item in nodes_list
                if isinstance(item, dict) and "name" in item
            }
    except Exception:
        return None


def is_installed_on_filesystem(
    package: str, nodes_dir: Path | None = None
) -> bool:
    """
    Check whether a community package exists in the n8n user nodes directory.
    """
    if nodes_dir is None:
        nodes_dir = DEFAULT_N8N_NODES_DIR
    pkg_path = nodes_dir / package / "package.json"
    return pkg_path.exists()


def check_installed(
    package: str,
    api_installed: set[str] | None,
    nodes_dir: Path | None = None,
) -> bool:
    """
    Return True if package is installed, using API result first, then filesystem.
    """
    if api_installed is not None:
        return package in api_installed
    return is_installed_on_filesystem(package, nodes_dir)


# ── Installation ───────────────────────────────────────────────────────────────


def install_package(package: str) -> bool:
    """
    Run `n8n install <package>`. Returns True on success.
    """
    result = subprocess.run(
        ["n8n", "install", package],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


# ── Full Scan ──────────────────────────────────────────────────────────────────


def scan(
    workflows_dir: Path,
    api_url: str = DEFAULT_API_URL,
    nodes_dir: Path | None = None,
    check_installation: bool = True,
) -> ScanResult:
    """
    Perform a full scan: parse workflows, classify packages, optionally check installation.
    Returns a ScanResult with all findings.
    """
    result = ScanResult()
    result.total_workflows = len(list(workflows_dir.glob("*.json")))

    # Scan workflows
    raw_packages = scan_workflows(workflows_dir)

    # Build PackageInfo objects
    for pkg_name, node_types in raw_packages.items():
        result.packages[pkg_name] = PackageInfo(
            name=pkg_name,
            is_builtin=pkg_name in BUILTIN_PACKAGES,
            node_types=node_types,
        )

    # Check installation
    if check_installation:
        community = [p for p in result.packages.values() if not p.is_builtin]
        if community:
            api_installed = fetch_installed_via_api(api_url)
            for pkg in community:
                pkg.is_installed = check_installed(
                    pkg.name, api_installed, nodes_dir
                )

    return result
