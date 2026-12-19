// /api/auth/* and /api/accounts/* (see rewrites in vercel.json): forward to the accounts service.
import { call } from './_accounts.js';

async function forward(request) {
  const u = new URL(request.url), path = u.searchParams.get('path') ?? u.pathname;
  u.searchParams.delete('path');
  if (!/^\/api\/(auth|accounts)\/./.test(path)) return Response.json({ error: 'not found' }, { status: 404 });
  const body = request.method === 'POST' ? await request.text() : undefined;
  if (body?.length > 10000) return Response.json({ error: 'too large' }, { status: 413 });
  return call(request, path + u.search, { body });
}
export const GET = forward, POST = forward;
