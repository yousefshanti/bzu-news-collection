// Download every public submission into labels_public.csv (one row per labeler per item).
// Expert verdicts are downloaded on the dashboard's admin page.
// Needs Blob credentials: run `vercel env pull .env.local` here first, then `node --env-file=.env.local export.mjs`.
import { writeFileSync } from 'node:fs';
import { readAll } from './api/_blob.js';

const q = s => `"${String(s ?? '').replace(/"/g, '""')}"`;
function write(file, cols, rows) {
  writeFileSync(file, '\ufeff' + [cols, ...rows.map(r => r.map(q))].map(r => r.join(',')).join('\n') + '\n');
  console.log(`wrote ${file}: ${rows.length} rows`);
}

write('labels_public.csv', ['labeler_id', 'task', 'id', 'q0_relevance', 'q1_interest', 'q1_confidence', 'q2_framing',
  'q2_confidence', 'saved_at', 'received_at'],
  (await readAll('submissions/')).map(a => [a.labeler_id, 'blind', a.id, a.q0, a.q1, a.q1c, a.q2, a.q2c, a.saved_at, a.received_at]));
