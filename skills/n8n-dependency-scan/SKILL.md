---
name: n8n-dependency-scan
description: "Scan n8n workflows to identify and install missing community node packages"
version: 0.1.0
---

# n8n Dependency Scanner Skill

Use this skill when the user wants to check which community nodes an n8n workflow requires, find missing packages, or prepare an n8n instance for importing workflows.

## When to use
- User shares an n8n workflow JSON and asks "what nodes does this need?"
- User is migrating workflows between n8n instances
- User wants to verify all community packages are installed

## How to use

1. Find the workflow JSON file(s)
2. Run the scanner:
   ```bash
   n8n-scan <workflow.json> --api-url http://localhost:5678
   ```
3. To auto-install missing packages:
   ```bash
   n8n-scan <workflow.json> --api-url http://localhost:5678 --install
   ```
4. For machine-readable output:
   ```bash
   n8n-scan <workflow.json> --json
   ```

## Key behaviors
- Maps node types to npm package names (handles @scope/package.NodeName patterns)
- Distinguishes built-in nodes from community packages
- Checks installation via n8n REST API or filesystem scan of ~/.n8n/nodes/
- The `--install` flag uses `npm install` in the n8n nodes directory
