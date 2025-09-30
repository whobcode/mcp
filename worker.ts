import { Hono } from 'hono';

type Env = {
  CONTAINER_BASE_URL: string;
  TASKS: DurableObjectNamespace;
  MCP_RUNS: Queue<unknown>;
  DB: D1Database;
  API_KEY?: string;
};

export class TasksDO {
  state: DurableObjectState;
  constructor(state: DurableObjectState) {
    this.state = state;
  }
  async fetch(req: Request): Promise<Response> {
    const url = new URL(req.url);
    const body = await req.json().catch(() => ({}));
    if (url.pathname === '/init' || url.pathname === '/update') {
      if (!body.id) return new Response('id required', { status: 400 });
      await this.state.storage.put(body.id, body, { expirationTtl: 86400 });
      return new Response(null, { status: 204 });
    }
    if (url.pathname.startsWith('/get/')) {
      const id = url.pathname.split('/').pop()!;
      const data = await this.state.storage.get(id);
      return new Response(JSON.stringify(data || {}), { headers: { 'content-type': 'application/json' } });
    }
    return new Response('Not Found', { status: 404 });
  }
}

const app = new Hono<{ Bindings: Env }>();

// Auth middleware (bearer token or X-Api-Key)
app.use('/api/*', async (c, next) => {
  if (c.req.path === '/api/health') return next();
  const auth = c.req.header('authorization') || '';
  const apiKey = c.req.header('x-api-key') || '';
  const token = auth.startsWith('Bearer ') ? auth.slice(7) : '';
  const expected = c.env.API_KEY || '';
  if (expected && (token === expected || apiKey === expected)) return next();
  return c.json({ error: 'unauthorized' }, 401);
});

app.get('/api/health', (c) => c.json({ ok: true }));

app.post('/api/tasks', async (c) => {
  const body = await c.req.json<any>().catch(() => ({}));
  const id = crypto.randomUUID();
  const doId = c.env.TASKS.idFromName(id);
  const stub = c.env.TASKS.get(doId);
  await stub.fetch('https://do/init', { method: 'POST', body: JSON.stringify({ id, status: 'queued', input: body }) });
  await c.env.MCP_RUNS.send({ id, body });
  try {
    await c.env.DB.prepare(
      'INSERT INTO tasks (id, status, input_json, created_at, updated_at) VALUES (?, ?, ?, datetime("now"), datetime("now"))'
    ).bind(id, 'queued', JSON.stringify(body)).run();
  } catch {}
  return c.json({ id, status: 'queued' }, 202);
});

app.get('/api/tasks/:id', async (c) => {
  const id = c.req.param('id');
  const stub = c.env.TASKS.get(c.env.TASKS.idFromName(id));
  const res = await stub.fetch('https://do/get/' + id);
  const data = await res.json();
  return c.json(data);
});

export default {
  fetch: app.fetch,
  async queue(batch: MessageBatch<unknown>, env: Env, _ctx: ExecutionContext) {
    for (const msg of batch.messages) {
      const { id, body } = msg.body as any;
      const url = new URL('/run', env.CONTAINER_BASE_URL);
      const res = await fetch(url.toString(), { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
      const payload = res.ok ? await res.json().catch(() => ({})) : { error: 'container_error', status: res.status };
      const stub = env.TASKS.get(env.TASKS.idFromName(id));
      await stub.fetch('https://do/update', { method: 'POST', body: JSON.stringify({ id, status: res.ok ? 'completed' : 'failed', result: payload }) });
      try {
        await env.DB.prepare(
          'UPDATE tasks SET status = ?, result_json = ?, updated_at = datetime("now") WHERE id = ?'
        ).bind(res.ok ? 'completed' : 'failed', JSON.stringify(payload), id).run();
      } catch {}
    }
  }
};
