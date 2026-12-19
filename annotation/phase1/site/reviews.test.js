import { test } from 'node:test';
import assert from 'node:assert/strict';
import { GET } from './api/reviews.js';

test('expert reviews are for admins only', async () => {
  const as = async user => {
    globalThis.fetch = async () => user === 'down' ? Promise.reject(new Error('down')) : Response.json(user && { user });
    return (await GET(new Request('https://dash.test/api/reviews'))).status;
  };
  assert.equal(await as(null), 401);
  assert.equal(await as({ role: 'expert' }), 403);
  assert.equal(await as({ role: 'blocked' }), 403);
  assert.equal(await as('down'), 503);
});
