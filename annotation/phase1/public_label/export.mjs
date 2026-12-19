// Download every public submission into labels_public.csv (one row per labeler per item)
// and every expert verdict into labels_expert.csv (one row per expert per item per answer compared).
// Needs Blob credentials: run `vercel env pull .env.local` here first, then `node --env-file=.env.local export.mjs`.
import { writeFileSync } from 'node:fs';
import { readAll } from './api/_blob.js';
import models from './api/_models.json' with { type: 'json' };

const q = s => `"${String(s ?? '').replace(/"/g, '""')}"`;
function write(file, cols, rows) {
  writeFileSync(file, '\ufeff' + [cols, ...rows.map(r => r.map(q))].map(r => r.join(',')).join('\n') + '\n');
  console.log(`wrote ${file}: ${rows.length} rows`);
}

write('labels_public.csv', ['labeler_id', 'task', 'id', 'q0_relevance', 'q1_interest', 'q1_confidence', 'q2_framing',
  'q2_confidence', 'saved_at', 'received_at'],
  (await readAll('submissions/')).map(a => [a.labeler_id, 'blind', a.id, a.q0, a.q1, a.q1c, a.q2, a.q2c, a.saved_at, a.received_at]));

// *_match: 1 = this answer is the one the expert chose, 0 = not, empty = the expert says the question does not apply
const match = (expert, answer) => expert ? Number(expert === answer) : '';
write('labels_expert.csv', ['expert', 'id', 'expert_q0', 'expert_q1', 'expert_q2', 'kind', 'answered_by', 'q0', 'q1', 'q2',
  'q0_match', 'q1_match', 'q2_match', 'received_at'],
  (await readAll('expert_reviews/')).flatMap(r => [
    ...r.human.map(a => ['human', a.labeler_id, a]),
    ...Object.entries(models[r.id]).map(([m, a]) => ['model', m, a]),
  ].map(([kind, by, a]) => [r.expert, r.id, r.q0, r.q1, r.q2, kind, by, a.q0, a.q1, a.q2,
    match(r.q0, a.q0), match(r.q1, a.q1), match(r.q2, a.q2), r.received_at])));
