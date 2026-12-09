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

Output:
```
============================================================
n8n Workflow Dependency Scanner
============================================================
Workflows dir : ./my-workflows
n8n API       : http://localhost:5678
Mode          : CHECK ONLY

Found 3 package(s) total:
    (built-in)   n8n-nodes-base
               node types: n8n-nodes-base.code, n8n-nodes-base.httpRequest
    (community)  n8n-nodes-slack
               node types: n8n-nodes-slack.message
    (community)  n8n-nodes-telegram
               node types: n8n-nodes-telegram.send

Checking 2 community package(s) ...

  [✓] n8n-nodes-slack
  [✗] n8n-nodes-telegram

Missing package(s): n8n-nodes-telegram

Run with --install to install them automatically:
  n8n-scan ./my-workflows --install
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

Example output:
```json
{
  "total_workflows": 2,
  "packages": {
    "n8n-nodes-base": {
      "is_builtin": true,
      "is_installed": null,
      "node_types": ["n8n-nodes-base.code", "n8n-nodes-base.httpRequest"]
    },
    "n8n-nodes-slack": {
      "is_builtin": false,
      "is_installed": true,
      "node_types": ["n8n-nodes-slack.message"]
    },
    "n8n-nodes-telegram": {
      "is_builtin": false,
      "is_installed": false,
      "node_types": ["n8n-nodes-telegram.send"]
    }
  },
  "missing": ["n8n-nodes-telegram"]
}
```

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
    print(f"Missing: {pkg.name} (uses: {', '.join(pkg.node_types)})\"")

# Access results programmatically
print(f"Total packages: {len(result.packages)}")
print(f"Built-in: {len(result.builtin_packages)}")
print(f"Community: {len(result.community_packages)}")
print(f"Missing: {len(result.missing_packages)}")
```

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src/ tests/
mypy src/
```

## License

CC0-1.0. See `LICENSE`.
