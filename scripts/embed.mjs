// Precompute session embeddings with the SAME model the browser uses (site/index.html: EMB_MODEL).
// Usage: node scripts/embed.mjs   -> site/data/emb.bin (Float32, n_sessions x 384, program.json order)
//                                  site/data/paper_emb.bin (Int8 = round(v*127), papers in program.json order)
import { pipeline } from '@huggingface/transformers';
import fs from 'fs';
const MODEL = 'Xenova/bge-small-en-v1.5';
const { sessions } = JSON.parse(fs.readFileSync('site/data/program.json'));
const embed = await pipeline('feature-extraction', MODEL, { dtype: 'q8' });
const enc = async (texts) => (await embed(texts, { pooling: 'cls', normalize: true })).tolist();
const D = 384, out = new Float32Array(sessions.length * D);
const pvecs = [];
for (let i = 0; i < sessions.length; i++) {
  const s = sessions[i];
  const [h] = await enc([`${s.title}. ${s.desc}`]);
  const ps = s.papers.length ? await enc(s.papers.map(p => p.title)) : [];
  pvecs.push(...ps);
  // session vector = header embedding + mean paper-title embedding, renormalized
  const v = h.slice();
  if (ps.length) for (let d = 0; d < D; d++) v[d] += ps.reduce((a, p) => a + p[d], 0) / ps.length;
  const n = Math.hypot(...v);
  for (let d = 0; d < D; d++) out[i * D + d] = v[d] / n;
  if (i % 100 === 0) console.log(i, '/', sessions.length);
}
fs.writeFileSync('site/data/emb.bin', Buffer.from(out.buffer));
const q8 = new Int8Array(pvecs.length * D);
pvecs.forEach((v, i) => v.forEach((x, d) => { q8[i * D + d] = Math.round(x * 127); }));
fs.writeFileSync('site/data/paper_emb.bin', Buffer.from(q8.buffer));
console.log('papers embedded:', pvecs.length);
// self-check: a session's own title should retrieve itself first
const [q] = await enc([sessions[42].title]);
const best = [...sessions.keys()].sort((a, b) => dot(b) - dot(a))[0];
function dot(i) { let s = 0; for (let d = 0; d < D; d++) s += q[d] * out[i * D + d]; return s; }
console.log('self-retrieval top1 ok:', best === 42, sessions[best].title);
