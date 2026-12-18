(function () {
  const cards = [...document.querySelectorAll(".otd-card")];
  const modal = document.getElementById("memory-modal");
  let current = 0;
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content;

  function notify(message) {
    const notice = document.getElementById("otd-notice");
    if (!notice) return;
    notice.textContent = message;
    notice.classList.add("visible");
    setTimeout(() => notice.classList.remove("visible"), 3500);
  }
  if (cards.length) notify(`${cards.length} memory moment${cards.length === 1 ? "" : "s"} discovered on this day.`);

  function show(index) {
    if (!cards.length) return;
    current = (index + cards.length) % cards.length;
    const card = cards[current];
    const img = card.querySelector("img");
    const video = card.querySelector("video");
    const media = modal.querySelector(".modal-media");
    media.innerHTML = "";
    if (video) media.innerHTML = `<video controls autoplay src="${video.src}"></video>`;
    else if (img) media.innerHTML = `<img src="${img.dataset.full || img.src}" alt="${card.querySelector("h2").textContent}">`;
    modal.querySelector("#modal-title").textContent = card.querySelector("h2").textContent;
    modal.querySelector("#modal-date").textContent = card.querySelector("time")?.textContent || "";
    modal.querySelector("#modal-description").textContent = card.querySelector(".otd-card-copy > p")?.textContent || card.dataset.description || "";
    if (!modal.open) modal.showModal();
  }

  cards.forEach((card, index) => card.querySelector(".view-memory")?.addEventListener("click", () => show(index)));
  document.querySelector(".modal-close")?.addEventListener("click", () => modal.close());
  document.getElementById("modal-prev")?.addEventListener("click", () => show(current - 1));
  document.getElementById("modal-next")?.addEventListener("click", () => show(current + 1));
  modal?.addEventListener("click", event => { if (event.target === modal) modal.close(); });

  document.querySelectorAll(".favourite-memory").forEach(button => button.addEventListener("click", async () => {
    const response = await fetch(`/memories/${button.dataset.id}/favourite`, {method:"POST", headers:{"X-CSRFToken":csrf}});
    if (!response.ok) return;
    const result = await response.json();
    button.textContent = result.favourite ? "♥" : "♡";
  }));

  document.querySelectorAll(".share-memory").forEach(button => button.addEventListener("click", async () => {
    const response = await fetch(`/memories/${button.dataset.id}/share`, {method:"POST", headers:{"X-CSRFToken":csrf}});
    if (!response.ok) return;
    const result = await response.json();
    if (navigator.share) navigator.share({title:"TWO SOULS memory", url:result.url}).catch(() => {});
    else if (navigator.clipboard) navigator.clipboard.writeText(result.url).then(() => notify("Secure share link copied."));
  }));

  const observer = "IntersectionObserver" in window ? new IntersectionObserver(entries => {
    entries.forEach(entry => { if (entry.isIntersecting) entry.target.classList.add("revealed"); });
  }, {threshold:.12}) : null;
  cards.forEach(card => observer ? observer.observe(card) : card.classList.add("revealed"));
})();
