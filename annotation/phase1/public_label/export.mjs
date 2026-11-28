// Download every submission into labels_public.csv (same columns as the page's CSV export, plus labeler_id).
// Needs Blob credentials: run `vercel env pull .env.local` here first, then `node --env-file=.env.local export.mjs`.
import { list, get } from '@vercel/blob';
import { writeFileSync } from 'node:fs';

const cols = ['labeler_id', 'labeler', 'task', 'id', 'q0_relevance', 'q1_interest', 'q1_confidence', 'q2_framing',
              'q2_confidence', 'note', 'saved_at', 'received_at'];
const q = s => `"${String(s ?? '').replace(/"/g, '""')}"`;
const rows = [];
let cursor;
do {
  const page = await list({ prefix: 'submissions/', cursor });
  for (const b of page.blobs) {
    const r = await get(b.pathname, { access: 'private', useCache: false });
    if (r?.statusCode !== 200) continue;
    const a = JSON.parse(await new Response(r.stream).text());
    rows.push([a.labeler_id, a.name, 'blind', a.id, a.q0, a.q1, a.q1c, a.q2, a.q2c, a.note, a.saved_at, a.received_at].map(q).join(','));
  }
  cursor = page.hasMore ? page.cursor : undefined;
} while (cursor);
writeFileSync('labels_public.csv', '﻿' + cols.join(',') + '\n' + rows.join('\n') + '\n');
console.log(`wrote labels_public.csv: ${rows.length} answers`);
