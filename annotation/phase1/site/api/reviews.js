// GET /api/reviews: every expert verdict. Only admins get here: see middleware.js.
import { readAll } from './_blob.js';

export async function GET() {
  return Response.json(await readAll('expert_reviews/'), { headers: { 'Cache-Control': 'no-store' } });
}
