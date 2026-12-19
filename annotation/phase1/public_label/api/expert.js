// Expert review. The expert ID (header x-expert-id) is the login; IDs are made by experts.mjs.
// GET  /api/expert: the human and model answers for every article that has a human answer, plus this expert's own verdicts.
// POST /api/expert: store one verdict as expert_reviews/<expert_id>/<item_id>.json (a re-save overwrites).
import { createHash } from 'node:crypto';
import { put } from '@vercel/blob';
import { readAll, readOne } from './_blob.js';
import { labelError } from './submit.js';
import models from './_models.json' with { type: 'json' };

const ID = /^[A-HJ-NP-Z2-9]{8}$/;
const NO_STORE = { headers: { 'Cache-Control': 'no-store' } };
const fail = (error, status) => Response.json({ error }, { status, ...NO_STORE });

async function login(request) {
  const id = (request.headers.get('x-expert-id') ?? '').toUpperCase();
  return ID.test(id) ? readOne(`experts/${id}.json`) : null;
}

// [{q0, q1, q2}, ...] -> {q0: {label: count}, ...}; empty answers are not counted
export function tally(answers) {
  const votes = { q0: {}, q1: {}, q2: {} };
  for (const a of answers) for (const q in votes) if (a[q]) votes[q][a[q]] = (votes[q][a[q]] ?? 0) + 1;
  return votes;
}

export async function GET(request) {
  const expert = await login(request);
  if (!expert) return fail('unknown expert id', 401);
  const [answers, reviews] = await Promise.all([readAll('submissions/'), readAll(`expert_reviews/${expert.id}/`)]);
  // each expert gets their own fixed random order, the same on every device, so partial work spreads over all articles
  const rank = id => createHash('sha256').update(expert.id + id).digest('hex');
  const items = Object.entries(Object.groupBy(answers.filter(a => models[a.id]), a => a.id))
    .map(([id, xs]) => ({ id, human: tally(xs), model: tally(Object.values(models[id])) }))
    .sort((a, b) => rank(a.id) < rank(b.id) ? -1 : 1);
  return Response.json({ name: expert.name, items,
    reviews: Object.fromEntries(reviews.map(({ id, q0, q1, q2 }) => [id, { q0, q1, q2 }])) }, NO_STORE);
}

export async function POST(request) {
  const expert = await login(request);
  if (!expert) return fail('unknown expert id', 401);
  const text = await request.text();
  if (text.length > 10000) return fail('too large', 413);
  let b;
  try { b = JSON.parse(text); } catch { return fail('bad json', 400); }
  const error = labelError(b);
  if (error) return fail(error, 400);
  // keep the human answers as they are now: a labeler can still change theirs after this verdict
  const human = (await readAll('submissions/', p => p.endsWith(`/${b.id}.json`)))
    .map(({ labeler_id, q0, q1, q2 }) => ({ labeler_id, q0, q1, q2 }));
  if (!human.length) return fail('no human answer for this item', 400);
  await put(`expert_reviews/${expert.id}/${b.id}.json`, JSON.stringify({ expert: expert.name, id: b.id,
    q0: b.q0, q1: b.q1, q2: b.q2, human, received_at: new Date().toISOString() }), {
    access: 'private', addRandomSuffix: false, allowOverwrite: true, contentType: 'application/json' });
  return Response.json({ ok: true }, NO_STORE);
}
