self.addEventListener("push", (event) => {
  let payload = {};
  try {
    payload = event.data ? event.data.json() : {};
  } catch (_) {
    payload = { body: event.data ? event.data.text() : "" };
  }

  const title = payload.title || "Webrem hatırlatıcısı";
  const options = {
    body: payload.body || "Bir hatırlatıcının zamanı geldi.",
    tag: payload.tag || "webrem-reminder",
    renotify: false,
    data: { url: payload.url || "/" },
  };
  event.waitUntil(self.registration.showNotification(title, options));
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const requestedUrl = event.notification.data?.url || "/";
  const target = new URL(requestedUrl, self.location.origin);
  const safeUrl = target.origin === self.location.origin && target.pathname.startsWith("/")
    ? target.href
    : self.location.origin + "/";

  event.waitUntil((async () => {
    const openClients = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const client of openClients) {
      if (client.url.startsWith(self.location.origin) && "focus" in client) {
        await client.navigate(safeUrl);
        return client.focus();
      }
    }
    return self.clients.openWindow(safeUrl);
  })());
});
