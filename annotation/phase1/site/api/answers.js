// GET /api/answers: every public-form answer from the private Blob store bzu-labels (same records export.mjs reads).
// Needs BLOB_READ_WRITE_TOKEN of store bzu-labels in this project's env.
import { list, get } from '@vercel/blob';

export async function GET() {
  const blobs = [];
  let cursor;
  do {
    const page = await list({ prefix: 'submissions/', cursor });
    blobs.push(...page.blobs);
    cursor = page.hasMore ? page.cursor : undefined;
  } while (cursor);
  // shortcut: one GET per answer on every page load, fine for a few thousand answers; aggregate into one blob if it gets slow
  const rows = [];
  for (let i = 0; i < blobs.length; i += 50) {
    rows.push(...await Promise.all(blobs.slice(i, i + 50).map(async b => {
      const r = await get(b.pathname, { access: 'private', useCache: false });
      return r?.statusCode === 200 ? JSON.parse(await new Response(r.stream).text()) : null;
    })));
  }
  return Response.json(rows.filter(Boolean), { headers: { 'Cache-Control': 'no-store' } });
}
