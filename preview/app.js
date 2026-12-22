// Only explicit choices change the preference. Shared group links always win.
const links = [...document.querySelectorAll("nav a")];
const home = new URL(".", document.currentScript.src).pathname;
const preference = home === "/" ? "panoweek.groupPath" : "panoweek.preview.groupPath";
for (const link of links) {
  link.addEventListener("click", event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    try {
      if (link.pathname === home) localStorage.removeItem(preference);
      else localStorage.setItem(preference, link.pathname);
    } catch { /* Navigation also works without storage. */ }
  });
}
if (location.pathname === home && !new URLSearchParams(location.search).has("all")) {
  try {
    const saved = localStorage.getItem(preference);
    if (saved !== home && links.some(link => link.pathname === saved)) {
      location.replace(saved);
    }
  } catch { /* Keep the full schedule. */ }
}

const times = [...document.querySelectorAll(".session-time")];
function updateNext() {
  const now = Date.now();
  const next = times.find(time => Date.parse(time.dateTime) > now);
  for (const time of times) {
    time.closest("article").classList.toggle("next", time.dateTime === next?.dateTime);
  }
  document.querySelector("#finished").hidden = !times.length || !!next;
}
updateNext();
setInterval(updateNext, 30000);
window.addEventListener("pageshow", updateNext);
