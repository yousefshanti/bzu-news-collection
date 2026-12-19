import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { createAccounts } from './accounts.js';

const site = 'https://label.test', key = 'k'.repeat(32);
const A = await createAccounts({ db: new DatabaseSync(':memory:'), secret: 's'.repeat(40), key, sites: ['label.test', 'dash.test'],
  google: { clientId: 'cid', clientSecret: 'cs' } });

let ip = 0;
async function call(path, body, { cookie = '', base = site, headers = {} } = {}) {
  const r = await A.handler(new Request(base + path, { method: body ? 'POST' : 'GET', ...(body && { body: JSON.stringify(body) }),
    headers: { 'x-accounts-key': key, 'x-client-ip': `10.0.0.${++ip % 250}`, host: new URL(base).host, origin: base, 'content-type': 'application/json', cookie, ...headers } }));
  const text = await r.text();
  return { status: r.status, cookie: r.headers.getSetCookie().map(c => c.split(';')[0]).join('; '), raw: r.headers.getSetCookie(),
    body: text.startsWith('{') || text.startsWith('[') ? JSON.parse(text) : null };
}
const signUp = (name, extra = {}) => call('/api/auth/sign-up/email', { name, email: `${name}@x.test`, password: 'long password 1', ...extra });
const role = async cookie => (await call('/api/auth/get-session', null, { cookie })).body?.user.role;

const boss = await signUp('boss'), ann = await signUp('ann');
A.setRole('BOSS@x.test', 'admin');

test('only our sites, with the key, get an answer', async () => {
  assert.equal((await call('/api/accounts/config', null, { headers: { 'x-accounts-key': 'wrong' } })).status, 403);
  assert.equal((await call('/api/accounts/config', null, { base: 'https://evil.test' })).status, 403);
  assert.deepEqual((await call('/api/accounts/config')).body, { google: true });
});
test('a new account is an expert and cannot choose its own role', async () => {
  assert.equal(await role(ann.cookie), 'expert');
  const sly = await signUp('sly', { role: 'admin' });
  if (sly.status === 200) assert.equal(await role(sly.cookie), 'expert');
  await call('/api/auth/update-user', { role: 'admin' }, { cookie: ann.cookie });
  assert.equal(await role(ann.cookie), 'expert');
});
test('session cookies are HttpOnly, Secure and SameSite=Lax', () => {
  for (const want of [/HttpOnly/i, /Secure/i, /SameSite=Lax/i]) assert.match(boss.raw[0], want);
});
test('only an admin can list accounts and change roles', async () => {
  const users = (await call('/api/accounts/users', null, { cookie: boss.cookie })).body;
  const id = users.find(u => u.name === 'ann').id, me = users.find(u => u.name === 'boss').id;
  assert.equal(users.find(u => u.name === 'ann').methods, 'credential');
  assert.ok(!JSON.stringify(users).includes('password'));
  for (const [cookie, status] of [['', 401], [ann.cookie, 403]]) {
    assert.equal((await call('/api/accounts/users', null, { cookie })).status, status);
    assert.equal((await call('/api/accounts/role', { id, role: 'admin' }, { cookie })).status, status);
    assert.equal((await call('/api/accounts/reset-link', { id }, { cookie })).status, status);
  }
  assert.equal((await call('/api/accounts/role', { id, role: 'king' }, { cookie: boss.cookie })).status, 400);
  assert.equal((await call('/api/accounts/role', { id: me, role: 'expert' }, { cookie: boss.cookie })).status, 400);
  assert.equal((await call('/api/accounts/role', { id, role: 'expert' }, { cookie: boss.cookie, headers: { origin: 'https://evil.test' } })).status, 403);
  assert.equal((await call('/api/accounts/role', { id, role: 'blocked' }, { cookie: boss.cookie })).status, 200);
  assert.equal(await role(ann.cookie), 'blocked');
});
test('password reset: admin link only, works once, signs out old sessions', async () => {
  assert.equal((await call('/api/auth/request-password-reset', { email: 'ann@x.test' })).status, 404);
  const id = (await call('/api/accounts/users', null, { cookie: boss.cookie })).body.find(u => u.name === 'ann').id;
  const url = new URL((await call('/api/accounts/reset-link', { id }, { cookie: boss.cookie, base: 'https://dash.test' })).body.url);
  assert.equal(url.origin + url.pathname, site + '/expert.html');
  const body = { token: url.searchParams.get('reset'), newPassword: 'another password 2' };
  assert.equal((await call('/api/auth/reset-password', body)).status, 200);
  assert.notEqual((await call('/api/auth/reset-password', body)).status, 200);
  assert.equal(await role(ann.cookie), undefined);
  const signIn = password => call('/api/auth/sign-in/email', { email: 'ann@x.test', password });
  assert.equal((await signIn('long password 1')).status, 401);
  assert.equal((await signIn('another password 2')).status, 200);
});
test('Google sign-in returns to the site that asked', async () => {
  for (const base of [site, 'https://dash.test']) {
    const r = await call('/api/auth/sign-in/social', { provider: 'google', callbackURL: '/expert.html' }, { base });
    assert.equal(new URL(r.body.url).searchParams.get('redirect_uri'), `${base}/api/auth/callback/google`);
  }
});
test('password guessing is slowed down', async () => {
  const s = [];
  for (let i = 0; i < 6; i++) s.push((await call('/api/auth/sign-in/email', { email: 'boss@x.test', password: 'wrong wrong' }, { headers: { 'x-client-ip': '9.9.9.9' } })).status);
  assert.ok(s.includes(429), s.join());
});
