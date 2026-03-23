# n8n Dependency Scanner

## Purpose
Scans n8n workflow JSON files, identifies required community node packages, checks installation status, and optionally installs missing ones.

## Tools & Stack
- **Python** 3.10+ (no external dependencies)
- **n8n** REST API or filesystem for installation checking

## Directory Structure
```
src/n8n_dependency_scanner/
  __init__.py          — Package init, version
  scanner.py           — Core scanning, package detection, installation logic
  cli.py               — CLI entry point (n8n-scan command)
tests/
  test_scanner.py      — 19 tests covering type mapping, scanning, edge cases
```

## Key Commands
```bash
# Check only
n8n-scan ./workflows

# Check and install
n8n-scan ./workflows --install

# Custom n8n API URL
n8n-scan ./workflows --api-url http://192.168.1.10:5678

# JSON output for CI
n8n-scan ./workflows --json
```

## Package Name Detection
- `n8n-nodes-base.code` → `n8n-nodes-base` (built-in)
- `@n8n/n8n-nodes-langchain.lm` → `@n8n/n8n-nodes-langchain` (built-in)
- `n8n-nodes-mypkg.myNode` → `n8n-nodes-mypkg` (community)

## Built-in Packages (never need installation)
- n8n-nodes-base
- @n8n/n8n-nodes-langchain
- @n8n/n8n-nodes-ai

## Installation Check Strategy
1. GET <api-url>/rest/nodes — when n8n is running
2. Filesystem: ~/.n8n/nodes/node_modules/<package>/package.json

## Technical Notes
- Zero external dependencies — uses only Python stdlib
- Handles scoped packages (@scope/pkg.NodeName)
- Installation via `n8n install <package>` (requires n8n on PATH)
