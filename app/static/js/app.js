document.querySelector(".nav-toggle")?.addEventListener("click", () => {
  const nav = document.querySelector(".site-header nav");
  nav?.classList.toggle("open");
  document.querySelector(".nav-toggle")?.setAttribute("aria-expanded", String(nav?.classList.contains("open")));
});

document.querySelectorAll("[data-copy]").forEach((button) => {
  button.addEventListener("click", async () => {
    await navigator.clipboard.writeText(button.dataset.copy);
    const original = button.textContent;
    button.textContent = "Copied";
    setTimeout(() => button.textContent = original, 1500);
  });
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => navigator.serviceWorker.register("/sw.js").catch(() => {}));
}

const submitLocks = new WeakSet();
document.querySelectorAll("form").forEach((form) => {
  form.addEventListener("submit", (event) => {
    if (submitLocks.has(form)) {
      event.preventDefault();
      return;
    }
    submitLocks.add(form);
    if (form.classList.contains("upload-form")) {
      const status = form.parentElement.querySelector(".upload-status");
      status?.classList.add("visible");
      window.TwoSoulsLoader?.show("Uploading…");
    } else {
      window.TwoSoulsLoader?.show("Loading…");
    }
    form.querySelectorAll("button[type=submit], button:not([type])").forEach((button) => {
      button.disabled = true;
      button.setAttribute("aria-busy", "true");
    });
  });

  window.addEventListener("pageshow", () => window.TwoSoulsLoader?.hide());
});
