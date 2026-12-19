import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { validate } from './api/submit.js';
import { GET, POST, tally } from './api/expert.js';
import models from './api/_models.json' with { type: 'json' };
import allowed from './api/_allowed.json' with { type: 'json' };

const ok = { labeler_id: '123e4567-e89b-42d3-a456-426614174000', task: 'blind', id: allowed.ids[0],
  q0: 'relevant', q1: 'neutral', q1c: 'high', q2: 'neutral', q2c: '', saved_at: new Date().toISOString() };

test('accepts a valid answer', () => assert.equal(typeof validate(ok), 'object'));
test('accepts not_relevant with empty Q1/Q2', () =>
  assert.equal(typeof validate({ ...ok, q0: 'not_relevant', q1: '', q1c: '', q2: '', q2c: '' }), 'object'));
test('rejects bad input', () => {
  for (const bad of [{ id: 'NOPE00' }, { task: 'arb' }, { q0: 'x' }, { q1: '' }, { q2: 'lean_x' }, { q1c: 'max' },
                     { labeler_id: 'x' },
                     { q0: 'not_relevant' }, { saved_at: 'never' }])
    assert.equal(typeof validate({ ...ok, ...bad }), 'string', JSON.stringify(bad));
});
test('public build has only the blind texts', () => {
  const d = JSON.parse(readFileSync('dist/data.json', 'utf8'));
  assert.equal(d.blind.length, allowed.ids.length);
  assert.deepEqual(Object.keys(d).sort(), ['blind', 'conf', 'guide', 'labels']);
  assert.deepEqual(Object.keys(d.blind[0]).sort(), ['id', 'text']);
  assert.deepEqual(readdirSync('dist').sort(), ['data.json', 'expert.html', 'i18n.js', 'index.html',
    'login.css', 'login.js', 'prompt_v1_ar.txt', 'pub.css', 'pub.js', 'robots.txt']);
});
test('expert API needs a signed-in, unblocked account', async () => {
  const real = globalThis.fetch;
  const as = async user => {
    globalThis.fetch = async () => user === 'down' ? Promise.reject(new Error('down')) : Response.json(user && { user });
    return Promise.all([GET(new Request('http://x/')), POST(new Request('http://x/', { method: 'POST', body: '{}' }))]).then(r => r.map(x => x.status));
  };
  try {
    assert.deepEqual(await as(null), [401, 401]);
    assert.deepEqual(await as({ id: 'a', role: 'blocked' }), [403, 403]);
    assert.deepEqual(await as('down'), [503, 503]);
  } finally { globalThis.fetch = real; }
});
test('files shared with the dashboard are equal', () => {
  for (const f of ['_accounts.js', '_blob.js', 'accounts.js'])
    assert.equal(readFileSync(`api/${f}`, 'utf8'), readFileSync(`../site/api/${f}`, 'utf8'), f);
});
test('tally counts labels and skips empty answers', () =>
  assert.deepEqual(tally([{ q0: 'relevant', q1: 'neutral', q2: 'neutral' }, { q0: 'not_relevant', q1: '', q2: '' }]),
    { q0: { relevant: 1, not_relevant: 1 }, q1: { neutral: 1 }, q2: { neutral: 1 } }));
test('every blind item has the 4 model answers', () => {
  assert.deepEqual(Object.keys(models).sort(), [...allowed.ids].sort());
  for (const m of Object.values(models)) assert.equal(Object.keys(m).length, 4);
});
