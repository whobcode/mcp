#!/usr/bin/env python3
import argparse
import json
import logging
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse
import asyncio

# Reuse command execution and registry from the MCP server
import ikaliMCP_server as server

logger = logging.getLogger("container-api")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)

MANUAL_TOOL_NAMES = {
    "hydra_bruteforce",
    "nmap_scan",
    "sqlmap_injection",
    "nikto_webscan",
    "wpscan_wordpress",
    "dirb_directory_scan",
    "searchsploit_exploits",
    "gobuster_directory_scan",
    "john_password_crack",
    "hashcat_gpu_crack",
}

ALLOWED_TOOLS = frozenset(set(MANUAL_TOOL_NAMES) | set(server.TOOL_REGISTRY.keys()))

def _manual_tool_docs():
    docs = {}
    # Build examples for manual tools
    examples = {
        "hydra_bruteforce": {
            "request": {"tool": "hydra_bruteforce", "args": {"target": "192.168.1.100", "service": "ssh", "username": "root", "password_list": "/usr/share/wordlists/rockyou.txt", "threads": "6"}},
        },
        "nmap_scan": {
            "request": {"tool": "nmap_scan", "args": {"target": "scanme.nmap.org", "scan_type": "-sS", "ports": "1-1000"}},
        },
        "sqlmap_injection": {
            "request": {"tool": "sqlmap_injection", "args": {"url": "http://example.com/page.php?id=1", "technique": "BEUSTQ"}},
        },
        "nikto_webscan": {
            "request": {"tool": "nikto_webscan", "args": {"target": "http://example.com", "port": "80", "ssl": "false"}},
        },
        "wpscan_wordpress": {
            "request": {"tool": "wpscan_wordpress", "args": {"url": "http://blog.example.com", "enumerate": "vp"}},
        },
        "dirb_directory_scan": {
            "request": {"tool": "dirb_directory_scan", "args": {"url": "http://example.com", "wordlist": "/usr/share/dirb/wordlists/common.txt"}},
        },
        "searchsploit_exploits": {
            "request": {"tool": "searchsploit_exploits", "args": {"search_term": "apache 2.4.41", "exact": "false"}},
        },
        "gobuster_directory_scan": {
            "request": {"tool": "gobuster_directory_scan", "args": {"url": "http://example.com", "wordlist": "/usr/share/wordlists/dirb/common.txt", "threads": "10"}},
        },
        "john_password_crack": {
            "request": {"tool": "john_password_crack", "args": {"hash_file": "/data/hashes.txt", "wordlist": "/usr/share/wordlists/rockyou.txt"}},
        },
        "hashcat_gpu_crack": {
            "request": {"tool": "hashcat_gpu_crack", "args": {"hash_file": "/data/hashes.txt", "attack_mode": "0", "hash_type": "0", "wordlist": "/usr/share/wordlists/rockyou.txt"}},
        },
    }
    # Pull descriptions from function docstrings
    manual_map = {
        "hydra_bruteforce": server.hydra_bruteforce,
        "nmap_scan": server.nmap_scan,
        "sqlmap_injection": server.sqlmap_injection,
        "nikto_webscan": server.nikto_webscan,
        "wpscan_wordpress": server.wpscan_wordpress,
        "dirb_directory_scan": server.dirb_directory_scan,
        "searchsploit_exploits": server.searchsploit_exploits,
        "gobuster_directory_scan": server.gobuster_directory_scan,
        "john_password_crack": server.john_password_crack,
        "hashcat_gpu_crack": server.hashcat_gpu_crack,
    }
    for name, func in manual_map.items():
        docs[name] = {
            "type": "manual",
            "description": (func.__doc__ or "").strip(),
            "usage": examples.get(name, {}),
        }
    return docs

def _dynamic_tool_docs():
    docs = {}
    for name, info in server.TOOL_REGISTRY.items():
        docs[name] = {
            "type": "dynamic",
            "description": info.get("description", ""),
            "common_params": info.get("common_params", []),
            "usage": {
                "request": {
                    "tool": name,
                    "args": {
                        "target": "<target-or-url>",
                        "options": "<optional flags string>",
                        "timeout_seconds": "60"
                    }
                }
            }
        }
    return docs

def build_tools_catalog():
    manual = _manual_tool_docs()
    dynamic = _dynamic_tool_docs()
    catalog = {**manual, **dynamic}
    return {
        "count": len(catalog),
        "tools": [
            {"name": name, **catalog[name]} for name in sorted(catalog.keys())
        ]
    }


def _json_response(handler: BaseHTTPRequestHandler, status: int, payload: dict):
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


async def _call_manual_tool(name: str, args: dict) -> str:
    # Map tool name to async function
    manual_map = {
        "hydra_bruteforce": server.hydra_bruteforce,
        "nmap_scan": server.nmap_scan,
        "sqlmap_injection": server.sqlmap_injection,
        "nikto_webscan": server.nikto_webscan,
        "wpscan_wordpress": server.wpscan_wordpress,
        "dirb_directory_scan": server.dirb_directory_scan,
        "searchsploit_exploits": server.searchsploit_exploits,
        "gobuster_directory_scan": server.gobuster_directory_scan,
        "john_password_crack": server.john_password_crack,
        "hashcat_gpu_crack": server.hashcat_gpu_crack,
    }
    func = manual_map.get(name)
    if not func:
        raise KeyError(f"Unknown manual tool: {name}")
    return await func(**(args or {}))


def _call_dynamic_tool(name: str, args: dict) -> str:
    # Build command per TOOL_REGISTRY semantics
    info = server.TOOL_REGISTRY.get(name)
    if not info:
        raise KeyError(f"Unknown tool: {name}")
    target = server.sanitize_input(str(args.get("target", ""))) if args else ""
    options = server.sanitize_input(str(args.get("options", ""))) if args else ""
    timeout_val = int(server.sanitize_input(str(args.get("timeout_seconds", "60"))) or "60")

    command = list(info["base_command"])  # type: ignore[index]
    if options:
        command.extend(options.split())
    if target:
        command.append(target)
    return server.execute_command(command, timeout=timeout_val)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        path = urlparse(self.path).path
        if path == "/health":
            return _json_response(self, 200, {"ok": True})
        if path == "/tools":
            return _json_response(self, 200, build_tools_catalog())
        if path == "/tools.json":
            # Serve pre-generated static catalog if present
            try:
                with open("/app/tools_catalog.json", "rb") as f:
                    data = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except FileNotFoundError:
                return _json_response(self, 404, {"error": "catalog_not_found"})
            return
        return _json_response(self, 404, {"error": "not_found"})

    def do_POST(self):  # noqa: N802
        path = urlparse(self.path).path
        if path != "/run":
            return _json_response(self, 404, {"error": "not_found"})
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except json.JSONDecodeError:
            return _json_response(self, 400, {"error": "invalid_json"})

        tool = (payload.get("tool") or payload.get("name") or "").strip()
        args = payload.get("args") or payload.get("arguments") or {}
        if not tool:
            return _json_response(self, 400, {"error": "tool_required"})

        # Whitelist validation
        if tool not in ALLOWED_TOOLS:
            return _json_response(self, 400, {
                "ok": False,
                "error": f"tool_not_allowed: {tool}",
                "allowed": sorted(ALLOWED_TOOLS),
            })

        logger.info(f"/run request: tool={tool} args_keys={list(args.keys()) if isinstance(args, dict) else type(args)}")
        try:
            if tool in MANUAL_TOOL_NAMES:
                result = asyncio.run(_call_manual_tool(tool, args))
            else:
                result = _call_dynamic_tool(tool, args)
            return _json_response(self, 200, {"ok": True, "result": result})
        except KeyError as ke:
            return _json_response(self, 400, {"ok": False, "error": str(ke)})
        except Exception as e:
            logger.exception("/run handler error")
            return _json_response(self, 500, {"ok": False, "error": str(e)})


def main():
    parser = argparse.ArgumentParser(description="ikaliMCP Container /run API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    server_obj = HTTPServer((args.host, args.port), Handler)
    logger.info(f"Starting /run API on http://{args.host}:{args.port}")
    try:
        server_obj.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server_obj.server_close()


if __name__ == "__main__":
    main()
