// First admin: sign up on the site, then run on the server: node --env-file=.env make-admin.js you@example.com
// Later admins are made on the admin page.
import { accounts } from './config.js';

const email = process.argv[2];
const ok = !!email && accounts.setRole(email, 'admin');
console.log(ok ? `${email} is now an admin` : 'No account with that email. Sign up on the site first.');
process.exitCode = ok ? 0 : 1;
