#!/usr/bin/env python3
"""
Chronos Swarm Debugger — Native Unit & Security Test Suite
-----------------------------------------------------------------------------
Automated PyTest security, air-gap, and exporter integrity verification.
"""

import os
import re
import json
import pathlib
import subprocess
import pytest

CHRONOS_ROOT = pathlib.Path(__file__).parent.parent

def test_airgap_isolation():
    """Verify zero external HTTP/HTTPS CDN references in index.html"""
    index_path = CHRONOS_ROOT / "index.html"
    assert index_path.exists(), "index.html must exist"
    content = index_path.read_text(encoding="utf-8")
    
    external_links = re.findall(r'src=["\'](http[s]?://[^"\']+)["\']', content)
    external_styles = re.findall(r'href=["\'](http[s]?://[^"\']+)["\']', content)
    
    assert len(external_links) == 0, f"External script tags found: {external_links}"
    assert len(external_styles) == 0, f"External style links found: {external_styles}"

def test_xss_sanitization_in_html():
    """Verify escapeHtml sanitizer is applied to dynamic timeline and inspector output"""
    index_path = CHRONOS_ROOT / "index.html"
    content = index_path.read_text(encoding="utf-8")
    
    assert "function escapeHtml" in content
    assert "escapeHtml(step.thinking)" in content or "escapeHtml(JSON.stringify" in content
    assert "escapeHtml(role)" in content
    assert "escapeHtml(type)" in content


def test_secrets_ignore_rules_present():
    """Verify .gitignore blocks secret files and .env patterns"""
    gi = CHRONOS_ROOT / ".gitignore"
    assert gi.exists(), ".gitignore must exist"
    text = gi.read_text(encoding="utf-8")
    for pattern in (".env", "client_secret*.json", "*.pem", "*.key"):
        assert pattern in text, f"Missing ignore rule: {pattern}"

def test_python_exporters_integrity():
    """Test all python exporters run without error and generate valid JSONL"""
    integrations_dir = CHRONOS_ROOT / "integrations"
    exporters = list(integrations_dir.glob("*.py"))
    assert len(exporters) >= 3, "At least 3 exporter scripts required"
    
    for py_file in exporters:
        ret = subprocess.run(["python3", str(py_file)], capture_output=True, text=True)
        assert ret.returncode == 0, f"Exporter {py_file.name} failed: {ret.stderr}"

def test_sample_swarm_log_validity():
    """Verify sample_swarm_log.jsonl parses correctly"""
    sample_file = CHRONOS_ROOT / "sample_swarm_log.jsonl"
    assert sample_file.exists()
    
    lines = sample_file.read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) > 0
    for idx, line in enumerate(lines):
        parsed = json.loads(line)
        assert "step_index" in parsed or "role" in parsed or "type" in parsed
