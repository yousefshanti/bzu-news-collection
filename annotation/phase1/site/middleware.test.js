import { test } from 'node:test';
import assert from 'node:assert/strict';
import middleware from './middleware.js';

const visit = async (path, user, accept = 'text/html') => {
  globalThis.fetch = async () => user === 'down' ? Promise.reject(new Error('down')) : Response.json(user && { user });
  const r = await middleware(new Request('https://dash.test' + path, { headers: { accept } }));
  return r.headers.get('x-middleware-next') ? 'open' : r.status;
};
const locked = ['/', '/dashboard.html', '/admin.html', '/data/items.json', '/label/', '/label/data.json', '/api/answers', '/api/reviews',
  '/prompt_v1_en.txt', '/login.html/../data/items.json', '/x/login.html', '/api/authx', '/Login.html'];

test('everything except the login page needs an admin', async () => {
  for (const p of locked) {
    for (const user of [null, { role: 'expert' }, { role: 'blocked' }, 'down']) assert.equal(await visit(p, user), 302, p);
    assert.equal(await visit(p, { role: 'admin' }), 'open', p);
  }
  assert.equal(await visit('/data/items.json', null, '*/*'), 401);
  assert.equal(await visit('/data/items.json', { role: 'expert' }, '*/*'), 403);
  assert.equal(await visit('/data/items.json', 'down', '*/*'), 503);
});
test('login page and account API stay open', async () => {
  for (const p of ['/login.html', '/login.js', '/login.css', '/i18n.js', '/style.css', '/api/auth/get-session', '/api/accounts/config']) assert.equal(await visit(p, null), 'open', p);
});
