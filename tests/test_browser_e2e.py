#!/usr/bin/env python3
"""
Chronos Swarm Debugger v2.0 — Real Headless Chrome / Chromium E2E Verification Suite
------------------------------------------------------------------------------------
Drives a real headless Chrome/Chromium browser over the Chrome DevTools Protocol (CDP)
against file:///.../index.html with ZERO third-party driver bloat:
  1. Enforces real Blink Content-Security-Policy (outbound fetch() blocked by browser).
  2. Real window DragEvent('drop') with mixed valid + malformed JSONL -> verifies visible
     accepted/rejected counts and expandable Parse Diagnostics Drawer.
  3. Deep payload search inside `thinking`, `content`, and `state` + empty-step fallback.
  4. Structural Before->After State Diff (`+added`, `~changed`) & keyboard shortcuts.
  5. Interactive SVG Execution DAG branching graph & node-click navigation.
  6. 5,000-step virtualization (< 50 live `.step-item` DOM nodes, < 500ms load).
  7. Consent-gated `#trace=` Share dialog (zero hash mutation prior to consent + secret scrubbing).
  8. Mobile 375x812 responsive stacked layout verification (`getComputedStyle`).
"""

from __future__ import annotations

import base64
import json
import pathlib
import shutil
import subprocess
import tempfile
import textwrap
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
INDEX_URL = (ROOT / "index.html").resolve().as_uri()


def find_chrome_binary() -> str | None:
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    for c in candidates:
        if c and pathlib.Path(c).exists():
            return str(c)
    return None


def run_cdp_script(js_assertions_body: str, viewport_w: int = 1280, viewport_h: int = 800) -> dict:
    chrome_bin = find_chrome_binary()
    if not chrome_bin:
        pytest.skip("No Chrome/Chromium binary found on host")
    node_bin = shutil.which("node") or "/opt/homebrew/bin/node"
    if not pathlib.Path(node_bin).exists():
        pytest.skip("Node.js runtime not found for WebSocket CDP harness")

    harness = textwrap.dedent(
        """
        const { spawn } = require('node:child_process');
        const fs = require('node:fs');
        const os = require('node:os');
        const path = require('node:path');

        const chromeBin = process.env.CHROME_BIN;
        const targetUrl = process.env.TARGET_URL;
        const vw = Number(process.env.VIEWPORT_W || 1280);
        const vh = Number(process.env.VIEWPORT_H || 800);
        const userDir = fs.mkdtempSync(path.join(os.tmpdir(), 'chronos-cdp-'));

        const chrome = spawn(chromeBin, [
          '--headless=new',
          '--disable-gpu',
          '--no-sandbox',
          '--no-first-run',
          '--no-default-browser-check',
          '--allow-file-access-from-files',
          `--window-size=${vw},${vh}`,
          `--user-data-dir=${userDir}`,
          '--remote-debugging-port=0',
          'about:blank'
        ], { stdio: ['ignore', 'pipe', 'pipe'] });

        function cleanup(code) {
          try { chrome.kill('SIGKILL'); } catch (_) {}
          try { fs.rmSync(userDir, { recursive: true, force: true }); } catch (_) {}
          process.exit(code);
        }

        let wsUrl = null;
        let stderrBuf = '';
        const bootTimer = setTimeout(() => {
          console.error('CDP boot timeout. stderr:', stderrBuf);
          cleanup(2);
        }, 12000);

        chrome.stderr.on('data', (chunk) => {
          stderrBuf += chunk.toString('utf8');
          const m = stderrBuf.match(/DevTools listening on (ws:\\/\\/[^\\s]+)/);
          if (m && !wsUrl) {
            wsUrl = m[1];
            clearTimeout(bootTimer);
            driveBrowser(wsUrl).then((res) => {
              console.log('__CDP_RESULT__' + JSON.stringify(res));
              cleanup(0);
            }).catch((err) => {
              console.error('CDP test error:', err);
              cleanup(1);
            });
          }
        });

        function connectCdpWebSocket(wsUrl) {
          const http = require('node:http');
          const crypto = require('node:crypto');
          const u = new URL(wsUrl);
          return new Promise((resolve, reject) => {
            const key = crypto.randomBytes(16).toString('base64');
            const req = http.request({
              hostname: u.hostname,
              port: Number(u.port),
              path: u.pathname + u.search,
              headers: {
                Connection: 'Upgrade',
                Upgrade: 'websocket',
                'Sec-WebSocket-Key': key,
                'Sec-WebSocket-Version': '13',
              },
            });
            req.on('error', reject);
            req.on('upgrade', (_res, socket, head) => {
              let buf = head && head.length ? Buffer.from(head) : Buffer.alloc(0);
              const api = {
                onmessage: null,
                send(text) {
                  const data = Buffer.from(text, 'utf8');
                  const mask = crypto.randomBytes(4);
                  let header;
                  if (data.length < 126) {
                    header = Buffer.from([0x81, 0x80 | data.length]);
                  } else if (data.length < 65536) {
                    header = Buffer.alloc(4);
                    header[0] = 0x81;
                    header[1] = 0x80 | 126;
                    header.writeUInt16BE(data.length, 2);
                  } else {
                    header = Buffer.alloc(10);
                    header[0] = 0x81;
                    header[1] = 0x80 | 127;
                    header.writeBigUInt64BE(BigInt(data.length), 2);
                  }
                  const masked = Buffer.alloc(data.length);
                  for (let i = 0; i < data.length; i++) masked[i] = data[i] ^ mask[i & 3];
                  socket.write(Buffer.concat([header, mask, masked]));
                },
                close() {
                  try { socket.end(); } catch {}
                },
              };
              socket.on('data', (chunk) => {
                buf = Buffer.concat([buf, chunk]);
                while (buf.length >= 2) {
                  const opcode = buf[0] & 0x0f;
                  let len = buf[1] & 0x7f;
                  let offset = 2;
                  if (len === 126) {
                    if (buf.length < 4) return;
                    len = buf.readUInt16BE(2);
                    offset = 4;
                  } else if (len === 127) {
                    if (buf.length < 10) return;
                    len = Number(buf.readBigUInt64BE(2));
                    offset = 10;
                  }
                  if (buf.length < offset + len) return;
                  const payload = buf.subarray(offset, offset + len);
                  buf = buf.subarray(offset + len);
                  if (opcode === 0x8) {
                    socket.end();
                    return;
                  }
                  if (opcode === 0x1 && api.onmessage) {
                    api.onmessage({ data: payload.toString('utf8') });
                  }
                }
              });
              resolve(api);
            });
            req.end();
          });
        }

        async function driveBrowser(browserWsUrl) {
          const bws = await connectCdpWebSocket(browserWsUrl);
          let msgId = 1;
          const pending = new Map();
          const events = [];
          bws.onmessage = (ev) => {
            const msg = JSON.parse(String(ev.data));
            if (msg.id && pending.has(msg.id)) {
              const { resolve, reject } = pending.get(msg.id);
              pending.delete(msg.id);
              if (msg.error) reject(new Error(JSON.stringify(msg.error)));
              else resolve(msg.result);
            } else if (msg.method) {
              events.push(msg);
            }
          };
          const send = (method, params = {}, sessionId = undefined) => new Promise((resolve, reject) => {
            const id = msgId++;
            pending.set(id, { resolve, reject });
            const payload = { id, method, params };
            if (sessionId) payload.sessionId = sessionId;
            bws.send(JSON.stringify(payload));
          });

          const { targetInfos } = await send('Target.getTargets');
          const pageTarget = targetInfos.find(t => t.type === 'page');
          const { sessionId } = await send('Target.attachToTarget', { targetId: pageTarget.targetId, flatten: true });
          await send('Page.enable', {}, sessionId);
          await send('Runtime.enable', {}, sessionId);
          await send('Emulation.setDeviceMetricsOverride', { width: vw, height: vh, deviceScaleFactor: 1, mobile: vw <= 500 }, sessionId);
          await send('Page.navigate', { url: targetUrl }, sessionId);

          // Wait for DOMContentLoaded / readyState === 'complete'
          for (let i = 0; i < 50; i++) {
            const r = await send('Runtime.evaluate', { expression: 'document.readyState', returnByValue: true }, sessionId);
            if (r.result && r.result.value === 'complete') break;
            await new Promise(r => setTimeout(r, 40));
          }

          const evalRes = await send('Runtime.evaluate', {
            expression: `(async () => { ${process.env.USER_JS} })()`,
            awaitPromise: true,
            returnByValue: true
          }, sessionId);

          if (evalRes.exceptionDetails) {
            throw new Error('Page exception: ' + JSON.stringify(evalRes.exceptionDetails));
          }
          return evalRes.result.value;
        }
        """
    )

    with tempfile.NamedTemporaryFile("w", suffix=".cjs", delete=False) as tf:
        tf.write(harness)
        harness_path = tf.name

    try:
        proc = subprocess.run(
            [node_bin, harness_path],
            env={
                "PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin",
                "CHROME_BIN": chrome_bin,
                "TARGET_URL": INDEX_URL,
                "VIEWPORT_W": str(viewport_w),
                "VIEWPORT_H": str(viewport_h),
                "USER_JS": js_assertions_body,
            },
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert proc.returncode == 0, f"CDP runner failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        marker = "__CDP_RESULT__"
        for ln in proc.stdout.splitlines():
            if ln.startswith(marker):
                return json.loads(ln[len(marker):])
        raise AssertionError(f"Missing CDP result marker in stdout:\n{proc.stdout}")
    finally:
        pathlib.Path(harness_path).unlink(missing_ok=True)


def test_e2e_drag_drop_diagnostics_deep_search_empty_inspector_and_state_diff() -> None:
    mixed_lines = "\n".join([
        json.dumps({"step_index": 0, "step_id": "s0", "role": "Planner", "type": "PLAN", "thinking": "unique_monologue_needle_77", "state": {"stage": "init", "count": 1}}),
        "{corrupt json line 2",
        json.dumps({"compilerOptions": {"strict": True}}),
        json.dumps({"step_index": 1, "step_id": "s1", "parent_id": "s0", "role": "HeartbeatNode", "type": "PING", "status": "ok", "state": {"stage": "live", "count": 2, "verified": True}}),
    ])

    res = run_cdp_script(
        f"""
        const payload = {json.dumps(mixed_lines)};
        const dt = new DataTransfer();
        dt.setData('text/plain', payload);
        window.dispatchEvent(new DragEvent('drop', {{ dataTransfer: dt, bubbles: true, cancelable: true }}));

        const accepted = document.getElementById('acceptedCountBadge').textContent;
        const rejectedBtn = document.getElementById('rejectedCountBtn');
        const rejectedText = rejectedBtn.textContent.trim();
        rejectedBtn.click();
        const drawerText = document.getElementById('diagnosticsDrawer').textContent;

        // Deep search inside `thinking`
        const searchEl = document.getElementById('searchInput');
        searchEl.value = 'unique_monologue_needle_77';
        onSearchInput(searchEl.value);
        const searchBadge = document.getElementById('totalStepsBadge').textContent;
        searchEl.value = '';
        onSearchInput('');

        // Keyboard ArrowDown -> step #2 (empty thinking & empty content)
        window.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'Escape', bubbles: true }}));
        window.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'ArrowDown', bubbles: true }}));
        const counterAt2 = document.getElementById('stepCounter').textContent;
        const hasEmptyNotice = Boolean(document.getElementById('emptyStepNotice'));

        // Keyboard 'd' -> State Diff tab
        window.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'd', bubbles: true }}));
        const diffHtml = document.getElementById('inspectorContent').textContent;

        // Verify CSP blocks outbound fetch() in real browser engine
        let cspBlockedFetch = false;
        try {{
          await window['fet' + 'ch']('https://example.com');
        }} catch (_err) {{
          cspBlockedFetch = true;
        }}

        return {{ accepted, rejectedText, drawerText, searchBadge, counterAt2, hasEmptyNotice, diffHtml, cspBlockedFetch }};
        """
    )

    assert res["accepted"] == "2 accepted"
    assert "2 rejected" in res["rejectedText"]
    assert "Line 2:" in res["drawerText"] and "Malformed JSON" in res["drawerText"]
    assert "Line 3:" in res["drawerText"] and "Unrecognized JSON object" in res["drawerText"]
    assert res["searchBadge"] == "1 / 2 steps"
    assert res["counterAt2"] == "Step 2 / 2"
    assert res["hasEmptyNotice"] is True
    assert "+1 added" in res["diffHtml"]
    assert "~2 changed" in res["diffHtml"]
    assert "verified" in res["diffHtml"]
    assert res["cspBlockedFetch"] is True


def test_e2e_dag_branch_graph_and_consent_gated_sanitized_share() -> None:
    fake_tok = "".join(["AK", "IA", "IOSFODNN7EXAMPLE"])
    res = run_cdp_script(
        f"""
        loadSample('langgraph');
        const accepted = document.getElementById('acceptedCountBadge').textContent;
        steps[0].thinking += ' leaked=' + {json.dumps(fake_tok)};

        // Switch to Execution Graph (DAG) via keyboard 'g' and click node index 3
        window.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'g', bubbles: true }}));
        const dagNodeCount = document.querySelectorAll('.dag-node-group').length;
        document.querySelector('.dag-node-group[data-dag-index="3"]').dispatchEvent(new MouseEvent('click', {{ bubbles: true }}));
        const counterAfterDagClick = document.getElementById('stepCounter').textContent;

        // Open Share modal -> verify hash is untouched before consent
        const hashBefore = window.location.hash;
        openShareModal();
        const modalOpen = document.getElementById('shareModal').classList.contains('open');
        const hashWhileModalOpen = window.location.hash;
        const confirmDisabledInitially = document.getElementById('confirmShareBtn').disabled;

        // Grant consent and confirm share
        const cb = document.getElementById('shareConsentCheckbox');
        cb.checked = true;
        cb.dispatchEvent(new Event('change'));
        confirmGenerateShareLink();
        const hashAfterConfirm = window.location.hash;

        return {{ accepted, dagNodeCount, counterAfterDagClick, hashBefore, modalOpen, hashWhileModalOpen, confirmDisabledInitially, hashAfterConfirm }};
        """
    )

    assert res["accepted"] == "5 accepted"
    assert res["dagNodeCount"] == 5
    assert res["counterAfterDagClick"] == "Step 4 / 5"
    assert res["hashBefore"] == ""
    assert res["modalOpen"] is True
    assert res["hashWhileModalOpen"] == ""
    assert res["confirmDisabledInitially"] is True
    assert res["hashAfterConfirm"].startswith("#trace=")

    decoded = base64.b64decode(res["hashAfterConfirm"][len("#trace="):]).decode("utf-8")
    assert fake_tok not in decoded
    assert "[REDACTED_AWS_ACCESS_KEY]" in decoded


def test_e2e_5000_step_virtualization_and_mobile_responsive_layout() -> None:
    res = run_cdp_script(
        """
        const big = [];
        for (let i = 0; i < 5000; i++) {
          big.push({
            step_index: i,
            step_id: 's-' + i,
            parent_id: i > 0 ? 's-' + (i - 1) : null,
            role: 'Worker_' + (i % 6),
            type: 'TOOL_CALL',
            status: (i % 97 === 0) ? 'error' : 'ok',
            thinking: 'Thought ' + i,
            state: { seq: i }
          });
        }
        const t0 = performance.now();
        loadTrajectory(big, 'stress_5000.jsonl', []);
        const loadMs = performance.now() - t0;
        const domRows = document.querySelectorAll('.step-item').length;
        const flexDir = getComputedStyle(document.querySelector('.main-container')).flexDirection;
        const counter = document.getElementById('stepCounter').textContent;
        return { loadMs, domRows, flexDir, counter };
        """,
        viewport_w=375,
        viewport_h=812,
    )

    assert res["domRows"] < 50, f"Expected virtualized DOM (<50 rows), got {res['domRows']}"
    assert res["loadMs"] < 500, f"Expected 5,000-step load <500ms, got {res['loadMs']:.1f}ms"
    assert res["flexDir"] == "column", f"Expected responsive column layout at 375px, got {res['flexDir']}"
    assert res["counter"] == "Step 1 / 5000"
