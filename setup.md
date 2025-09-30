# Setup Guide

This repository contains two parts:
- MCP Server (Kali-based) that exposes penetration testing tools via the Model Context Protocol (MCP).
- Optional Orchestrator (Cloudflare Worker) that accepts API jobs and forwards them to a container runtime.

Important: Educational and authorized use only. Only test systems you own or have explicit permission to assess.

## Prerequisites

- Docker Desktop (macOS/Windows/Linux)
- Python 3.9+ (optional, for local non-Docker runs)
- macOS Intel users: this repo includes setup scripts to install Docker (with or without Homebrew).
- Optional Cloudflare Orchestrator: Node 20+, Wrangler CLI, a Cloudflare account.

## Option A: Run the MCP Server in Docker

1) Build the image

```bash
docker build -t ikaliMCP-mcp-server .
```

2) Run a tool availability self-check

```bash
docker run --rm ikaliMCP-mcp-server python3 /app/self_check.py
```

You should see a summary of OK/Warnings/Missing. Warnings for some `-h`/`--version` exit codes can be benign. Missing indicates a package issue.

3) Use the server with an MCP client

- The image runs the server over `stdio`. Most MCP-enabled clients (e.g., IDEs/assistants with MCP support or Docker MCP integrations) will spawn the container and connect via stdio.
- If your client supports “Docker MCP servers”, point it at the image `ikaliMCP-mcp-server` and follow your client’s instructions to add it.

4) Local manual test (without Docker)

```bash
python3 ikaliMCP_server.py
```

List tools via JSON-RPC over stdio:

```bash
echo '{"jsonrpc":"2.0","method":"tools/list","id":1}' | python3 ikaliMCP_server.py
```

Call a tool (example: Nmap SYN scan):

```bash
echo '{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": { "name": "nmap_scan", "arguments": { "target": "192.168.1.1", "scan_type": "-sS", "ports": "1-1000" } },
  "id": 2
}' | python3 ikaliMCP_server.py
```

Other examples:
- `dirb_directory_scan` with `url` and optional `wordlist`
- `searchsploit_exploits` with `search_term` and `exact`
- Dynamic tools like `whatweb`, `ffuf`, `enum4linux`, `dnsrecon` are available by name.

## macOS Intel Quick Setup

If you’re on macOS Intel and want a one-liner to install Docker and run the self-check:

- With Homebrew:

```bash
bash scripts/setup_mac_intel.sh
```

- Without Homebrew (direct Docker download):

```bash
bash scripts/setup_mac_intel_no_brew.sh
```

If you do not have the repo locally, set `REPO_URL` to your clone URL and pipe the script from your repo hosting (replace the example with your URL):

```bash
REPO_URL="git@github.com:your-org/ikaliMCP.git" bash -c "curl -fsSL https://raw.githubusercontent.com/your-org/ikaliMCP/main/scripts/setup_mac_intel_no_brew.sh | bash"
```

## Option B: Cloudflare Orchestrator (Optional)

The Worker (`worker.ts`) provides a simple API that enqueues jobs and records results in D1. It expects an external container API at `CONTAINER_BASE_URL` exposing a `/run` endpoint capable of executing the requested job. This lets you decouple job intake from execution.

Prerequisites
- Node 20+ and npm
- Wrangler CLI v4.35+ (`npm i -g wrangler`), `wrangler login`
- A container runner reachable at `CONTAINER_BASE_URL` that accepts POST `/run` with JSON input and returns JSON.

Cloudflare Resources
- D1 database: `ikali_db`
- Durable Object: `TASKS` (auto-created on deploy)
- Queue: `mcp-runs`
- Vars/Secrets: `CONTAINER_BASE_URL`, `API_KEY`

Container API (in this image)

Run the included HTTP `/run` API in the MCP server container and expose it locally:

```bash
docker run --rm -p 8788:8080 ikaliMCP-mcp-server python3 /app/container_api.py --host 0.0.0.0 --port 8080
```

Then set `CONTAINER_BASE_URL` to `http://127.0.0.1:8788` (or your public URL if using a tunnel).

Discover tools and usage

- List tools with descriptions and usage examples:

```bash
curl http://127.0.0.1:8788/tools | jq
```

- Get a static JSON snapshot (built into the image):

```bash
curl http://127.0.0.1:8788/tools.json | jq
```

If you update the registry or manual tools and rebuild, the static file will be regenerated during `docker build`.

- Example: call an allowed tool

```bash
curl -X POST http://127.0.0.1:8788/run \
  -H "content-type: application/json" \
  -d '{"tool":"nmap_scan","args":{"target":"scanme.nmap.org","scan_type":"-sS","ports":"1-1000"}}'
```

Setup Commands
- D1
  - `npx wrangler d1 create ikali_db`
  - Update `wrangler.jsonc` `database_id`
  - `npx wrangler d1 migrations apply ikali_db`
- Queue
  - `npx wrangler queues create mcp-runs`
  - Ensure the name matches `wrangler.jsonc`
- Vars/Secrets
  - `npx wrangler secret put API_KEY`
  - Set `CONTAINER_BASE_URL` in `wrangler.jsonc` `vars` or: `npx wrangler secret put CONTAINER_BASE_URL`

Develop/Deploy
- Dev: `npx wrangler dev`
- Health: `curl http://127.0.0.1:8787/api/health`
- Deploy: `npx wrangler deploy`

API Usage
1) Enqueue a task (requires bearer `API_KEY` or `X-Api-Key`):

```bash
curl -X POST http://127.0.0.1:8787/api/tasks \
  -H "content-type: application/json" \
  -H "authorization: Bearer $API_KEY" \
  -d '{"tool":"nmap_scan","args":{"target":"192.168.1.1","scan_type":"-sS"}}'
```

Returns `{ "id": "...", "status": "queued" }`.

2) Poll task status:

```bash
curl http://127.0.0.1:8787/api/tasks/<id>
```

Notes
- The Worker posts your payload to `CONTAINER_BASE_URL + /run`. Implement `/run` on your container runner to execute the request and return JSON. For example, it could accept `{ tool, args }` and internally invoke the MCP server or the specific binary, returning the results.
- Results are written to Durable Object and D1.
 - Only whitelisted tools are accepted by `/run`. If you pass a non-allowed tool name, the API returns `tool_not_allowed` with the list of allowed names.

## Troubleshooting

- Self-check shows Missing tools
  - Rebuild the image; ensure network connectivity on the build host; retry `docker run --rm ikaliMCP-mcp-server python3 /app/self_check.py`.
- MCP client cannot connect
  - Make sure your client supports MCP over stdio and is configured to spawn this image or the `ikaliMCP_server.py` process.
- Orchestrator errors
  - Verify `wrangler.jsonc` `database_id` is set, `API_KEY` configured, queue exists, and `CONTAINER_BASE_URL` is reachable.

## Safety & Legal

- Authorized educational use only. You are responsible for compliance with laws and policies.
- Inputs are sanitized in the server to reduce risk of command injection; see code for transparency.
