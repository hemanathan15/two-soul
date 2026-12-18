const templates = JSON.parse(document.getElementById("template-data").textContent);
const preview = document.getElementById("theme-preview");
const csrfToken = document.querySelector('meta[name=csrf-token]')?.content || "";
let state = {...templates["luxury-romance"]};
let saved = JSON.stringify(state);
let currentId = null;

document.getElementById("saved-theme-select").addEventListener("change", event => {
  const option = event.target.selectedOptions[0];
  if (!option || !option.value) { currentId = null; return; }
  currentId = Number(option.value);
  state = JSON.parse(option.dataset.config);
  document.getElementById("template-select").value = option.dataset.template;
  syncControls(); apply();
});

function apply() {
  preview.style.setProperty("--primary-color", state.primary);
  preview.style.setProperty("--secondary-color", state.secondary);
  preview.style.setProperty("--background-color", state.background);
  preview.style.setProperty("--text-color", state.text);
  preview.style.setProperty("--accent-color", state.accent);
  preview.style.setProperty("--button-color", state.button);
  preview.style.setProperty("--heading-font", `"${state.heading}"`);
  preview.style.setProperty("--body-font", `"${state.body}"`);
  preview.style.setProperty("--radius", `${state.radius}px`);
  preview.style.setProperty("--theme-animation", state.animations ? "floatPreview 3s ease-in-out infinite" : "none");
  preview.style.background = state.backgroundImage ? `url(/static/uploads/${state.backgroundImage}) center/cover, ${state.background}` : state.background;
  preview.className = `shadow-${state.shadow} button-${state.buttonStyle}`;
  preview.querySelector("main").style.color = state.text;
  preview.querySelector("h2").style.fontFamily = `"${state.heading}"`;
}

function syncControls() {
  document.querySelectorAll(".theme-color").forEach(input => input.value = state[input.dataset.key]);
  document.querySelectorAll(".theme-select").forEach(input => input.value = state[input.dataset.key]);
  document.querySelectorAll(".theme-range").forEach(input => input.value = state[input.dataset.key]);
  document.getElementById("animations").checked = !!state.animations;
}

document.getElementById("template-select").addEventListener("change", event => {
  state = {...templates[event.target.value]};
  syncControls(); apply();
});
document.querySelectorAll(".theme-color").forEach(input => input.addEventListener("input", () => { state[input.dataset.key] = input.value; apply(); }));
document.querySelectorAll(".theme-select").forEach(input => input.addEventListener("change", () => { state[input.dataset.key] = input.value; apply(); }));
document.querySelectorAll(".theme-range").forEach(input => input.addEventListener("input", () => { state[input.dataset.key] = input.value; apply(); }));
document.getElementById("animations").addEventListener("change", event => { state.animations = event.target.checked; apply(); });

document.querySelectorAll("[data-device]").forEach(button => button.addEventListener("click", () => {
  document.getElementById("preview-frame").className = `preview-frame ${button.dataset.device}`;
}));

async function saveTheme(publish) {
  const name = prompt("Theme name", "Custom Theme") || "Custom Theme";
  const template = document.getElementById("template-select").value;
  let url = `/admin/themes/save?name=${encodeURIComponent(name)}&template=${encodeURIComponent(template)}`;
  if (currentId) url += `&id=${currentId}`;
  const response = await fetch(url, {method:"POST", headers:{"Content-Type":"application/json","X-CSRFToken":csrfToken}, body:JSON.stringify(state)});
  const result = await response.json();
  if (!response.ok) { alert(result.error || "Could not save theme."); return; }
  currentId = result.id;
  saved = JSON.stringify(state);
  if (publish) {
    const pub = await fetch(`/admin/themes/${currentId}/publish`, {method:"POST", headers:{"X-CSRFToken":csrfToken}});
    if (!pub.ok) alert("Could not publish theme.");
  }
  alert(publish ? "Theme published." : "Draft saved.");
}
document.getElementById("save-theme").addEventListener("click", () => saveTheme(false));
document.getElementById("publish-theme").addEventListener("click", () => saveTheme(true));
document.getElementById("cancel-theme").addEventListener("click", () => { state = JSON.parse(saved); syncControls(); apply(); });

document.getElementById("theme-background").addEventListener("change", async event => {
  if (!event.target.files.length) return;
  const form = new FormData();
  form.append("background", event.target.files[0]);
  form.append("csrf_token", csrfToken);
  const response = await fetch("/admin/themes/upload", {method:"POST", headers:{"X-CSRFToken":csrfToken}, body:form});
  const result = await response.json();
  if (response.ok) { state.backgroundImage = result.path; apply(); } else alert(result.error);
});

document.getElementById("assign-theme").addEventListener("click", async () => {
  const response = await fetch("/admin/themes/assign", {method:"POST", headers:{"Content-Type":"application/json","X-CSRFToken":csrfToken}, body:JSON.stringify({page_id:document.getElementById("assignment-page").value, theme_id:document.getElementById("assignment-theme").value})});
  if (response.ok) alert("Theme assigned."); else alert((await response.json()).error);
});
syncControls(); apply();
