// Render the topic map in 4 states for visual review -> build/map_*.png. Usage: node scripts/render_map.mjs
import { chromium } from 'playwright';
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1.5 });
await p.goto('http://localhost:30020/#map'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(1200);
await p.$eval('.map-wrap', e => e.scrollIntoView()); await p.screenshot({ path: 'build/map_default.png' });
const [cx, cy] = await p.$eval('#map-c', c => { const r = c.getBoundingClientRect(); return [r.x + r.width * 0.4, r.y + r.height * 0.4]; });
await p.mouse.move(cx, cy); for (let i = 0; i < 5; i++) { await p.mouse.wheel(0, -200); await p.waitForTimeout(60); }
await p.mouse.move(cx + 40, cy + 30); await p.waitForTimeout(150); await p.screenshot({ path: 'build/map_zoom.png' });
await p.click('#map-reset'); await p.click('#map-legend .chip:nth-child(3)'); await p.$eval('.map-wrap', e => e.scrollIntoView()); await p.screenshot({ path: 'build/map_cluster.png' });
await p.setViewportSize({ width: 390, height: 844 }); await p.click('#map-reset'); await p.waitForTimeout(300); await p.$eval('.map-wrap', e => e.scrollIntoView()); await p.screenshot({ path: 'build/map_mobile.png' });
await b.close();
