#!/usr/bin/env python3
"""
Chronos Swarm Debugger — Native Unit & Security Test Suite
-----------------------------------------------------------------------------
Automated PyTest security, air-gap, CI pinning, and exporter integrity verification.
"""

import json
import pathlib
import re
import subprocess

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


def test_no_dangerous_js_sinks_or_network_apis():
    """Verify index.html avoids eval, dynamic Function, document.write, and network APIs"""
    content = (CHRONOS_ROOT / "index.html").read_text(encoding="utf-8")
    for forbidden in (r"\beval\s*\(", r"new\s+Function\s*\(", r"document\.write\s*\(", r"\bfetch\s*\(", r"XMLHttpRequest", r"new\s+WebSocket\s*\("):
        assert not re.search(forbidden, content), f"Forbidden JS pattern present: {forbidden}"


def test_xss_sanitization_in_html():
    """Verify escapeHtml sanitizer is applied to dynamic timeline and inspector output"""
    content = (CHRONOS_ROOT / "index.html").read_text(encoding="utf-8")

    assert "function escapeHtml" in content
    assert "escapeHtml(step.thinking)" in content or "escapeHtml(JSON.stringify" in content
    assert "escapeHtml(role)" in content
    assert "escapeHtml(type)" in content


def test_prototype_pollution_guard_and_escape_html():
    """Verify index.html avoids Object.assign on parsed JSON and escapes all 5 HTML metacharacters"""
    content = (CHRONOS_ROOT / "index.html").read_text(encoding="utf-8")
    assert "Object.assign(" not in content
    assert "__proto__" not in content
    assert "substring(0, 100)" not in content
    assert "function loadTraceFromHash" in content
    for ch in ("&amp;", "&lt;", "&gt;", "&quot;", "&#39;"):
        assert ch in content, f"Missing HTML escape target {ch} in escapeHtml"


def test_readme_relative_links_exist():
    """Verify every relative markdown link in README.md resolves to an existing file"""
    readme = (CHRONOS_ROOT / "README.md").read_text(encoding="utf-8")
    rel_links = re.findall(r"\]\(([^)#http][^)]*)\)", readme)
    assert len(rel_links) > 0
    for target in rel_links:
        assert (CHRONOS_ROOT / target.split("#")[0]).exists(), f"Broken README link: {target}"


def test_secrets_ignore_rules_present():
    """Verify .gitignore blocks secret files and .env patterns"""
    gi = CHRONOS_ROOT / ".gitignore"
    assert gi.exists(), ".gitignore must exist"
    text = gi.read_text(encoding="utf-8")
    for pattern in (".env", "client_secret*.json", "*.pem", "*.key"):
        assert pattern in text, f"Missing ignore rule: {pattern}"


def test_ci_workflow_sha_pinned_and_least_privilege():
    """Verify GitHub Actions workflow pins every uses: action to a 40-char commit SHA and sets permissions"""
    wf = CHRONOS_ROOT / ".github" / "workflows" / "chronos_ci.yml"
    assert wf.exists(), "chronos_ci.yml must exist"
    text = wf.read_text(encoding="utf-8")
    assert "permissions:" in text, "Workflow must declare explicit permissions"
    uses_refs = re.findall(r"uses:\s*([^\s#]+)", text)
    assert len(uses_refs) >= 3, "Expected checkout, setup-python, and gitleaks actions"
    for ref in uses_refs:
        assert re.search(r"@[0-9a-f]{40}$", ref), f"Action not pinned to 40-char commit SHA: {ref}"


def test_python_exporters_integrity(tmp_path):
    """Test all python exporters run in an isolated cwd without mutating tracked sample files"""
    integrations_dir = CHRONOS_ROOT / "integrations"
    exporters = list(integrations_dir.glob("*.py"))
    assert len(exporters) >= 3, "At least 3 exporter scripts required"

    for py_file in exporters:
        ret = subprocess.run(["python3", str(py_file)], cwd=str(tmp_path), capture_output=True, text=True)
        assert ret.returncode == 0, f"Exporter {py_file.name} failed: {ret.stderr}"


def test_sample_swarm_log_validity():
    """Verify sample_swarm_log.jsonl parses correctly"""
    sample_file = CHRONOS_ROOT / "sample_swarm_log.jsonl"
    assert sample_file.exists()

    lines = sample_file.read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) > 0
    for line in lines:
        parsed = json.loads(line)
        assert "step_index" in parsed or "role" in parsed or "type" in parsed
