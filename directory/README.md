# n8n Dependency Scan

A Claude skill that reads n8n workflow files and lists the community node packages they need.

It is a set of instructions for Claude. It holds no program. Claude reads your workflow files itself, so the report is marked as not machine-checked.

This is an independent project. It is not affiliated with or endorsed by n8n.

## What it does

- Lists every node type in your workflows.
- Works out the package each one comes from.
- Separates the packages that ship with n8n from community packages.
- Checks your n8n user folder for installed packages, if you let it read that folder.

It installs nothing and calls no service. You add missing packages yourself, in n8n under Settings, then Community Nodes.

## How to use it

Ask Claude, for example: "what packages do the workflows in ./workflows need?"

## Data and privacy

- The skill collects nothing and sends nothing.
- Claude reads the workflow files you name. Workflows can hold tokens and addresses. The skill tells Claude not to repeat them.
- Your Claude conversation is covered by Anthropic's privacy policy: https://www.anthropic.com/legal/privacy

## Licence

CC0-1.0. See `LICENSE`.
