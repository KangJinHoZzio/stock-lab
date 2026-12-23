// 둘러보기 영상에 쓸 화면을 docs/ 에서 찍는다. 기사 제목과 YouTube 화면은 찍기 전에 막대로 바꾼다.
// 사용: node capture.mjs <크롬 실행 파일>   (puppeteer-core 필요)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const {default: puppeteer} = await import(process.env.PUPPETEER || 'puppeteer-core');
const here = path.dirname(fileURLToPath(import.meta.url)), docs = path.join(here, '../docs'), out = path.join(here, 'assets');
const type = {'.html': 'text/html', '.json': 'application/json', '.mp4': 'video/mp4', '.jpg': 'image/jpeg', '.png': 'image/png'};
const server = http.createServer((q, r) => {
  const f = path.join(docs, q.url.split('?')[0] === '/' ? 'index.html' : path.normalize(q.url.split('?')[0]));
  if (!f.startsWith(docs) || !fs.existsSync(f)) return r.writeHead(404).end();
  r.writeHead(200, {'content-type': type[path.extname(f)] || 'application/octet-stream'}); fs.createReadStream(f).pipe(r);
}).listen(0, '127.0.0.1');
await new Promise(r => server.on('listening', r));
const browser = await puppeteer.launch({executablePath: process.argv[2], headless: 'shell'});
const page = await browser.newPage();
await page.setViewport({width: 1600, height: 900, deviceScaleFactor: 2.5});
await page.setRequestInterception(true);
page.on('request', q => /youtube|ytimg|raw\.githubusercontent/.test(q.url()) ? q.abort() : q.continue());
await page.goto(`http://127.0.0.1:${server.address().port}/`, {waitUntil: 'networkidle2'});
await page.evaluate(() => document.fonts.ready);
await page.addStyleTag({content: '*{animation:none!important;transition:none!important;caret-color:transparent!important}:focus,:focus-visible{outline:none!important}::-webkit-scrollbar{display:none}'});
const wait = ms => new Promise(r => setTimeout(r, ms)), geo = {};
const rect = s => page.$eval(s, e => {const r = e.getBoundingClientRect(); return [r.x, r.y + scrollY, r.width, r.height].map(n => +n.toFixed(1))});
const full = async n => {await page.mouse.move(1590, 5); await wait(150); await page.screenshot({path: path.join(out, n + '.jpg'), type: 'jpeg', quality: 90, fullPage: true})};
const side = async (n, s) => {await wait(400); await page.screenshot({path: path.join(out, n + '.jpg'), type: 'jpeg', quality: 92, clip: await page.$eval(s, e => {const r = e.getBoundingClientRect(); return {x: r.x, y: r.y, width: r.width, height: r.height}})}); geo[n] = await rect(s)};
await full('p-samsung');
geo.height = await page.evaluate(() => document.documentElement.scrollHeight);
for (const [k, s] of Object.entries({row2: '#board .row:nth-child(2)', board: '#board', main: '#main', day: '#day', line: '[data-m=line]', candle: '[data-m=candle]', five: '.five', table: '#table', ret: '#ret', retT: '.six', valT: '#valT', vals: '#vals', vopen: '#vopen', nopen: '#nopen', yopen: '#yopen', intro: 'a.btn'})) geo[k] = await rect(s);
await page.click('#board .row:nth-child(2)'); await full('p-hynix');
await page.click('[data-m=line]'); await full('p-hynix-line');
// 시황 영상
await page.click('#vopen'); await wait(800); await page.$eval('#video', v => {v.pause(); v.controls = false}); geo.video = await rect('#video');
await page.$eval('#video', v => v.style.opacity = 0);
await side('s-market', '#panel'); geo.raceTab = await rect('#vtabs button:nth-child(2)');
await page.click('#vtabs button:nth-child(2)'); await wait(500); await page.$eval('#video', v => {v.pause(); v.style.opacity = 0}); await side('s-race', '#panel');
// 관련 기사: 제목과 언론사를 막대로
geo.vclose = await rect('#vclose'); await page.click('#vclose'); await page.click('#nopen'); await page.waitForSelector('#nlist a'); await wait(400);
await page.evaluate(() => {
  const bar = (w, h, c, m) => {const b = document.createElement('span'); b.style.cssText = `display:block;width:${w}%;height:${h}px;border-radius:3px;background:${c};margin-top:${m}px`; return b};
  [...document.querySelectorAll('#nlist a')].forEach((a, i, l) => {if (i < l.length - 1) a.replaceChildren(bar([82, 68, 90, 74, 86, 64, 78][i % 7], 15, '#5d777b', 3), bar([34, 28, 38, 30][i % 4], 10, '#3f5a60', 11))});
});
await side('s-news', '#news');
// 공식 영상: 플레이어, 섬네일, 제목을 가림
geo.nclose = await rect('#nclose'); await page.click('#nclose'); await page.click('#yopen'); await wait(600);
await page.evaluate(() => {
  const bar = (w, h, c, m) => {const b = document.createElement('span'); b.style.cssText = `display:block;width:${w}%;height:${h}px;border-radius:3px;background:${c};margin-top:${m}px`; return b};
  const p = document.querySelector('#yplay'), r = p.getBoundingClientRect();
  p.innerHTML = `<div style="height:${r.height}px;background:#223a40;display:grid;place-items:center"><svg width="64" height="64" viewBox="0 0 64 64" style="position:static;width:64px;height:64px"><circle cx="32" cy="32" r="31" fill="#e8f0ee"/><path d="M26 20v24l20-12z" fill="#0f1c1f"/></svg></div>`;
  [...document.querySelectorAll('#ylist button')].forEach((b, i) => {
    const i0 = b.querySelector('img'), h = Math.max(i0.getBoundingClientRect().height, 60), d = document.createElement('div'); d.style.cssText = `width:112px;height:${Math.min(h, 63)}px;background:#223a40`; i0.replaceWith(d);
    b.lastChild.replaceChildren(bar([92, 80, 96, 74][i % 4], 14, '#5d777b', 4), bar([60, 72, 48, 66][i % 4], 14, '#5d777b', 8), bar(40, 10, '#3f5a60', 9))});
});
await side('s-yt', '#yt');
fs.writeFileSync(path.join(here, 'geo.json'), JSON.stringify(geo, null, 1));
await browser.close(); server.close();
console.log(JSON.stringify(geo));
