#!/usr/bin/env python3
"""Ruft ein Tool des Maximo-MCP-Servers auf (URL und apikey aus .bob/mcp.json, nie ausgeben).
Aufruf: mcp-call.py <tool> '<json-args>' [--source-file NAME=PFAD]"""
import json, os, sys, urllib.request

root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
cfg = json.load(open(os.path.join(root, ".bob", "mcp.json")))["mcpServers"]["maximo"]
tool, args = sys.argv[1], json.loads(sys.argv[2])
for a in sys.argv[3:]:
    if a.startswith("--source-file"):
        pass
if "--source-file" in sys.argv:
    args["source"] = open(sys.argv[sys.argv.index("--source-file") + 1], encoding="utf-8").read()
body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": tool, "arguments": args}}).encode()
req = urllib.request.Request(cfg["url"], data=body, method="POST", headers={
    "content-type": "application/json", "accept": "application/json, text/event-stream", **cfg["headers"]})
raw = urllib.request.urlopen(req, timeout=120).read().decode()
res = json.loads([l[6:] for l in raw.splitlines() if l.startswith("data: ")][-1])["result"]
text = res["content"][0]["text"]
try:
    out = json.loads(text)
    if isinstance(out, dict):  # Quelltext/Backup nicht ausgeben
        for k in ("source", "backup", "oldsource", "newsource"):
            if k in out and isinstance(out[k], str) and len(out[k]) > 300:
                out[k] = "<%d Zeichen>" % len(out[k])
    print(json.dumps(out, indent=1, ensure_ascii=False)[:3000])
except ValueError:
    print(text[:3000])
sys.exit(1 if res.get("isError") else 0)
