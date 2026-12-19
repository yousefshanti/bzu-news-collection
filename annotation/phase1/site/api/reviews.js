// GET /api/reviews: every expert verdict, with the experts' names and emails, so admins only.
import { need } from './_accounts.js';
import { readAll } from './_blob.js';

export async function GET(request) {
  const { refuse } = await need(request, ['admin']);
  return refuse ?? Response.json(await readAll('expert_reviews/'), { headers: { 'Cache-Control': 'no-store' } });
}
