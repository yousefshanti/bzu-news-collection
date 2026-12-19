// POST /api/submit: store one labeler's answer for one item as a private Blob.
// Path submissions/<labeler_id>/<item_id>.json, so a re-save overwrites instead of duplicating.
import { put } from '@vercel/blob';
import allowed from './_allowed.json' with { type: 'json' };

const IDS = new Set(allowed.ids);
const L = allowed.labels;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const NEEDS_Q = ['relevant', 'partly_relevant'];

// Why the item id or the Q0/Q1/Q2 labels are invalid, or null. Also used by api/expert.js.
export function labelError(b) {
  if (!b || typeof b !== 'object') return 'body must be a JSON object';
  if (!IDS.has(b.id)) return 'unknown item';
  if (!L.q0_relevance.includes(b.q0)) return 'bad q0';
  const needs = NEEDS_Q.includes(b.q0);
  const oneOf = (v, opts) => (needs ? opts.includes(v) : v === '');
  if (!oneOf(b.q1, L.q1_interest) || !oneOf(b.q2, L.q2_framing)) return 'bad q1/q2';
  return null;
}

// Returns the clean record, or a string describing why the input is rejected.
export function validate(b) {
  const error = labelError(b);
  if (error) return error;
  if (!UUID.test(b.labeler_id ?? '')) return 'bad labeler_id';
  if (b.task !== 'blind') return 'unknown item';
  const needs = NEEDS_Q.includes(b.q0);
  for (const c of [b.q1c, b.q2c]) if (c !== '' && !(needs && allowed.conf.includes(c))) return 'bad confidence';
  if (Number.isNaN(Date.parse(b.saved_at))) return 'bad saved_at';
  return { labeler_id: b.labeler_id, id: b.id, q0: b.q0, q1: b.q1, q1c: b.q1c,
           q2: b.q2, q2c: b.q2c, saved_at: b.saved_at, received_at: new Date().toISOString() };
}

export async function POST(request) {
  const text = await request.text();
  if (text.length > 10000) return Response.json({ error: 'too large' }, { status: 413 });
  let body;
  try { body = JSON.parse(text); } catch { return Response.json({ error: 'bad json' }, { status: 400 }); }
  const rec = validate(body);
  if (typeof rec === 'string') return Response.json({ error: rec }, { status: 400 });
  await put(`submissions/${rec.labeler_id}/${rec.id}.json`, JSON.stringify(rec), {
    access: 'private', addRandomSuffix: false, allowOverwrite: true, contentType: 'application/json' });
  return Response.json({ ok: true });
}
