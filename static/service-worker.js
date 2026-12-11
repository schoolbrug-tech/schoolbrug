// Private school data is never put in an offline cache.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
self.addEventListener('push', event => {
  const data = event.data ? event.data.json() : {};
  event.waitUntil(self.registration.showNotification(data.title || 'SchoolBrug', {
    body: data.body || 'Je hebt een nieuw bericht.', icon: '/static/icon.svg',
    data: {url: data.url || '/berichten/'}, tag: 'schoolbrug-bericht'
  }));
});
self.addEventListener('notificationclick', event => {
  event.notification.close();
  const target = new URL(event.notification.data.url, self.location.origin);
  if (target.origin === self.location.origin) event.waitUntil(self.clients.openWindow(target.href));
});
