// Teranga AI — service worker : site utilisable hors ligne.
// Ressources statiques : cache d'abord (mise à jour en arrière-plan).
// Pages : réseau d'abord, copie gardée ; réseau lent (4,5 s) ou coupé → copie, sinon page /offline.
// Jamais en cache : chat, voix, API, jeton CSRF, proxy d'images.
const VERSION = 'teranga-v65';
const STATIC_CACHE = VERSION + '-static';
const PAGES_CACHE = VERSION + '-pages';
const MAX_PAGES = 40;
// Scripts sans empreinte : hors ligne, la page versionnée (?v=…) retombe sur
// cette copie grâce à ignoreSearch, dès la première visite.
const PRECACHE = ['/offline', '/static/site.css', '/static/theme.js', '/static/home.js', '/static/trip-planner.js',
  '/static/share-page.js', '/static/offline.js', '/icon.svg', '/icon-192.png', '/manifest.webmanifest',
  // Polices du design v2 : même hors connexion, le texte garde son apparence.
  '/static/fonts/atkinson-hyperlegible-400.woff2', '/static/fonts/atkinson-hyperlegible-700.woff2',
  '/static/fonts/bricolage-grotesque.woff2'];
// Pages gardées dès l'installation : l'accueil et l'annuaire des lieux.
const PRECACHE_PAGES = ['/', '/lieux', '/urgences'];
const NEVER_CACHE = ['/chat', '/tts', '/stt', '/realtime-call', '/csrf', '/api/', '/image-proxy', '/explorer-image', '/exchange-rates', '/sw.js'];
const STATIC_PREFIXES = ['/static/', '/icon', '/og.', '/favicon.ico', '/manifest.webmanifest'];

self.addEventListener('install', event => {
  event.waitUntil(
    Promise.all([
      caches.open(STATIC_CACHE).then(cache => cache.addAll(PRECACHE)),
      // Pages rangées avec les pages pour que l'app s'ouvre hors ligne.
      caches.open(PAGES_CACHE).then(cache => cache.addAll(PRECACHE_PAGES)),
    ]).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => !key.startsWith(VERSION)).map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

async function trimPages() {
  const cache = await caches.open(PAGES_CACHE);
  // Les pages préchargées (accueil, lieux, urgences) restent toujours disponibles
  // hors connexion : seules les pages visitées sont retirées, des plus anciennes.
  const keep = new Set(PRECACHE_PAGES.map(path => new URL(path, self.location.origin).href));
  const keys = (await cache.keys()).filter(request => !keep.has(request.url));
  for (let i = 0; i < keys.length - MAX_PAGES; i++) await cache.delete(keys[i]);
}

async function staleWhileRevalidate(event) {
  const request = event.request;
  const cache = await caches.open(STATIC_CACHE);
  const cached = await cache.match(request);
  const network = fetch(request).then(async response => {
    if (response && response.ok) await cache.put(request, response.clone());
    return response;
  }).catch(() => cached || cache.match(request, { ignoreSearch: true }));
  // La mise à jour en arrière-plan doit finir même si la copie en cache est déjà servie.
  event.waitUntil(network.then(() => undefined, () => undefined));
  // Fichier versionné (?v=…) pas encore en cache : réseau, et hors ligne la
  // dernière copie connue du même fichier.
  return cached || network;
}

// Réseau qui traîne (connexion mobile faible) : au-delà, une page déjà gardée s'affiche depuis la copie au lieu d'un
// écran blanc ; la réponse du réseau, quand elle arrive, met la copie à jour pour la prochaine fois (29/11/2026).
const SLOW_NETWORK_MS = 4500;

async function networkFirstPage(event) {
  const request = event.request;
  const cache = await caches.open(PAGES_CACHE);
  const network = fetch(request).then(async response => {
    if (response && response.ok && response.type === 'basic') {
      await cache.put(request, response.clone());
      trimPages();
    }
    return response;
  });
  // La mise à jour de la copie doit finir même si la copie est déjà affichée.
  event.waitUntil(network.then(() => undefined, () => undefined));
  let timer = 0;
  const slow = new Promise(resolve => { timer = setTimeout(() => resolve(null), SLOW_NETWORK_MS); });
  try {
    const first = await Promise.race([network, slow]);
    if (first) { clearTimeout(timer); return first; }
    const cached = await cache.match(request, { ignoreSearch: false });
    if (cached) return cached;
    return await network;  // pas de copie : on attend le réseau, jamais la page « Hors ligne » trop tôt
  } catch (_) {
    clearTimeout(timer);
    const cached = await cache.match(request, { ignoreSearch: false });
    if (cached) return cached;
    const offline = await caches.match('/offline');
    return offline || new Response('Hors ligne', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
  }
}

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (NEVER_CACHE.some(prefix => url.pathname === prefix || url.pathname.startsWith(prefix))) return;
  if (request.mode === 'navigate') {
    event.respondWith(networkFirstPage(event));
    return;
  }
  if (STATIC_PREFIXES.some(prefix => url.pathname.startsWith(prefix))) {
    event.respondWith(staleWhileRevalidate(event));
  }
});
