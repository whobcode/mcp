# Conversion Notes: ikaliMCP → Cloudflare Orchestrator

Summary
- Added a Cloudflare Worker orchestrator (`worker.ts`) that queues MCP runs, forwards execution to your containerized service, and tracks task status via Durable Objects.

What’s included
- `wrangler.jsonc`:
  - Durable Object binding `TASKS` (class `TasksDO`)
  - Queue producer/consumer `MCP_RUNS` (queue name `mcp-runs`)
  - `CONTAINER_BASE_URL` for your container’s public endpoint (Tunnel or Zero Trust recommended)
- `worker.ts` (Hono):
  - `POST /api/tasks` → enqueue run, persist status as `queued`
  - `GET /api/tasks/:id` → query task status/result
  - Queue consumer → POST payload to `${CONTAINER_BASE_URL}/run`, update status to `completed|failed`

Recommended deployment pattern
- Keep Python MCP in a container (local or cloud) behind Cloudflare Tunnel or an authenticated endpoint.
- Use the Worker for:
  - Public API surface (auth, quotas, audit)
  - Queuing of long‑running invocations
  - Persisting task status

Next steps
- Add authentication (JWT or CF Access) on Worker routes.
- Add D1 for persistent task history; R2 for large artifacts.
- Optionally add WebSockets (Realtime API) for live logs/streaming.
