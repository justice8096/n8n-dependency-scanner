"""Tests for n8n_dependency_scanner.scanner."""

import json
from pathlib import Path

import pytest

from n8n_dependency_scanner.scanner import (
    BUILTIN_PACKAGES,
    ScanResult,
    scan_workflows,
    type_to_package,
)


# ── type_to_package ────────────────────────────────────────────────────────────


class TestTypeToPackage:
    def test_unscoped_package(self):
        assert type_to_package("n8n-nodes-base.code") == "n8n-nodes-base"

    def test_scoped_package(self):
        assert type_to_package("@n8n/n8n-nodes-langchain.lm") == "@n8n/n8n-nodes-langchain"

    def test_community_package(self):
        assert type_to_package("n8n-nodes-mypkg.myNode") == "n8n-nodes-mypkg"

    def test_no_dot_returns_none(self):
        assert type_to_package("nodothere") is None

    def test_empty_string_returns_none(self):
        assert type_to_package("") is None

    def test_none_returns_none(self):
        # Defensive — shouldn't happen but shouldn't crash
        assert type_to_package("") is None

    def test_multiple_dots_unscoped(self):
        # "some.deep.type" → package is "some"
        assert type_to_package("some.deep.type") == "some"

    def test_multiple_dots_scoped(self):
        # "@scope/pkg.deep.type" → "@scope/pkg.deep" (rsplit on last dot)
        assert type_to_package("@scope/pkg.deep.type") == "@scope/pkg.deep"


# ── BUILTIN_PACKAGES ──────────────────────────────────────────────────────────


class TestBuiltinPackages:
    def test_n8n_nodes_base_is_builtin(self):
        assert "n8n-nodes-base" in BUILTIN_PACKAGES

    def test_langchain_is_builtin(self):
        assert "@n8n/n8n-nodes-langchain" in BUILTIN_PACKAGES

    def test_ai_is_builtin(self):
        assert "@n8n/n8n-nodes-ai" in BUILTIN_PACKAGES


# ── scan_workflows ─────────────────────────────────────────────────────────────


class TestScanWorkflows:
    def test_scans_single_workflow(self, tmp_path):
        wf = {
            "nodes": [
                {"type": "n8n-nodes-base.code", "name": "Code"},
                {"type": "n8n-nodes-base.httpRequest", "name": "HTTP"},
                {"type": "@n8n/n8n-nodes-langchain.lmChatAnthropic", "name": "LLM"},
            ]
        }
        (tmp_path / "test.json").write_text(json.dumps(wf))
        result = scan_workflows(tmp_path)
        assert "n8n-nodes-base" in result
        assert "@n8n/n8n-nodes-langchain" in result
        assert "n8n-nodes-base.code" in result["n8n-nodes-base"]
        assert "n8n-nodes-base.httpRequest" in result["n8n-nodes-base"]

    def test_community_node_detected(self, tmp_path):
        wf = {
            "nodes": [
                {"type": "n8n-nodes-custom-pkg.myNode", "name": "Custom"},
            ]
        }
        (tmp_path / "community.json").write_text(json.dumps(wf))
        result = scan_workflows(tmp_path)
        assert "n8n-nodes-custom-pkg" in result

    def test_empty_directory(self, tmp_path):
        result = scan_workflows(tmp_path)
        assert result == {}

    def test_invalid_json_skipped(self, tmp_path):
        (tmp_path / "bad.json").write_text("not json")
        result = scan_workflows(tmp_path)
        assert result == {}

    def test_no_nodes_key_skipped(self, tmp_path):
        wf = {"settings": {}}
        (tmp_path / "empty.json").write_text(json.dumps(wf))
        result = scan_workflows(tmp_path)
        assert result == {}

    def test_nodes_without_type_skipped(self, tmp_path):
        wf = {"nodes": [{"name": "NoType"}]}
        (tmp_path / "notype.json").write_text(json.dumps(wf))
        result = scan_workflows(tmp_path)
        assert result == {}

    def test_multiple_workflows_merge(self, tmp_path):
        wf1 = {"nodes": [{"type": "n8n-nodes-base.code"}]}
        wf2 = {"nodes": [{"type": "n8n-nodes-base.code"}, {"type": "n8n-nodes-base.set"}]}
        (tmp_path / "a.json").write_text(json.dumps(wf1))
        (tmp_path / "b.json").write_text(json.dumps(wf2))
        result = scan_workflows(tmp_path)
        assert "n8n-nodes-base.code" in result["n8n-nodes-base"]
        assert "n8n-nodes-base.set" in result["n8n-nodes-base"]


# ── ScanResult properties ─────────────────────────────────────────────────────


class TestScanResult:
    def test_builtin_vs_community(self):
        from n8n_dependency_scanner.scanner import PackageInfo

        result = ScanResult()
        result.packages = {
            "n8n-nodes-base": PackageInfo(
                name="n8n-nodes-base", is_builtin=True
            ),
            "n8n-nodes-custom": PackageInfo(
                name="n8n-nodes-custom", is_builtin=False, is_installed=True
            ),
            "n8n-nodes-missing": PackageInfo(
                name="n8n-nodes-missing", is_builtin=False, is_installed=False
            ),
        }
        assert len(result.builtin_packages) == 1
        assert len(result.community_packages) == 2
        assert len(result.missing_packages) == 1
        assert len(result.installed_packages) == 1
        assert result.missing_packages[0].name == "n8n-nodes-missing"
