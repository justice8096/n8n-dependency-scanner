#!/usr/bin/env python3
"""
CLI entry point for n8n-dependency-scanner.

Usage:
    n8n-scan <workflows-dir>                              # check only
    n8n-scan <workflows-dir> --install                    # check + install
    n8n-scan <workflows-dir> --api-url http://host:5678   # custom n8n URL
    n8n-scan <workflows-dir> --json                       # machine-readable output
    n8n-scan --help
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .scanner import (
    DEFAULT_API_URL,
    install_package,
    scan,
)


def print_usage() -> None:
    print(
        """n8n-scan — n8n Workflow Dependency Scanner

Usage:
    n8n-scan <workflows-dir> [options]

Arguments:
    workflows-dir   Directory containing n8n workflow JSON files

Options:
    --install       Install missing community packages automatically (uses `n8n install`)
    --api-url URL   n8n REST API URL for checking installed nodes (default: http://localhost:5678)
    --nodes-dir DIR Override the n8n user nodes directory for filesystem check
    --json          Output results as JSON (for scripting/CI)
    --help          Show this help message
"""
    )


def main() -> None:
    args = sys.argv[1:]

    do_install = "--install" in args
    output_json = "--json" in args
    show_help = "--help" in args or "-h" in args

    if show_help:
        print_usage()
        sys.exit(0)

    api_url = DEFAULT_API_URL
    nodes_dir: Path | None = None
    positional: list[str] = []

    i = 0
    while i < len(args):
        if args[i] == "--api-url" and i + 1 < len(args):
            api_url = args[i + 1]
            i += 2
        elif args[i] == "--nodes-dir" and i + 1 < len(args):
            nodes_dir = Path(args[i + 1])
            i += 2
        elif args[i].startswith("--"):
            i += 1
        else:
            positional.append(args[i])
            i += 1

    if not positional:
        print("ERROR: <workflows-dir> is required.\n")
        print_usage()
        sys.exit(1)

    workflows_dir = Path(positional[0])

    if not workflows_dir.exists():
        print(f"ERROR: Workflows directory not found: {workflows_dir}")
        sys.exit(1)

    # Run scan
    result = scan(
        workflows_dir,
        api_url=api_url,
        nodes_dir=nodes_dir,
        check_installation=True,
    )

    # JSON output
    if output_json:
        output = {
            "total_workflows": result.total_workflows,
            "packages": {
                name: {
                    "is_builtin": pkg.is_builtin,
                    "is_installed": pkg.is_installed,
                    "node_types": sorted(pkg.node_types),
                }
                for name, pkg in result.packages.items()
            },
            "missing": [p.name for p in result.missing_packages],
        }
        print(json.dumps(output, indent=2))
        if result.missing_packages:
            sys.exit(1)
        sys.exit(0)

    # Human-readable output
    print("=" * 60)
    print("n8n Workflow Dependency Scanner")
    print("=" * 60)
    print(f"Workflows dir : {workflows_dir}")
    print(f"n8n API       : {api_url}")
    print(f"Mode          : {'CHECK + INSTALL' if do_install else 'CHECK ONLY'}")
    print()

    if not result.packages:
        print("No node types found — is the workflows directory empty?")
        sys.exit(0)

    print(f"Found {len(result.packages)} package(s) total:")
    for pkg in sorted(result.packages.values(), key=lambda p: p.name):
        tag = "(built-in)" if pkg.is_builtin else "(community)"
        types_str = ", ".join(sorted(pkg.node_types))
        print(f"    {tag:12}  {pkg.name}")
        print(f"               node types: {types_str}")
    print()

    community = result.community_packages
    if not community:
        print("All packages are built-in to n8n — nothing to install.")
        sys.exit(0)

    print(f"Checking {len(community)} community package(s) ...")
    print()

    for pkg in sorted(community, key=lambda p: p.name):
        marker = "\u2713" if pkg.is_installed else "\u2717"
        print(f"  [{marker}] {pkg.name}")
    print()

    missing = result.missing_packages
    if not missing:
        print("All community packages are installed.")
        sys.exit(0)

    print(f"Missing package(s): {', '.join(p.name for p in missing)}")

    if not do_install:
        print()
        print("Run with --install to install them automatically:")
        print(f"  n8n-scan {workflows_dir} --install")
        sys.exit(1)

    print()
    print("Installing missing packages ...")
    failed: list[str] = []
    for pkg in missing:
        print(f"  Installing {pkg.name} ...", flush=True)
        ok = install_package(pkg.name)
        if ok:
            print(f"    OK — {pkg.name} installed.")
        else:
            print(f"    FAILED — {pkg.name}")
            failed.append(pkg.name)

    print()
    if failed:
        print(f"ERROR: {len(failed)} package(s) failed to install: {', '.join(failed)}")
        print("You may need to install them manually:")
        for pkg_name in failed:
            print(f"  n8n install {pkg_name}")
        sys.exit(1)
    else:
        print(f"Done — {len(missing)} package(s) installed successfully.")
        sys.exit(0)


if __name__ == "__main__":
    main()
