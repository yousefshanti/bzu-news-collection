import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { validate } from './api/submit.js';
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
  assert.deepEqual(readdirSync('dist').sort(), ['data.json', 'i18n.js', 'index.html', 'prompt_v1_ar.txt', 'robots.txt']);
});
