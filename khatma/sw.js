// عامل الخدمة لتطبيق «الختمة الموضوعية» — العمل دون إنترنت
// لا يلمس إلا ذاكرته (khatma-…)، فتبقى ذاكرة «رتّلها» (quran-…) كما هي
const SHELL = 'khatma-shell-v001', DATA = 'khatma-data-v1', CDN = 'khatma-cdn-v1';
const SHELL_FILES = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'data/meta.json', 'data/topics.json'];
const CDN_HOSTS = ['fonts.googleapis.com', 'fonts.gstatic.com'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(SHELL).then(c => Promise.all(SHELL_FILES.map(u => c.add(u).catch(() => null)))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  const keep = [SHELL, DATA, CDN];
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('khatma-') && !keep.includes(k)).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // الخطوط الخارجية: من المخزن ثم تحديثه في الخلفية
  if (CDN_HOSTS.includes(url.hostname)) {
    e.respondWith((async () => {
      const c = await caches.open(CDN), hit = await c.match(req);
      const net = fetch(req).then(r => { if (r && (r.ok || r.type === 'opaque')) c.put(req, r.clone()); return r; }).catch(() => null);
      return hit || (await net) || Response.error();
    })());
    return;
  }
  if (url.origin !== location.origin) return; // التلاوة وغيرها: من الشبكة مباشرة

  const scope = new URL(self.registration.scope).pathname;
  // صفحة التطبيق: الشبكة أولاً (لتصل التحديثات) ثم المخزن
  if (req.mode === 'navigate') {
    e.respondWith((async () => {
      try { const r = await fetch(req); if (r.ok) (await caches.open(SHELL)).put('index.html', r.clone()); return r; }
      catch (err) { return (await caches.match('index.html', { cacheName: SHELL })) || Response.error(); }
    })());
    return;
  }
  // ملفات التطبيق الأساسية (meta وtopics والأيقونات): الشبكة أولاً
  const inShell = url.pathname.startsWith(scope) && !url.pathname.startsWith(scope + 'data/s/') && !url.pathname.endsWith('search.json');
  if (inShell) {
    e.respondWith((async () => {
      try { const r = await fetch(req); if (r.ok) (await caches.open(SHELL)).put(req, r.clone()); return r; }
      catch (err) { return (await caches.match(req)) || Response.error(); }
    })());
    return;
  }
  // بيانات السور وفهرس البحث وخطوط صفحات المصحف (../woff2): من المخزن أولاً
  if (url.pathname.startsWith(scope + 'data/') || /\/woff2\/p\d+\.woff2$/.test(url.pathname)) {
    e.respondWith((async () => {
      const c = await caches.open(DATA), hit = await c.match(req);
      if (hit) return hit;
      const r = await fetch(req); if (r.ok) c.put(req, r.clone()); return r;
    })());
  }
});
