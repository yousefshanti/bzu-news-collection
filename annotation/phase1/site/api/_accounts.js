// Talks to the accounts service (annotation/phase1/accounts). Same file in public_label/api and site/api; a test keeps them equal.
// Env: ACCOUNTS_URL (its public address) and ACCOUNTS_KEY (shared key).
export async function call(request, path, { method = request.method, body } = {}) {
  const h = request.headers;
  const headers = { 'x-accounts-key': process.env.ACCOUNTS_KEY, 'x-site-host': h.get('x-forwarded-host') ?? h.get('host'),
    'x-client-ip': h.get('x-real-ip') ?? h.get('x-forwarded-for')?.split(',')[0] ?? '' };
  for (const k of ['cookie', 'origin', 'content-type', 'user-agent']) if (h.get(k)) headers[k] = h.get(k);
  try {
    const r = await fetch(process.env.ACCOUNTS_URL + path, { method, headers, body, redirect: 'manual', signal: AbortSignal.timeout(10000) });
    const out = new Headers({ 'cache-control': 'no-store' });
    for (const k of ['content-type', 'location', 'retry-after']) if (r.headers.get(k)) out.set(k, r.headers.get(k));
    for (const c of r.headers.getSetCookie()) out.append('set-cookie', c);
    return new Response(await r.arrayBuffer(), { status: r.status, headers: out });
  } catch (e) {
    console.error('accounts service:', e.cause?.code ?? e.name);
    return Response.json({ error: 'accounts service unreachable' }, { status: 503 });
  }
}

// {user} when signed in with one of the roles, otherwise {refuse: Response}
export async function need(request, roles) {
  const r = await call(request, '/api/auth/get-session', { method: 'GET' });
  if (!r.ok) return { refuse: Response.json({ error: 'accounts service unreachable' }, { status: 503 }) };
  const user = (await r.json())?.user;
  if (!user) return { refuse: Response.json({ error: 'sign in' }, { status: 401 }) };
  if (!roles.includes(user.role)) return { refuse: Response.json({ error: 'not approved' }, { status: 403 }) };
  return { user };
}
