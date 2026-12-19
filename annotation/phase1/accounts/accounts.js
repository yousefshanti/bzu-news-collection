// Accounts for the expert page (bzu-label) and the dashboard (bzu-phase1): email + password or Google.
// The two Vercel sites forward login requests here (api/_accounts.js there), so cookies stay on each site's own address.
import { AsyncLocalStorage } from 'node:async_hooks';
import { timingSafeEqual } from 'node:crypto';
import { betterAuth } from 'better-auth';
import { getMigrations } from 'better-auth/db/migration';

// expert: expert page (every new account). admin: expert page + admin page. blocked: nothing.
export const ROLES = ['expert', 'admin', 'blocked'];

// sites: allowed hosts, the expert page host first. Returns {handler(request), setRole}.
export async function createAccounts({ db, secret, key, sites, protocol = 'https', google = null }) {
  const reset = new AsyncLocalStorage();
  const options = {
    database: db,
    secret,
    baseURL: { allowedHosts: sites, protocol, fallback: `${protocol}://${sites[0]}` },
    emailAndPassword: {
      enabled: true,
      revokeSessionsOnPasswordReset: true,
      resetPasswordTokenExpiresIn: 24 * 3600, // an admin passes the link on by hand
      sendResetPassword: async ({ token }) => { const r = reset.getStore(); if (r) r.token = token; },
    },
    // no email is ever sent, so nobody can ask for a reset themselves: an admin makes the link
    disabledPaths: ['/request-password-reset'],
    ...(google && { socialProviders: { google } }),
    // emails of password accounts are not verified: never join one to a Google account by itself
    account: { accountLinking: { disableImplicitLinking: true } },
    user: { additionalFields: { role: { type: 'string', required: false, defaultValue: 'expert', input: false } } },
    rateLimit: { enabled: true, customRules: { '/get-session': false } },
    advanced: { ipAddress: { ipAddressHeaders: ['x-client-ip'] } },
    telemetry: { enabled: false },
  };
  await (await getMigrations(options)).runMigrations();
  const auth = betterAuth(options);

  const json = (body, status = 200) => Response.json(body, { status, headers: { 'cache-control': 'no-store' } });
  const known = v => { const a = Buffer.from(v ?? ''), b = Buffer.from(key); return a.length === b.length && timingSafeEqual(a, b); };

  async function admin(request, path) {
    const me = (await auth.api.getSession({ headers: request.headers }))?.user;
    if (!me) return json({ error: 'sign in' }, 401);
    if (me.role !== 'admin') return json({ error: 'admins only' }, 403);
    if (request.method === 'GET' && path === '/api/accounts/users')
      return json(db.prepare(`select u.id, u.name, u.email, u.role, u.createdAt,
        (select group_concat(a.providerId) from account a where a.userId = u.id) as methods from user u order by u.createdAt desc`).all());
    if (request.method !== 'POST') return json({ error: 'not found' }, 404);
    if (request.headers.get('origin') !== new URL(request.url).origin) return json({ error: 'bad origin' }, 403);
    const b = await request.json().catch(() => null);
    const user = typeof b?.id === 'string' && db.prepare('select id, email from user where id = ?').get(b.id);
    if (!user) return json({ error: 'unknown user' }, 400);
    if (path === '/api/accounts/role') {
      if (!ROLES.includes(b.role)) return json({ error: 'bad role' }, 400);
      if (user.id === me.id) return json({ error: 'you cannot change your own role' }, 400); // keeps at least one admin
      db.prepare('update user set role = ? where id = ?').run(b.role, user.id);
      return json({ ok: true });
    }
    if (path === '/api/accounts/reset-link') {
      const r = {};
      await reset.run(r, () => auth.api.requestPasswordReset({ body: { email: user.email }, headers: request.headers }));
      if (!r.token) throw new Error('no reset token');
      return json({ url: `${protocol}://${sites[0]}/expert.html?reset=${encodeURIComponent(r.token)}` });
    }
    return json({ error: 'not found' }, 404);
  }

  return {
    async handler(request) {
      // the service has a public address, so only our two sites (which hold the key) get an answer
      if (!known(request.headers.get('x-accounts-key'))) return json({ error: 'forbidden' }, 403);
      const { pathname, host } = new URL(request.url);
      if (!sites.includes(host)) return json({ error: 'unknown site' }, 403);
      if (pathname === '/api/accounts/config') return json({ google: !!google });
      if (pathname.startsWith('/api/accounts/')) return admin(request, pathname);
      return auth.handler(request);
    },
    // returns false when nobody has that email
    setRole: (email, role) => db.prepare('update user set role = ? where email = ?').run(role, email.toLowerCase()).changes > 0,
  };
}
