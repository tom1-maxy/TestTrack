// TestTrack Service Worker: macht die App offline-fähig.
// Online wird immer die neueste Version geladen, offline die gespeicherte.
const CACHE = 'testtrack-v78';
const FILES = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './apple-touch-icon.png', './splash.jpg', './splash-pc.jpg'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES).then(() => c.addAll(['./pdfjs.js', './pdfjs-worker.js']).catch(() => {})))); self.skipWaiting(); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE && k !== 'testtrack-pdf').map(k => caches.delete(k)))));
  self.clients.claim();
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  // Fremde Adressen (z.B. Lebensmittel-Datenbank) direkt ans Internet – nur Produktbilder werden offline gemerkt.
  if (new URL(e.request.url).origin !== location.origin && e.request.destination !== 'image') return;
  e.respondWith(
    fetch(e.request).then(r => { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r; })
      .catch(() => caches.match(e.request, { ignoreSearch: true }).then(r => r || caches.match('./index.html')))
  );
});
