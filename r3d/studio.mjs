// tiny render server used by the python engine:  node studio.mjs jobs.json   jobs: [{fn, args:[...], poses:[...], ids:[...], dir}]
import fs from 'fs'; import puppeteer from 'puppeteer-core';
const J = JSON.parse(fs.readFileSync(process.argv[2])); const here = new URL('.', import.meta.url).pathname;
const b = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: true, protocolTimeout: 600000, args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const pg = await b.newPage(); let bad = 0; pg.on('pageerror', e => { bad++; console.log('ERR', e.message); }); pg.on('console', m => { if (/error/i.test(m.type())) console.log('LOG', m.text().slice(0, 600)); });
await pg.setContent('<body></body>'); await pg.addScriptTag({ path: here + (process.argv[3] || 'main.min.js') });
const save = (f, u) => { fs.writeFileSync(f + '.tmp', Buffer.from(u.slice(u.indexOf(',') + 1), 'base64')); fs.renameSync(f + '.tmp', f); };
let n = 0; const t = Date.now();
for (const j of J) { fs.mkdirSync(j.dir, { recursive: true }); if (!j.poses) { save(`${j.dir}/${j.ids[0]}.png`, await pg.evaluate((f, a) => window[f](...a), j.fn, j.args)); n++; continue; }
  for (let k = 0; k < j.poses.length; k += 6) { const r = await pg.evaluate((f, a, q, L) => L ? window[f](L, q, ...a) : window[f](q, ...a), j.fn, j.args || [], j.poses.slice(k, k + 6), j.L || null); r.forEach((u, i) => { save(`${j.dir}/${j.ids[k + i]}.png`, u); n++; }); } }
console.log(n, 'images', ((Date.now() - t) / Math.max(1, n)).toFixed(0), 'ms each', bad ? bad + ' ERRORS' : ''); await b.close(); process.exit(bad ? 1 : 0);
