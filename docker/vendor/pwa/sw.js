/* Red de Acopio service worker — offline-first for damnificados with no signal.
 * After the first online load, the home + reservation form + map assets are
 * cached so the app opens and the center list / "cómo llegar" work offline.
 * Map tiles are cached as they are viewed (previously-seen areas show offline).
 */
const VERSION = 'acopio-v4';
const STATIC_CACHE = 'static-' + VERSION;
const PAGE_CACHE = 'pages-' + VERSION;
const TILE_CACHE = 'tiles-' + VERSION;

const STATIC_PRECACHE = [
  '/eden/static/vendor/leaflet/leaflet.css',
  '/eden/static/vendor/leaflet/leaflet.js',
  '/eden/static/vendor/leaflet/images/marker-icon.png',
  '/eden/static/vendor/leaflet/images/marker-icon-2x.png',
  '/eden/static/vendor/leaflet/images/marker-shadow.png',
  '/eden/static/vendor/pwa/app.js',
  '/eden/static/vendor/pwa/manifest.json',
  '/eden/static/vendor/pwa/icons/icon-192.png'
];
// Pages cached best-effort so the app opens offline after the first online load.
const PAGE_PRECACHE = ['/eden/default/index', '/eden/acopio/reservar', '/eden/acopio/novedades'];

self.addEventListener('install', (e) => {
  e.waitUntil((async () => {
    const c = await caches.open(STATIC_CACHE);
    await c.addAll(STATIC_PRECACHE);
    const p = await caches.open(PAGE_CACHE);
    await Promise.all(PAGE_PRECACHE.map((u) => p.add(u).catch(() => {})));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k.indexOf(VERSION) === -1).map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

function isTile(url) { return url.indexOf('tile.openstreetmap.org') !== -1; }
function isStatic(url) { return url.indexOf('/eden/static/') !== -1; }

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return; // POST reservations are handled by app.js queue
  const url = req.url;

  // Map tiles: cache-first (serve previously-seen areas offline).
  if (isTile(url)) {
    e.respondWith(caches.open(TILE_CACHE).then((c) =>
      c.match(req).then((hit) => hit || fetch(req).then((res) => {
        if (res && res.status === 200) c.put(req, res.clone());
        return res;
      }).catch(() => hit))
    ));
    return;
  }

  // Our static assets: cache-first.
  if (isStatic(url)) {
    e.respondWith(caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      if (res && res.ok) { const copy = res.clone(); caches.open(STATIC_CACHE).then((c) => c.put(req, copy)); }
      return res;
    })));
    return;
  }

  // Pages / navigations: network-first, fall back to cache, then to cached home.
  const accept = req.headers.get('accept') || '';
  if (req.mode === 'navigate' || accept.indexOf('text/html') !== -1) {
    e.respondWith(fetch(req).then((res) => {
      if (res && res.ok) { const copy = res.clone(); caches.open(PAGE_CACHE).then((c) => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match(req).then((hit) => hit || caches.match('/eden/default/index'))));
    return;
  }

  e.respondWith(caches.match(req).then((hit) => hit || fetch(req)));
});
