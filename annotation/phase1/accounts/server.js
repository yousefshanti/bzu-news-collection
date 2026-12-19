// Runs the accounts service on 127.0.0.1 only; Tailscale Funnel gives it a public HTTPS address.
import { createServer } from 'node:http';
import { accounts } from './config.js';

const MAX = 20000;
createServer(async (req, res) => {
  try {
    const chunks = [];
    let size = 0;
    for await (const c of req) { if ((size += c.length) > MAX) { res.writeHead(413).end(); return; } chunks.push(c); }
    const headers = new Headers();
    for (const [k, v] of Object.entries(req.headers)) headers.set(k, Array.isArray(v) ? v.join(', ') : v);
    const site = headers.get('x-site-host') ?? 'unknown.invalid';
    headers.set('host', site);
    const r = await accounts.handler(new Request(new URL(req.url, `${process.env.PROTOCOL || 'https'}://${site}`), {
      method: req.method, headers, ...(!['GET', 'HEAD'].includes(req.method) && { body: Buffer.concat(chunks) }) }));
    const out = Object.fromEntries(r.headers);
    if (r.headers.getSetCookie().length) out['set-cookie'] = r.headers.getSetCookie();
    res.writeHead(r.status, out).end(Buffer.from(await r.arrayBuffer()));
  } catch (e) {
    console.error(e);
    if (!res.headersSent) res.writeHead(500, { 'content-type': 'application/json' });
    res.end('{"error":"server error"}');
  }
}).listen(Number(process.env.PORT || 3100), '127.0.0.1', function () { console.log(`accounts on 127.0.0.1:${this.address().port}`); });
