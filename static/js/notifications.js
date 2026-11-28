(() => {
  const panel = document.querySelector("[data-push-settings]");
  if (!panel) return;

  const status = panel.querySelector("[data-push-status]");
  const enableButton = panel.querySelector("[data-push-enable]");
  const testButton = panel.querySelector("[data-push-test]");
  const disableButton = panel.querySelector("[data-push-disable]");
  const csrfToken = panel.querySelector("input[name='csrfmiddlewaretoken']")?.value;
  const supported = "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;

  const setStatus = (message) => {
    status.textContent = message;
  };

  const decodeApplicationKey = (key) => {
    const padded = key.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(key.length / 4) * 4, "=");
    return Uint8Array.from(atob(padded), (character) => character.charCodeAt(0));
  };

  const postJson = async (url, payload) => {
    const response = await fetch(url, {
      method: "POST",
      credentials: "same-origin",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrfToken,
      },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "İstek tamamlanamadı.");
    return data;
  };

  const refreshState = async () => {
    if (!supported) {
      setStatus("Bu tarayıcı Web Push bildirimlerini desteklemiyor. Hatırlatıcılarını uygulama içinde görebilirsin.");
      enableButton.hidden = true;
      return;
    }
    if (!window.isSecureContext) {
      setStatus("Bildirim izni HTTPS bağlantısında veya localhost üzerinde kullanılabilir.");
      enableButton.disabled = true;
      return;
    }
    if (Notification.permission === "denied") {
      setStatus("Tarayıcı izni kapalı. İzinleri tarayıcı ayarlarından açabilirsin.");
      return;
    }

    const registration = await navigator.serviceWorker.getRegistration("/");
    const subscription = registration && await registration.pushManager.getSubscription();
    const active = Boolean(subscription);
    enableButton.hidden = active;
    testButton.hidden = !active;
    disableButton.hidden = !active;
    setStatus(active
      ? "Bu tarayıcı bildirim almak üzere etkin."
      : Notification.permission === "granted"
        ? "İzin verilmiş; bu tarayıcı henüz Web Push'a abone değil."
        : "Bildirimler kapalı. İzin istemek için düğmeye bas.");
  };

  enableButton.addEventListener("click", async () => {
    enableButton.disabled = true;
    try {
      const permission = await Notification.requestPermission();
      if (permission !== "granted") {
        setStatus(permission === "denied"
          ? "Tarayıcı izni reddetti. İzinleri tarayıcı ayarlarından değiştirebilirsin."
          : "Bildirim izni verilmedi.");
        return;
      }
      const registration = await navigator.serviceWorker.register("/service-worker.js", { scope: "/" });
      let subscription = await registration.pushManager.getSubscription();
      if (!subscription) {
        subscription = await registration.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: decodeApplicationKey(panel.dataset.publicKey),
        });
      }
      await postJson(panel.dataset.subscribeUrl, subscription.toJSON());
      setStatus("Bu tarayıcı bildirim almak üzere etkinleştirildi.");
      await refreshState();
    } catch (error) {
      setStatus(error.message || "Bildirimler etkinleştirilemedi. Tekrar deneyebilirsin.");
    } finally {
      enableButton.disabled = false;
    }
  });

  disableButton.addEventListener("click", async () => {
    disableButton.disabled = true;
    try {
      const registration = await navigator.serviceWorker.getRegistration("/");
      const subscription = registration && await registration.pushManager.getSubscription();
      if (subscription) {
        await postJson(panel.dataset.unsubscribeUrl, { endpoint: subscription.endpoint });
        await subscription.unsubscribe();
      }
      setStatus("Bu tarayıcıdaki bildirimler kapatıldı.");
      await refreshState();
    } catch (error) {
      setStatus(error.message || "Bildirimler kapatılamadı. Tekrar deneyebilirsin.");
    } finally {
      disableButton.disabled = false;
    }
  });

  testButton.addEventListener("click", async () => {
    testButton.disabled = true;
    setStatus("Test bildirimi gönderiliyor…");
    try {
      await postJson(panel.dataset.testUrl, {});
      setStatus("Test bildirimi gönderildi.");
    } catch (error) {
      setStatus(error.message || "Test bildirimi gönderilemedi.");
    } finally {
      testButton.disabled = false;
    }
  });

  refreshState().catch(() => setStatus("Tarayıcı bildirim durumu okunamadı."));
})();
