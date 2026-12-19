// GET /api/answers: every public-form answer from the private Blob store bzu-labels (same records export.mjs reads).
// Needs BLOB_READ_WRITE_TOKEN of store bzu-labels in this project's env. Only admins get here: see middleware.js.
import { readAll } from './_blob.js';

// shortcut: one GET per answer on every page load, fine for a few thousand answers; aggregate into one blob if it gets slow
export async function GET() {
  return Response.json(await readAll('submissions/'), { headers: { 'Cache-Control': 'no-store' } });
}
