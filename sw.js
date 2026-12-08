// TestTrack Service Worker: macht die App offline-fähig.
// Online wird immer die neueste Version geladen, offline die gespeicherte.
const CACHE = 'testtrack-v101';
const FILES = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './apple-touch-icon.png', './splash.jpg', './splash-pc.jpg'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES).then(() => c.addAll(['./pdfjs.js', './pdfjs-worker.js']).catch(() => {})))); self.skipWaiting(); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('testtrack') && k !== CACHE && k !== 'testtrack-pdf').map(k => caches.delete(k)))));
  self.clients.claim();
});
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  // Fremde Adressen (z.B. Lebensmittel-Datenbank) direkt ans Internet – nur Produktbilder werden offline gemerkt.
  if (new URL(e.request.url).origin !== location.origin && e.request.destination !== 'image') return;
  // Startbild und Icons sofort aus dem Speicher (sonst erscheint das Bild beim Start verspätet = Flackern)
  if (/\/(splash|splash-pc)\.jpg$|\/(icon-192|icon-512|apple-touch-icon)\.png$/.test(new URL(e.request.url).pathname)) {
    e.respondWith(caches.match(e.request, { ignoreSearch: true }).then(r => r || fetch(e.request).then(n => { const c = n.clone(); caches.open(CACHE).then(x => x.put(e.request, c)); return n; })));
    return;
  }
  e.respondWith(
    fetch(e.request).then(r => { const copy = r.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return r; })
      .catch(() => caches.match(e.request, { ignoreSearch: true }).then(r => r || caches.match('./index.html')))
  );
});

// Push-Mitteilungen (kommen über die GitHub Action tools/push/send.mjs)
self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (x) { d = { title: 'TestTrack', body: e.data ? e.data.text() : '' }; }
  const title = d.title || 'TestTrack';
  e.waitUntil(Promise.all([
    self.registration.showNotification(title, { body: d.body || '', icon: 'icon-192.png', badge: 'icon-192.png', tag: d.tag || undefined, data: { url: d.url || './' } }),
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(cs => cs.forEach(c => c.postMessage({ type: 'push', title, body: d.body || '' })))
  ]));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(cs => {
    for (const c of cs) { if ('focus' in c) return c.focus(); }
    return self.clients.openWindow ? self.clients.openWindow(e.notification.data && e.notification.data.url || './') : null;
  }));
});
