// Locks the whole dashboard: pages, data files and API are for admins. Only the login page and what it loads stay open.
import { next } from '@vercel/functions';
import { need } from './api/_accounts.js';

export const config = { runtime: 'nodejs' };
const OPEN = ['/login.html', '/login.js', '/login.css', '/i18n.js', '/style.css', '/robots.txt'];

export default async function middleware(request) {
  const { pathname, search, origin } = new URL(request.url);
  // /api/accounts/* checks the role itself, in the accounts service
  if (OPEN.includes(pathname) || /^\/api\/(auth|accounts)\//.test(pathname)) return next();
  const { refuse } = await need(request, ['admin']);
  if (!refuse) return next({ headers: { 'cache-control': 'private, no-store' } });
  if (!request.headers.get('accept')?.includes('text/html')) return refuse;
  return Response.redirect(`${origin}/login.html?next=${encodeURIComponent(pathname + search)}`, 302);
}
