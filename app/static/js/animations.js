(function(){
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const settings = window.TWO_SOULS_ANIMATION_SETTINGS || {};
  const enabled = settings.animationsEnabled !== false && !reduced;
  const speed = settings.animationSpeed || "normal";
  document.documentElement.style.setProperty("--motion-speed", speed === "slow" ? ".72" : speed === "fast" ? "1.45" : "1");

  const loader = document.getElementById("global-loader");
  if (loader) loader.dataset.style = settings.loaderStyle || "heart";

  function showLoader(text) {
    if (!loader) return;
    loader.querySelector("p").textContent = text || "Loading…";
    loader.classList.add("visible");
    loader.setAttribute("aria-hidden", "false");
  }
  function hideLoader() {
    if (!loader) return;
    loader.classList.remove("visible");
    loader.setAttribute("aria-hidden", "true");
  }
  window.TwoSoulsLoader = {show:showLoader, hide:hideLoader};

  const intro = document.getElementById("landing-intro");
  if (intro) {
    intro.setAttribute("aria-hidden", "false");
    const particles = settings.particlesEnabled !== false && enabled;
    if (particles) {
      for (let i=0;i<18;i++) {
        const particle=document.createElement("i");
        particle.style.left=`${(i*37)%100}%`;
        particle.style.animationDelay=`-${(i*0.7)%7}s`;
        const slug=window.TWO_SOULS_THEME || "";
        if (["romantic-pink","sunset-love"].includes(slug)) particle.textContent="♥";
        if (["lavender-dream","midnight-galaxy"].includes(slug)) particle.textContent="✦";
        if (slug==="vintage-memories") { particle.style.width="18px"; particle.style.height="18px"; particle.style.border="1px solid currentColor"; particle.style.background="transparent"; }
        intro.querySelector(".intro-particles").appendChild(particle);
      }
    }
    if (!enabled) intro.classList.add("done");
    else {
      const key="two-souls-landing-seen";
      if (sessionStorage.getItem(key)) intro.classList.add("done");
      else {
        sessionStorage.setItem(key,"1");
        setTimeout(() => intro.classList.add("done"), 2600);
      }
    }
  }

  document.querySelectorAll("form").forEach(form => form.addEventListener("submit", () => {
    if (form.querySelector("[type=file]")) showLoader("Uploading…");
  }));

  if ("IntersectionObserver" in window) {
    const observer=new IntersectionObserver(entries=>{
      entries.forEach(entry=>{if(entry.isIntersecting){entry.target.classList.add("visible");observer.unobserve(entry.target)}})
    },{threshold:.12});
    document.querySelectorAll(".cards article,.memory-card,.store-card").forEach(el=>{el.classList.add("js-reveal");observer.observe(el)});
  }
})();
