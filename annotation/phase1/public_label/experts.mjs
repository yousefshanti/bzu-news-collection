// Manage expert IDs (the ID is the login for expert.html, so share each one privately).
//   node --env-file=.env.local experts.mjs add "Dr. Name"   -> prints the new ID
//   node --env-file=.env.local experts.mjs list
//   node --env-file=.env.local experts.mjs remove <ID>      -> blocks the login; saved verdicts stay
import { randomInt } from 'node:crypto';
import { put, del } from '@vercel/blob';
import { readAll, readOne } from './api/_blob.js';

const [cmd, arg = ''] = process.argv.slice(2);
const name = arg.trim();
if (cmd === 'add' && name) {
  // the name identifies the expert in the CSV, so it must be unique
  if ((await readAll('experts/')).some(e => e.name === name)) throw new Error(`"${name}" already has an ID`);
  const abc = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; // no 0/O/1/I
  const id = Array.from({ length: 8 }, () => abc[randomInt(abc.length)]).join('');
  await put(`experts/${id}.json`, JSON.stringify({ id, name }), {
    access: 'private', addRandomSuffix: false, contentType: 'application/json' });
  console.log(`${id}  ${name}`);
} else if (cmd === 'list') {
  for (const e of await readAll('experts/')) console.log(`${e.id}  ${e.name}`);
} else if (cmd === 'remove' && name) {
  const path = `experts/${name.toUpperCase()}.json`;
  if (!await readOne(path)) throw new Error('no such ID');
  await del(path);
  console.log('removed');
} else {
  console.log('usage: experts.mjs add "Name" | list | remove <ID>');
  process.exitCode = 1;
}
