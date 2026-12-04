/* Vinyl Vault — frontend logic
   Talks to the Flask REST API (backend/app.py). */

const API = "/api";
let selectedRating = 0;
let currentGenre = "";
let albums = [];

const $ = (sel) => document.querySelector(sel);
const grid = $("#grid");
const emptyMsg = $("#empty");

/* ---------------- helpers ---------------- */
function starsHTML(rating) {
  return "★".repeat(rating) + "☆".repeat(5 - rating);
}

async function apiFetch(url, options) {
  const res = await fetch(url, options);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      if (data.error) msg = data.error;
    } catch (_) { /* not JSON */ }
    throw new Error(msg);
  }
  return res.json();
}

/* ---------------- albums ---------------- */
async function loadAlbums() {
  const q = $("#search").value.trim();
  const sort = $("#sort").value;
  const params = new URLSearchParams({ sort });
  if (q) params.set("q", q);
  if (currentGenre) params.set("genre", currentGenre);

  albums = await apiFetch(`${API}/albums?${params}`);
  renderAlbums(albums);
}

function renderAlbums(list) {
  grid.innerHTML = list
    .map(
      (a) => `
    <article class="card" data-id="${a.id}">
      <div class="card-rating" title="${a.rating}/5">${starsHTML(a.rating)}</div>
      <div class="card-title"></div>
      <div class="card-artist"></div>
      <div class="card-meta">
        <span>${a.year}</span>
        <span class="genre-badge"></span>
      </div>
      ${a.notes ? `<div class="card-notes"></div>` : ""}
      <div class="card-actions">
        <button class="icon-btn" data-act="rate">★ Rate</button>
        <button class="icon-btn danger" data-act="delete">✕ Remove</button>
      </div>
    </article>`
    )
    .join("");

  // Fill text via textContent to avoid any HTML injection from user data
  list.forEach((a, i) => {
    const card = grid.children[i];
    card.querySelector(".card-title").textContent = a.title;
    card.querySelector(".card-artist").textContent = a.artist;
    card.querySelector(".genre-badge").textContent = a.genre;
    if (a.notes) card.querySelector(".card-notes").textContent = a.notes;
  });

  emptyMsg.classList.toggle("hidden", list.length > 0);
}

grid.addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-act]");
  if (!btn) return;
  const card = btn.closest(".card");
  const id = Number(card.dataset.id);
  const album = albums.find((a) => a.id === id);

  if (btn.dataset.act === "delete") {
    if (!confirm(`Remove "${album.title}" by ${album.artist} from the vault?`)) return;
    await apiFetch(`${API}/albums/${id}`, { method: "DELETE" });
    await loadAlbums();
    await loadStats();
  }

  if (btn.dataset.act === "rate") {
    const v = prompt(`Rate "${album.title}" from 0 to 5:`, album.rating);
    if (v === null) return;
    const rating = Math.max(0, Math.min(5, parseInt(v, 10) || 0));
    await apiFetch(`${API}/albums/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rating }),
    });
    await loadAlbums();
    await loadStats();
  }
});

/* ---------------- stats ---------------- */
async function loadStats() {
  const s = await apiFetch(`${API}/stats`);
  $("#stat-total").textContent = s.total_albums;
  $("#stat-avg").textContent = s.average_rating;

  renderBars($("#stat-decades"), s.by_decade, (d) => `${d.decade}s`, d => d.count);
  renderBars($("#stat-genres"), s.by_genre, (g) => g.genre, g => g.count);
}

function renderBars(container, items, labelFn, valueFn) {
  if (!items.length) {
    container.innerHTML = '<div class="bar-row"><span style="color:var(--muted)">no data yet</span></div>';
    return;
  }
  const max = Math.max(...items.map(valueFn), 1);
  container.innerHTML = items
    .map((item) => {
      const pct = Math.round((valueFn(item) / max) * 100);
      return `
        <div class="bar-row">
          <span></span>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
          <span class="bar-num">${valueFn(item)}</span>
        </div>`;
    })
    .join("");
  [...container.querySelectorAll(".bar-row span")].forEach((span, i) => {
    span.textContent = labelFn(items[i]);
  });
}

/* ---------------- genre chips ---------------- */
async function loadGenreChips() {
  const all = await apiFetch(`${API}/albums`);
  const genres = [...new Set(all.map((a) => a.genre))].sort();

  const chipsEl = $("#genre-chips");
  chipsEl.innerHTML = '<button class="chip active" data-genre="">All</button>';
  genres.forEach((g) => {
    const btn = document.createElement("button");
    btn.className = "chip";
    btn.dataset.genre = g;
    btn.textContent = g;
    chipsEl.appendChild(btn);
  });
}

$("#genre-chips").addEventListener("click", (e) => {
  const chip = e.target.closest(".chip");
  if (!chip) return;
  currentGenre = chip.dataset.genre;
  [...$("#genre-chips").children].forEach((c) =>
    c.classList.toggle("active", c === chip)
  );
  loadAlbums();
});

/* ---------------- modal (add record) ---------------- */
const modal = $("#modal");

function openModal() {
  $("#modal-title").textContent = "Add a record";
  $("#album-form").reset();
  selectedRating = 0;
  updateStars();
  modal.classList.remove("hidden");
  modal.querySelector("input[name=title]").focus();
}

function closeModal() {
  modal.classList.add("hidden");
}

$("#open-add").addEventListener("click", openModal);
$("#cancel").addEventListener("click", closeModal);
modal.addEventListener("click", (e) => {
  if (e.target === modal) closeModal();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closeModal();
});

const starsEl = $("#stars");
function updateStars() {
  [...starsEl.children].forEach((b) =>
    b.classList.toggle("on", Number(b.dataset.v) <= selectedRating)
  );
}
starsEl.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  selectedRating = Number(b.dataset.v);
  updateStars();
});

$("#album-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = {
    title: fd.get("title"),
    artist: fd.get("artist"),
    year: Number(fd.get("year")),
    genre: fd.get("genre") || "Unknown",
    rating: selectedRating,
    notes: fd.get("notes") || "",
  };
  try {
    await apiFetch(`${API}/albums`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    closeModal();
    await loadAlbums();
    await loadStats();
    await loadGenreChips();
  } catch (err) {
    alert(`Could not save: ${err.message}`);
  }
});

/* ---------------- search & sort ---------------- */
let debounceTimer;
$("#search").addEventListener("input", () => {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(loadAlbums, 250);
});
$("#sort").addEventListener("change", loadAlbums);

/* ---------------- boot ---------------- */
(async function init() {
  try {
    await Promise.all([loadAlbums(), loadStats(), loadGenreChips()]);
  } catch (err) {
    emptyMsg.textContent = `Cannot reach the API: ${err.message}. Is the backend running?`;
    emptyMsg.classList.remove("hidden");
  }
})();
