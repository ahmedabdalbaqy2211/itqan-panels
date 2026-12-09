/* إتقان بانوهات — service worker: التطبيق يفتح من غير نت */
/* v53 · 2026-12-08 — يتغيّر اسم الكاش مع كل نشر */
const VERSION = 'v54-20261209';
const CACHE = 'itqan-' + VERSION;
const SHELL = ['./', './index.html', './manifest.webmanifest', './apple-touch-icon.png'];
const OFFLINE_TEXT = 'مش متاح من غير إنترنت. جرّب تاني لما الشبكة ترجع.';

function offline() {
  return new Response(OFFLINE_TEXT, { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
}

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => Promise.all(SHELL.map((u) => c.add(new Request(u, { cache: 'reload' })).catch(() => null))))
      .then(() => self.skipWaiting())
      .catch(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  // الـSW مسؤول عن تطبيق الحاسبة بس — أي صفحة تانية (زي 8-panel.html) متتلمسش
  if (/\/[^/]+\.html$/.test(url.pathname) && !url.pathname.endsWith('/index.html')) return;

  if (req.mode === 'navigate' || url.pathname.endsWith('/')) {
    e.respondWith((async () => {
      try {
        const res = await fetch(req);
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        return res;
      } catch {
        // نرجّع نفس الصفحة المطلوبة من الكاش — ممنوع نرجّع index.html مكانها
        const hit = await caches.match(req);
        return hit || offline();
      }
    })());
    return;
  }

  // الأصول: الشبكة الأول، والكاش احتياطي، ومن غير ignoreSearch
  e.respondWith((async () => {
    try {
      const res = await fetch(req);
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
      return res;
    } catch {
      const hit = await caches.match(req);
      return hit || new Response('', { status: 504 });
    }
  })());
});
