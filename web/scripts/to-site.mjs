// Copies the built files into the website's repo: npm run to-site [path to it]
import { cpSync, existsSync, rmSync } from 'node:fs';
import { resolve } from 'node:path';

const site = resolve(process.argv[2] ?? '../../personal-site');
if (!existsSync(`${site}/index.html`)) throw new Error(`No site at ${site}`);
rmSync(`${site}/assets/ppp`, { recursive: true, force: true });
cpSync('dist', `${site}/assets/ppp`, { recursive: true });
console.log(`Copied to ${site}/assets/ppp`);
