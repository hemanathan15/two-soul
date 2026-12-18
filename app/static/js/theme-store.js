(function(){
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";
  async function apply(slug, settings={}) {
    window.TwoSoulsLoader?.show("Applying theme…");
    const response = await fetch(`/theme-store/${encodeURIComponent(slug)}/apply`, {
      method:"POST", headers:{"Content-Type":"application/json","X-CSRFToken":csrf}, body:JSON.stringify(settings)
    });
    window.TwoSoulsLoader?.hide();
    if (response.ok) { alert("Theme applied."); location.href="/"; }
    else alert("Could not apply theme.");
  }
  document.querySelectorAll(".apply-store-theme").forEach(button => button.addEventListener("click", () => apply(button.dataset.slug)));
  document.getElementById("apply-preview")?.addEventListener("click", event => {
    const settings={};
    document.querySelectorAll("[data-setting]").forEach(input => settings[input.dataset.setting]=input.value);
    apply(event.target.dataset.slug, settings);
  });
  document.querySelectorAll("[data-setting]").forEach(input => input.addEventListener("input", () => {
    const preview=document.querySelector(".store-preview");
    if (!preview) return;
    if (input.type==="color") preview.style.setProperty(`--preview-${input.dataset.setting}`, input.value);
  }));
  document.getElementById("reset-preview")?.addEventListener("click", () => location.reload());
})();
