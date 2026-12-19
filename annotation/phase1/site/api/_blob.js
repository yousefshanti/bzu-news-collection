// Read JSON records from the private Blob store. Same file in public_label/api and site/api; a test keeps them equal.
import { list, get } from '@vercel/blob';

export async function readOne(pathname) {
  const r = await get(pathname, { access: 'private', useCache: false });
  return r?.statusCode === 200 ? JSON.parse(await new Response(r.stream).text()) : null;
}

export async function readAll(prefix, keep = () => true) {
  const paths = [];
  let cursor;
  do {
    const page = await list({ prefix, cursor });
    paths.push(...page.blobs.map(b => b.pathname).filter(keep));
    cursor = page.hasMore ? page.cursor : undefined;
  } while (cursor);
  const rows = [];
  for (let i = 0; i < paths.length; i += 50) rows.push(...await Promise.all(paths.slice(i, i + 50).map(readOne)));
  return rows.filter(Boolean);
}
