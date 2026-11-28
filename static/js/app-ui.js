(() => {
  const root = document.documentElement;
  const toggle = document.querySelector("[data-theme-toggle]");
  const themeIcon = document.querySelector("[data-theme-icon]");
  const themeMeta = document.querySelector("#theme-color-meta");

  const updateThemeButton = () => {
    const dark = root.dataset.theme === "dark";
    if (themeIcon) themeIcon.textContent = dark ? "☀" : "☾";
    if (toggle) toggle.setAttribute("aria-label", dark ? "Açık temaya geç" : "Koyu temaya geç");
    if (themeMeta) themeMeta.content = dark ? "#111a19" : "#f7f9f8";
  };

  updateThemeButton();
  toggle?.addEventListener("click", () => {
    const dark = root.dataset.theme !== "dark";
    if (dark) root.dataset.theme = "dark";
    else delete root.dataset.theme;
    try {
      localStorage.setItem("webrem-theme", dark ? "dark" : "light");
    } catch (_) {}
    updateThemeButton();
  });

  document.querySelectorAll(".message-dismiss").forEach((button) => {
    button.addEventListener("click", () => button.closest(".message")?.remove());
  });

  const dialog = document.querySelector("[data-confirm-dialog]");
  let pendingDeleteForm = null;
  document.querySelectorAll("[data-confirm-delete]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!dialog?.showModal) return;
      event.preventDefault();
      pendingDeleteForm = form;
      dialog.showModal();
      dialog.querySelector("[data-confirm-accept]")?.focus();
    });
  });

  dialog?.addEventListener("close", () => {
    if (dialog.returnValue === "confirm" && pendingDeleteForm) {
      pendingDeleteForm.submit();
    } else {
      pendingDeleteForm?.querySelector("button[type='submit']")?.focus();
    }
    pendingDeleteForm = null;
  });
})();
