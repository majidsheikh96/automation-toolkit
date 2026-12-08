#!/usr/bin/env python3
"""Fazita Streamable HTTP MCP Client (https://fazita.com/api/mcp).
Reads FAZITA_API_KEY from environment. Supports Omni Flash 1.2 video clips and Shorts.

Usage:
  ~/.venvs/video-pipeline/bin/python pipeline/fazita_client.py tools
  ~/.venvs/video-pipeline/bin/python pipeline/fazita_client.py call list_models '{}'
  ~/.venvs/video-pipeline/bin/python pipeline/fazita_client.py call get_usage '{}'
  ~/.venvs/video-pipeline/bin/python pipeline/fazita_client.py call create_take '{"model":"...","prompt":"..."}'
  ~/.venvs/video-pipeline/bin/python pipeline/fazita_client.py call get_takes '{"ids":["..."]}'
  ~/.venvs/video-pipeline/bin/python pipeline/fazita_client.py download <URL> <OUT_FILE>
"""
import argparse, json, os, sys
import requests

MCP_URL = "https://fazita.com/api/mcp"


class FazitaMCP:
    def __init__(self):
        key = os.environ.get("FAZITA_API_KEY", "").strip()
        if not key:
            sys.exit("ERROR: FAZITA_API_KEY is not set.")
        self.session = requests.Session()
        self.headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        self.session_id = None
        self._id = 0

    def _rpc(self, method, params=None, notify=False):
        h = dict(self.headers)
        if self.session_id:
            h["Mcp-Session-Id"] = self.session_id
        body = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body["params"] = params
        if not notify:
            self._id += 1
            body["id"] = self._id
        r = self.session.post(MCP_URL, headers=h, json=body, timeout=120)
        r.raise_for_status()
        sid = r.headers.get("Mcp-Session-Id") or r.headers.get("mcp-session-id")
        if sid:
            self.session_id = sid
        if notify or not r.text.strip():
            return None
        ct = r.headers.get("Content-Type", "")
        if "text/event-stream" in ct:
            last_data = None
            for line in r.text.splitlines():
                if line.startswith("data:"):
                    payload = line[5:].strip()
                    if payload:
                        last_data = json.loads(payload)
            return last_data
        return r.json()

    def init(self):
        self._rpc("initialize", {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "automation-toolkit-cli", "version": "1.0.0"},
        })
        self._rpc("notifications/initialized", notify=True)

    def list_tools(self):
        self.init()
        return self._rpc("tools/list", {})

    def call_tool(self, name, arguments):
        self.init()
        return self._rpc("tools/call", {"name": name, "arguments": arguments})


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("tools")

    p_c = sub.add_parser("call")
    p_c.add_argument("tool_name")
    p_c.add_argument("json_args", nargs="?", default="{}")

    p_d = sub.add_parser("download")
    p_d.add_argument("url")
    p_d.add_argument("out")

    args = ap.parse_args()
    if args.cmd == "download":
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with requests.get(args.url, stream=True, timeout=180) as r:
            r.raise_for_status()
            with open(args.out, "wb") as f:
                for chunk in r.iter_content(65536):
                    if chunk:
                        f.write(chunk)
        print(json.dumps({"downloaded": args.out, "bytes": os.path.getsize(args.out)}))
        return

    client = FazitaMCP()
    if args.cmd == "tools":
        res = client.list_tools()
    else:
        res = client.call_tool(args.tool_name, json.loads(args.json_args))
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
