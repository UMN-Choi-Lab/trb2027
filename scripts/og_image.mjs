// Build the link-preview image site/og.png (1200x630) from the live topic map. Usage: node scripts/og_image.mjs (local server running)
import { chromium } from 'playwright';
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1400, height: 1000 }, deviceScaleFactor: 1 });
await p.goto((process.env.HUB_URL || 'http://localhost:30020/') + '#map'); await p.waitForTimeout(1500);
await p.$eval('#map-lab', el => { el.checked = true; });
// brighten the dots only: v' = bg + 2.2 * (v - bg), so the #0f1117 background stays exactly the same
const map = await p.$eval('#map-c', c => { const g = c.getContext('2d'), im = g.getImageData(0, 0, c.width, c.height), d = im.data, bg = [15, 17, 23];
  for (let i = 0; i < d.length; i += 4) for (let k = 0; k < 3; k++) d[i + k] = Math.min(255, bg[k] + 2.2 * (d[i + k] - bg[k]));
  g.putImageData(im, 0, 0); return c.toDataURL('image/png'); });
await p.setViewportSize({ width: 1200, height: 630 });
await p.setContent(`<html><body style="margin:0;width:1200px;height:630px;background:#0f1117;font-family:system-ui,sans-serif;overflow:hidden;position:relative">
  <img src="${map}" style="position:absolute;right:-60px;top:0;height:630px;opacity:1">
  <div style="position:absolute;inset:0;background:linear-gradient(90deg,#0f1117 0%,#0f1117 38%,rgba(15,17,23,.55) 62%,rgba(15,17,23,0) 100%)"></div>
  <div style="position:absolute;left:64px;top:70px;width:560px;color:#fff">
    <div style="font-size:19px;letter-spacing:.12em;white-space:nowrap;color:#ffcc33;font-weight:700">UNOFFICIAL · JAN 10–14, 2027 · DC</div>
    <div style="font-size:72px;font-weight:800;line-height:1.02;margin-top:22px;letter-spacing:-.03em">TRB 2027<br>Program Hub</div>
    <div style="font-size:26px;color:#cbd5e1;margin-top:26px;line-height:1.35">Find sessions for your paper, explore the topic map, build your schedule.</div>
    <div style="font-size:20px;color:#94a3b8;margin-top:34px">665 sessions · 5,468 papers · by the Choi Lab @ UMN</div>
  </div></body></html>`);
await p.waitForTimeout(300); await p.screenshot({ path: 'site/og.png' }); await b.close();
