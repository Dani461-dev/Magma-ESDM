/*
 * Service worker Lensa MAGMA: hanya untuk menampilkan notifikasi "Ikuti tempat".
 * Notifikasi dikirim server setelah petugas BPBD menyetujui Lembar Desa, tidak pernah
 * otomatis dari data PVMBG. Service worker ini tidak menyimpan cache halaman.
 */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch {
    data = { isi: event.data ? event.data.text() : "" };
  }
  const judul = data.judul || "Lensa MAGMA";
  event.waitUntil(
    self.registration.showNotification(judul, {
      body: data.isi || "Ada Lembar Desa yang baru ditinjau BPBD.",
      tag: data.tag || "lensa",
      icon: "favicon.svg",
      badge: "favicon.svg",
      data: { url: data.url || "./#/app/ikuti" },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const tujuan = new URL(event.notification.data?.url || "./#/app/ikuti", self.location.href);
  // Hanya membuka halaman Lensa sendiri.
  const url = tujuan.origin === self.location.origin ? tujuan.href : new URL("./#/app/ikuti", self.location.href).href;
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((list) => {
      for (const client of list) {
        if ("focus" in client) {
          client.navigate(url);
          return client.focus();
        }
      }
      return self.clients.openWindow(url);
    }),
  );
});
