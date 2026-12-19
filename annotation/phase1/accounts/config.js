// Settings come from .env (never committed): ACCOUNTS_KEY, BETTER_AUTH_SECRET, SITES, and optionally GOOGLE_CLIENT_ID + GOOGLE_CLIENT_SECRET.
import { DatabaseSync } from 'node:sqlite';
import { createAccounts } from './accounts.js';

const env = name => { if (!process.env[name]) throw new Error(`${name} is missing in .env`); return process.env[name]; };
const db = new DatabaseSync(process.env.DB_FILE || new URL('accounts.sqlite', import.meta.url).pathname);
db.exec('pragma journal_mode = wal; pragma busy_timeout = 5000');

export const accounts = await createAccounts({
  db, secret: env('BETTER_AUTH_SECRET'), key: env('ACCOUNTS_KEY'), sites: env('SITES').split(','), protocol: process.env.PROTOCOL || 'https',
  google: process.env.GOOGLE_CLIENT_ID ? { clientId: env('GOOGLE_CLIENT_ID'), clientSecret: env('GOOGLE_CLIENT_SECRET') } : null,
});
