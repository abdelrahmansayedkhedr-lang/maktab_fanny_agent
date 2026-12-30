/* Service Worker — ERTH Studio PWA (v7) */
const CACHE = 'erth-team-v3';
const SHELL = [
  '/',
  '/manifest.webmanifest',
  '/static/icon-192.png',
  '/static/icon-512.png',
  '/static/erth_onboarding.css',
  '/static/erth_onboarding.js',
  '/static/dome.svg','/static/friends.svg','/static/community.css','/static/community.js','/static/knowledge.css','/static/knowledge.js',
  '/static/team.js','/static/team.css',
  '/fonts/Cairo-Regular.ttf',
  '/fonts/Cairo-Bold.ttf'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE).then((c) => c.addAll(SHELL).catch(() => {})).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  // API & bridge & auth & downloads always hit network directly (never stale)
  if (e.request.method !== 'GET' || url.search || url.pathname.startsWith('/api/') || url.pathname.startsWith('/bridge/') || url.pathname.startsWith('/download') || url.pathname.endsWith('.zip')) {
    return;
  }
  e.respondWith(
    fetch(e.request).then((res) => {
      if (e.request.method === 'GET' && res && res.status === 200) {
        const clone = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, clone)).catch(() => {});
      }
      return res;
    }).catch(() => caches.match(e.request))
  );
});
