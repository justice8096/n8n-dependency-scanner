# n8n-dependency-scanner

Scans n8n workflow JSON files, identifies which community node packages they require, checks whether those packages are installed, and optionally installs missing ones.

Useful for anyone who self-hosts n8n, imports workflows from others, or wants to automate environment setup.

## How It Works

The scanner extracts every node type from your workflow JSONs, maps each to its npm package name, and classifies them as built-in or community:

- **Built-in packages** (`n8n-nodes-base`, `@n8n/n8n-nodes-langchain`, `@n8n/n8n-nodes-ai`) — always present, never need installation
- **Community packages** — checked against the running n8n instance (via REST API) or the filesystem (`~/.n8n/nodes/node_modules/`)

### Package Name Detection

n8n node types follow the pattern `package.NodeName` or `@scope/package.NodeName`:

| Node Type | Detected Package |
|-----------|-----------------|
| `n8n-nodes-base.code` | `n8n-nodes-base` (built-in) |
| `@n8n/n8n-nodes-langchain.lmChatAnthropic` | `@n8n/n8n-nodes-langchain` (built-in) |
| `n8n-nodes-mypkg.myNode` | `n8n-nodes-mypkg` (community) |

## Installation

```bash
pip install n8n-dependency-scanner
```

Or install from source:

```bash
git clone https://github.com/justice8096/n8n-dependency-scanner.git
cd n8n-dependency-scanner
pip install -e .
```

## Usage

### Check only (default)

```bash
n8n-scan ./my-workflows
```

### Check and install missing packages

```bash
n8n-scan ./my-workflows --install
```

Uses `n8n install <package>` under the hood (requires n8n on PATH).

### Custom n8n API URL

```bash
n8n-scan ./my-workflows --api-url http://192.168.1.10:5678
```

### JSON output (for scripting / CI)

```bash
n8n-scan ./my-workflows --json
```

Returns a JSON object listing all packages, their types, and installation status. Exit code 1 if anything is missing.

### Custom nodes directory

```bash
n8n-scan ./my-workflows --nodes-dir /custom/path/.n8n/nodes/node_modules
```

## Python API

```python
from pathlib import Path
from n8n_dependency_scanner.scanner import scan

result = scan(
    workflows_dir=Path("./my-workflows"),
    api_url="http://localhost:5678",
)

for pkg in result.missing_packages:
    print(f"Missing: {pkg.name} (uses: {', '.join(pkg.node_types)})")
```

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src/ tests/
mypy src/
```

## License

MIT
