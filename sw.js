/* Buzzword offline worker: keeps the app, both word lists (English and Hungarian), the dictionary and the fonts on the phone. */
const V='bz-v11';
const CORE=['./','index.html','words.json','manifest.webmanifest','icon-192.png','icon-512.png','fonts.css','fonts/11adc6349b.woff2','fonts/2a88366808.woff2','fonts/4667f67516.woff2','fonts/691b986613.woff2','hu/words.json','hu/extra.json','hu/remove.json','hu/lemma.json'];
const DEFS='abcdefghijklmnopqrstuvwxyz'.split('').map(c=>`defs/${c}.json`);
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil((async()=>{
  for(const k of await caches.keys())if(k!==V)await caches.delete(k);
  await self.clients.claim();
  const c=await caches.open(V);
  for(const u of DEFS){if(!(await c.match(u)))try{await c.add(u)}catch(_){}}
})())});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;
  const u=new URL(r.url);
  if(u.origin===location.origin&&(r.mode==='navigate'||u.pathname.endsWith('/index.html'))){
    // the page itself: newest when online, cached when not
    e.respondWith(fetch(r).then(res=>{const cp=res.clone();caches.open(V).then(c=>c.put('index.html',cp));return res}).catch(()=>caches.match('index.html')));return}
  if(u.origin===location.origin||/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)){
    e.respondWith(caches.match(r).then(hit=>{
      const net=fetch(r).then(res=>{if(res.ok||res.type==='opaque'){const cp=res.clone();caches.open(V).then(c=>c.put(r,cp))}return res});
      return hit||net}))}
});
