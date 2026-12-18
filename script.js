/* BUZZER BEATER ARG — noticias automáticas */
"use strict";

const state = { filter: "Todas", query: "", visible: 9, articles: [] };
const newsGrid = document.querySelector("#news-grid");
const emptyState = document.querySelector("#empty-state");
const REFRESH_MS = 15 * 60 * 1000;

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, char =>
    ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char])
  );
}
function formatDate(value) {
  if (!value) return "ACTUALIDAD";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "ACTUALIDAD";
  return new Intl.DateTimeFormat("es-AR", { day:"2-digit", month:"short" }).format(date).toUpperCase();
}
function renderArticles() {
  const filtered = state.articles.filter(article => {
    const categoryMatch = state.filter === "Todas" || article.category === state.filter;
    const haystack = `${article.title} ${article.excerpt} ${article.category} ${article.source}`.toLocaleLowerCase("es");
    return categoryMatch && haystack.includes(state.query.toLocaleLowerCase("es"));
  });
  const visible = filtered.slice(0, state.visible);
  newsGrid.innerHTML = visible.map(article => `
    <article class="news-card">
      <div class="news-image">
        ${article.image
          ? `<img src="${escapeHTML(article.image)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.style.display='none'">`
          : `<div class="image-placeholder" aria-hidden="true">BB<span style="color:#fff">.</span></div>`}
        <span class="category-tag">${escapeHTML(article.category)}</span>
      </div>
      <div class="news-body">
        <div class="news-meta"><span>${escapeHTML(formatDate(article.date))}</span><span>·</span><span>${escapeHTML(article.source || "BÁSQUET")}</span></div>
        <h3>${escapeHTML(article.title)}</h3>
        <p>${escapeHTML(article.excerpt || "Leé la cobertura completa en el sitio de origen.")}</p>
        <a class="read-link" href="${escapeHTML(article.url)}" target="_blank" rel="noopener noreferrer">LEER NOTICIA ORIGINAL <span>↗</span></a>
      </div>
    </article>`).join("");
  emptyState.hidden = visible.length !== 0;
  document.querySelector("#show-more").hidden = visible.length >= filtered.length;
  if (!state.articles.length) {
    emptyState.textContent = "Todavía no se pudieron cargar noticias. Volvé a intentarlo en unos minutos.";
    emptyState.hidden = false;
  } else {
    emptyState.textContent = "No encontramos noticias con esa búsqueda.";
  }
}
async function loadNews() {
  const note = document.querySelector("#news-status");
  try {
    const response = await fetch(`news.json?v=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    state.articles = Array.isArray(data.articles) ? data.articles : [];
    renderArticles();
    if (data.updated_at) {
      const updated = new Date(data.updated_at);
      note.textContent = `ACTUALIZADO ${new Intl.DateTimeFormat("es-AR", {hour:"2-digit", minute:"2-digit", day:"2-digit", month:"short"}).format(updated).toUpperCase()} · ACTUALIZACIÓN AUTOMÁTICA`;
    } else {
      note.textContent = "NOTICIAS AUTOMÁTICAS";
    }
  } catch (error) {
    note.textContent = "NO SE PUDO ACTUALIZAR";
    if (!state.articles.length) renderArticles();
    console.error("No se pudo cargar news.json:", error);
  }
}
function renderGames() {
  document.querySelector("#score-grid").innerHTML = `
    <article class="score-card"><div class="score-date">RESULTADOS</div>
      <div class="score-match"><span class="team-name">NBA / WNBA</span><span class="team-score">—</span></div>
      <span class="score-status">FUENTE DE DATOS PENDIENTE</span></article>`;
}
document.querySelectorAll(".filter-button").forEach(button => {
  button.addEventListener("click", () => {
    state.filter = button.dataset.filter;
    state.visible = 9;
    document.querySelectorAll(".filter-button").forEach(item => item.classList.toggle("active", item === button));
    renderArticles();
  });
});
document.querySelector("#search-input").addEventListener("input", event => {
  state.query = event.target.value.trim();
  state.visible = 99;
  renderArticles();
});
document.querySelector("#show-more").addEventListener("click", () => {
  state.visible += 9;
  renderArticles();
});
const menuToggle = document.querySelector("#menu-toggle");
menuToggle.addEventListener("click", () => {
  const nav = document.querySelector("#main-nav");
  const opened = nav.classList.toggle("open");
  menuToggle.setAttribute("aria-expanded", String(opened));
  menuToggle.textContent = opened ? "×" : "☰";
});
document.querySelectorAll("#main-nav a").forEach(link => link.addEventListener("click", () => {
  document.querySelector("#main-nav").classList.remove("open");
  menuToggle.setAttribute("aria-expanded", "false");
  menuToggle.textContent = "☰";
}));
document.querySelector("#newsletter-form").addEventListener("submit", event => {
  event.preventDefault();
  document.querySelector("#form-message").textContent = "La suscripción todavía no está conectada a un servicio de email.";
  event.target.reset();
});
document.querySelector("#year").textContent = new Date().getFullYear();
document.querySelector("#today-date").textContent =
  new Intl.DateTimeFormat("es-AR", { dateStyle:"full" }).format(new Date()).toUpperCase();

const status = document.createElement("p");
status.id = "news-status";
status.className = "data-note";
status.setAttribute("aria-live", "polite");
status.textContent = "CARGANDO NOTICIAS…";
newsGrid.insertAdjacentElement("afterend", status);
renderGames();
loadNews();
setInterval(loadNews, REFRESH_MS);
