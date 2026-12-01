/**
 * AI Music Admin Panel — app.js
 * Plain vanilla JS, no frameworks, no build tools.
 * All API calls go through the central `api()` helper.
 */

"use strict";

/* ══════════════════════════════════════════════════════════
   CONSTANTS & STATE
══════════════════════════════════════════════════════════ */
const TOKEN_KEY = "admin_token";

const state = {
  token: null,
  adminUser: null,
  currentSection: "songs",

  // Songs list
  songs: [],
  songsTotal: 0,
  songsPage: 1,
  songsLimit: 10,
  songsQuery: "",
  songsCategoryFilter: "",

  // All categories (cached for checkboxes & filter dropdown)
  categories: [],
  categoriesQuery: "",

  // Audio player
  currentBlobUrl: null,
  currentSongId: null,
};


/* ══════════════════════════════════════════════════════════
   DOM HELPERS
══════════════════════════════════════════════════════════ */

/**
 * Escape a string for safe textContent insertion (XSS prevention).
 * Using textContent is already safe, but this helper makes intent explicit.
 */
function esc(str) {
  if (str == null) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/** Set textContent safely. */
function setText(el, text) {
  if (!el) return;
  el.textContent = text ?? "";
}

/** Show/hide elements by toggling .hidden class. */
function show(el) { el && el.classList.remove("hidden"); }
function hide(el) { el && el.classList.add("hidden"); }

/** Format seconds as mm:ss. */
function formatDuration(sec) {
  if (sec == null || sec < 0) return "—";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

/** Format ISO date string as a readable date. */
function formatDate(isoStr) {
  if (!isoStr) return "—";
  const d = new Date(isoStr);
  return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}


/* ══════════════════════════════════════════════════════════
   TOAST NOTIFICATIONS
══════════════════════════════════════════════════════════ */
const toastContainer = document.getElementById("toast-container");

/**
 * Show a toast message.
 * @param {string} message
 * @param {"success"|"error"|"info"} type
 * @param {number} duration  ms
 */
function toast(message, type = "info", duration = 3500) {
  const icons = { success: "✅", error: "❌", info: "ℹ️" };
  const el = document.createElement("div");
  el.className = `toast toast-${type}`;
  el.innerHTML = `<span class="toast-icon">${icons[type] ?? "ℹ️"}</span>
                  <span>${esc(message)}</span>`;
  toastContainer.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transition = "opacity .3s";
    setTimeout(() => el.remove(), 350);
  }, duration);
}


/* ══════════════════════════════════════════════════════════
   CONFIRM MODAL
══════════════════════════════════════════════════════════ */
const confirmModal    = document.getElementById("confirm-modal");
const confirmTitle    = document.getElementById("confirm-title");
const confirmBody     = document.getElementById("confirm-body");
const confirmOkBtn    = document.getElementById("confirm-ok");

/**
 * Show a confirmation dialog, returns a Promise<boolean>.
 */
function confirm(titleText, bodyText, okLabel = "Delete") {
  return new Promise((resolve) => {
    setText(confirmTitle, titleText);
    setText(confirmBody, bodyText);
    setText(confirmOkBtn, okLabel);

    openModal("confirm-modal");

    const onOk = () => { cleanup(); resolve(true); };
    const onCancel = () => { cleanup(); resolve(false); };

    confirmOkBtn.addEventListener("click", onOk, { once: true });
    // Close buttons / backdrop will call closeModal which removes hidden class;
    // we detect that via our close listeners set up in initModals.
    // For safety, also listen on the Cancel button.
    confirmModal.querySelectorAll("[data-close]").forEach(btn => {
      btn.addEventListener("click", onCancel, { once: true });
    });

    function cleanup() {
      closeModal("confirm-modal");
    }
  });
}


/* ══════════════════════════════════════════════════════════
   CENTRAL API HELPER
══════════════════════════════════════════════════════════ */

/**
 * Central fetch wrapper.
 * - Attaches Authorization header automatically.
 * - On 401 anywhere, logs out and shows login screen.
 * - On 204, returns null.
 * - On error, throws an Error with the backend detail message.
 *
 * @param {string} path   - Relative URL e.g. "/auth/me"
 * @param {RequestInit} options
 * @returns {Promise<any>}
 */
async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };

  // Attach token if we have one (and body is not FormData — that sets its own Content-Type)
  if (state.token) {
    headers["Authorization"] = `Bearer ${state.token}`;
  }

  // For JSON bodies (not FormData), set Content-Type
  if (options.body && !(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }

  let res;
  try {
    res = await fetch(path, { ...options, headers });
  } catch (err) {
    throw new Error("Network error — is the server running?");
  }

  // Auto logout on 401
  if (res.status === 401) {
    logout(true);
    throw new Error("Session expired — please log in again.");
  }

  // 204 No Content — no body to parse
  if (res.status === 204) return null;

  // Attempt JSON parse
  let data;
  try {
    data = await res.json();
  } catch {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return null;
  }

  if (!res.ok) {
    // FastAPI returns {"detail": "..."} or {"detail": [{...}]}
    const detail = data?.detail;
    if (Array.isArray(detail)) {
      throw new Error(detail.map(d => d.msg || JSON.stringify(d)).join("; "));
    }
    throw new Error(typeof detail === "string" ? detail : `HTTP ${res.status}`);
  }

  return data;
}


/* ══════════════════════════════════════════════════════════
   AUTH
══════════════════════════════════════════════════════════ */
const loginScreen  = document.getElementById("login-screen");
const appShell     = document.getElementById("app-shell");
const loginForm    = document.getElementById("login-form");
const loginError   = document.getElementById("login-error");
const loginBtn     = document.getElementById("login-btn");
const logoutBtn    = document.getElementById("logout-btn");

/** Show login screen, hide app. */
function showLogin() {
  show(loginScreen);
  hide(appShell);
}

/** Show app, hide login. */
function showApp() {
  hide(loginScreen);
  show(appShell);
}

/** Clear token and go back to login. */
function logout(silent = false) {
  state.token = null;
  state.adminUser = null;
  localStorage.removeItem(TOKEN_KEY);
  stopPlayer();
  showLogin();
  if (!silent) toast("Logged out successfully.", "info");
}

/** Verify token with /auth/me; returns user or null. */
async function verifyToken(token) {
  try {
    const tmpToken = state.token;
    state.token = token;                 // temporarily set for api()
    const user = await api("/auth/me");
    if (user.role !== "admin") {
      state.token = tmpToken;
      return null;
    }
    return user;
  } catch {
    state.token = null;
    return null;
  }
}

/** On page load: check localStorage token. */
async function initAuth() {
  const saved = localStorage.getItem(TOKEN_KEY);
  if (saved) {
    const user = await verifyToken(saved);
    if (user) {
      state.token = saved;
      state.adminUser = user;
      enterApp();
      return;
    }
  }
  showLogin();
}

/** Enter the main app after successful auth. */
function enterApp() {
  showApp();
  setText(document.getElementById("sidebar-admin-name"), state.adminUser?.full_name || state.adminUser?.email || "Admin");
  loadCategories().then(() => {
    navigateTo("songs");
  });
}

/* Login form submit */
async function handleLogin(e) {
  if (e) e.preventDefault();
  hide(loginError);

  const emailInput = document.getElementById("login-email");
  const pwdInput   = document.getElementById("login-password");
  const email    = emailInput.value.trim();
  const password = pwdInput.value;

  if (!email) {
    showLoginError("Please enter your email address.");
    emailInput.focus();
    return;
  }
  if (!password) {
    showLoginError("Please enter your password.");
    pwdInput.focus();
    return;
  }

  loginBtn.disabled = true;
  loginBtn.textContent = "Signing in…";

  try {
    // OAuth2PasswordRequestForm expects application/x-www-form-urlencoded
    const body = new URLSearchParams({ username: email, password });
    const tokenData = await fetch("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body,
    });

    if (tokenData.status === 401) {
      showLoginError("Invalid email or password.");
      return;
    }
    if (tokenData.status === 403) {
      showLoginError("Account is blocked. Contact support.");
      return;
    }
    if (!tokenData.ok) {
      const j = await tokenData.json().catch(() => ({}));
      const msg = typeof j?.detail === "string" ? j.detail : (j?.detail?.[0]?.msg || "Login failed.");
      showLoginError(msg);
      return;
    }

    const { access_token } = await tokenData.json();
    state.token = access_token;

    // Verify role
    const user = await api("/auth/me");
    if (user.role !== "admin") {
      showLoginError("Admin access only.");
      state.token = null;
      return;
    }

    state.adminUser = user;
    localStorage.setItem(TOKEN_KEY, access_token);
    loginForm.reset();
    enterApp();
  } catch (err) {
    showLoginError(err.message || "Login failed.");
  } finally {
    loginBtn.disabled = false;
    loginBtn.textContent = "Sign In";
  }
}

loginForm.addEventListener("submit", handleLogin);
loginBtn.addEventListener("click", handleLogin);
document.getElementById("login-password").addEventListener("keydown", (e) => {
  if (e.key === "Enter") handleLogin(e);
});
document.getElementById("login-email").addEventListener("keydown", (e) => {
  if (e.key === "Enter") handleLogin(e);
});

function showLoginError(msg) {
  loginError.textContent = msg;
  show(loginError);
}

logoutBtn.addEventListener("click", () => logout());


/* ══════════════════════════════════════════════════════════
   NAVIGATION
══════════════════════════════════════════════════════════ */

/** Switch between "songs", "categories", and "admins" sections. */
function navigateTo(section) {
  state.currentSection = section;

  // Update nav links
  document.querySelectorAll(".sidebar-nav a").forEach(a => {
    a.classList.toggle("active", a.dataset.section === section);
  });

  // Show/hide sections
  const songsSection  = document.getElementById("section-songs");
  const catsSection   = document.getElementById("section-categories");
  const adminsSection = document.getElementById("section-admins");

  if (section === "songs") {
    show(songsSection);
    hide(catsSection);
    hide(adminsSection);
    loadSongs();
  } else if (section === "categories") {
    hide(songsSection);
    show(catsSection);
    hide(adminsSection);
    loadCategoriesSection();
  } else if (section === "admins") {
    hide(songsSection);
    hide(catsSection);
    show(adminsSection);
    loadAdminsSection();
  }

  // Close mobile sidebar
  closeMobileSidebar();
}

document.querySelectorAll(".sidebar-nav a").forEach(link => {
  link.addEventListener("click", (e) => {
    e.preventDefault();
    navigateTo(link.dataset.section);
  });
});

/* Mobile sidebar toggle */
const sidebarEl      = document.getElementById("sidebar");
const sidebarOverlay = document.getElementById("sidebar-overlay");
const sidebarToggle  = document.getElementById("sidebar-toggle");

sidebarToggle.addEventListener("click", () => {
  sidebarEl.classList.toggle("open");
  sidebarOverlay.classList.toggle("show");
});
sidebarOverlay.addEventListener("click", closeMobileSidebar);

function closeMobileSidebar() {
  sidebarEl.classList.remove("open");
  sidebarOverlay.classList.remove("show");
}


/* ══════════════════════════════════════════════════════════
   MODALS
══════════════════════════════════════════════════════════ */

function openModal(id) {
  const el = document.getElementById(id);
  if (el) show(el);
}
function closeModal(id) {
  const el = document.getElementById(id);
  if (el) hide(el);
}

/** Wire up all [data-close] buttons and backdrop click to close modals. */
function initModals() {
  document.querySelectorAll("[data-close]").forEach(btn => {
    btn.addEventListener("click", () => closeModal(btn.dataset.close));
  });
  document.querySelectorAll(".modal-backdrop").forEach(backdrop => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) closeModal(backdrop.id);
    });
  });
}
initModals();


/* ══════════════════════════════════════════════════════════
   CATEGORIES — cache & helper
══════════════════════════════════════════════════════════ */

/** Load categories into state.categories and populate the filter dropdown. */
async function loadCategories() {
  try {
    state.categories = await api("/songs/categories");
    populateCatFilter();
  } catch (err) {
    console.error("Failed to load categories:", err);
  }
}

/** Populate the category filter <select> in the songs toolbar. */
function populateCatFilter() {
  const sel = document.getElementById("cat-filter");
  // Keep the first "All Categories" option
  sel.innerHTML = `<option value="">All Categories</option>`;
  state.categories.forEach(cat => {
    const opt = document.createElement("option");
    opt.value = cat.slug;
    opt.textContent = cat.name;
    sel.appendChild(opt);
  });
}

/** Build category checkbox list HTML string for the song modal. */
function buildCategoryCheckboxes(selectedIds = []) {
  const container = document.getElementById("sm-categories");
  container.innerHTML = "";

  if (!state.categories.length) {
    container.innerHTML = `<span class="badge badge-muted">No categories — add some first.</span>`;
    return;
  }

  state.categories.forEach(cat => {
    const label = document.createElement("label");
    const cb    = document.createElement("input");
    cb.type    = "checkbox";
    cb.value   = cat.id;
    cb.checked = selectedIds.includes(cat.id);
    label.appendChild(cb);
    label.appendChild(document.createTextNode(" " + cat.name));
    container.appendChild(label);
  });
}


/* ══════════════════════════════════════════════════════════
   SONGS SECTION
══════════════════════════════════════════════════════════ */
const songsTableWrap  = document.getElementById("songs-table-wrap");
const songsPageInfo   = document.getElementById("songs-pagination-info");
const songsPrevBtn    = document.getElementById("songs-prev");
const songsNextBtn    = document.getElementById("songs-next");
const songSearchInput = document.getElementById("song-search");
const catFilterSel    = document.getElementById("cat-filter");

/** Fetch songs from API and render the table. */
async function loadSongs() {
  songsTableWrap.innerHTML = `<div class="spinner-wrap"><div class="spinner"></div></div>`;

  const params = new URLSearchParams({
    page:  state.songsPage,
    limit: state.songsLimit,
  });
  if (state.songsQuery)          params.set("q", state.songsQuery);
  if (state.songsCategoryFilter) params.set("category", state.songsCategoryFilter);

  try {
    const data = await api(`/songs?${params}`);
    state.songs      = data.items;
    state.songsTotal = data.total;
    renderSongsTable();
    renderSongsPagination();
  } catch (err) {
    songsTableWrap.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">⚠️</div>
        <p>${esc(err.message)}</p>
      </div>`;
  }
}

/** Render songs into <table>. */
function renderSongsTable() {
  if (!state.songs.length) {
    songsTableWrap.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">🎵</div>
        <p>No songs found. Try a different search or add one!</p>
      </div>`;
    return;
  }

  const rows = state.songs.map(song => {
    // Category badges
    const catBadges = song.categories.length
      ? song.categories.map(c => `<span class="badge">${esc(c.name)}</span>`).join(" ")
      : `<span class="badge badge-muted">—</span>`;

    const ytLink = song.youtube_url
      ? `<a href="${esc(song.youtube_url)}" target="_blank" rel="noopener noreferrer" class="badge-yt" title="Watch on YouTube">▶ YouTube</a>`
      : `<span class="badge badge-muted">—</span>`;

    const coverHtml = song.cover_url
      ? `<img src="${esc(song.cover_url)}" alt="${esc(song.title)}" class="cover-thumb" loading="lazy" />`
      : `<div class="cover-placeholder" aria-hidden="true">🎵</div>`;

    return `<tr>
      <td>${coverHtml}</td>
      <td>${esc(song.title)}</td>
      <td>${esc(song.artist)}</td>
      <td>${catBadges}</td>
      <td>${ytLink}</td>
      <td>${formatDuration(song.duration_sec)}</td>
      <td>${song.play_count.toLocaleString()}</td>
      <td>${formatDate(song.created_at)}</td>
      <td class="actions-cell">
        <button class="btn btn-ghost btn-icon" title="Play" data-action="play" data-id="${song.id}" data-title="${esc(song.title)}" data-artist="${esc(song.artist)}" data-cover="${esc(song.cover_url || "")}">▶</button>
        <button class="btn btn-ghost btn-icon" title="Edit" data-action="edit" data-id="${song.id}">✏️</button>
        <button class="btn btn-danger btn-icon" title="Delete" data-action="delete" data-id="${song.id}" data-title="${esc(song.title)}">🗑</button>
      </td>
    </tr>`;
  }).join("");

  songsTableWrap.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Cover</th>
          <th>Title</th>
          <th>Artist</th>
          <th>Categories</th>
          <th>YouTube</th>
          <th>Duration</th>
          <th>Plays</th>
          <th>Added</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>`;

  // Wire action buttons
  songsTableWrap.querySelectorAll("[data-action]").forEach(btn => {
    btn.addEventListener("click", handleSongAction);
  });
}

/** Handle play / edit / delete actions from the table. */
async function handleSongAction(e) {
  const btn    = e.currentTarget;
  const action = btn.dataset.action;
  const id     = parseInt(btn.dataset.id, 10);

  if (action === "play") {
    playPreview(id, btn.dataset.title, btn.dataset.artist, btn.dataset.cover || null);
  } else if (action === "edit") {
    openEditSongModal(id);
  } else if (action === "delete") {
    const title = btn.dataset.title;
    const ok = await confirm("Delete Song", `Delete "${title}"? This cannot be undone.`);
    if (ok) {
      try {
        await api(`/admin/songs/${id}`, { method: "DELETE" });
        toast("Song deleted.", "success");
        await loadSongs();
      } catch (err) {
        toast(err.message, "error");
      }
    }
  }
}

/** Update pagination controls. */
function renderSongsPagination() {
  const totalPages = Math.ceil(state.songsTotal / state.songsLimit) || 1;
  const start = Math.min((state.songsPage - 1) * state.songsLimit + 1, state.songsTotal);
  const end   = Math.min(state.songsPage * state.songsLimit, state.songsTotal);

  setText(songsPageInfo,
    state.songsTotal
      ? `${start}–${end} of ${state.songsTotal} songs  (page ${state.songsPage} / ${totalPages})`
      : "No songs"
  );

  songsPrevBtn.disabled = state.songsPage <= 1;
  songsNextBtn.disabled = state.songsPage >= totalPages;
}

songsPrevBtn.addEventListener("click", () => {
  if (state.songsPage > 1) { state.songsPage--; loadSongs(); }
});
songsNextBtn.addEventListener("click", () => {
  const totalPages = Math.ceil(state.songsTotal / state.songsLimit) || 1;
  if (state.songsPage < totalPages) { state.songsPage++; loadSongs(); }
});

/* Search */
function triggerSearch() {
  state.songsQuery          = songSearchInput.value.trim();
  state.songsCategoryFilter = catFilterSel.value;
  state.songsPage           = 1;
  loadSongs();
}

document.getElementById("song-search-btn").addEventListener("click", triggerSearch);
songSearchInput.addEventListener("keydown", e => { if (e.key === "Enter") triggerSearch(); });
catFilterSel.addEventListener("change", triggerSearch);


/* ══════════════════════════════════════════════════════════
   SONG MODAL — Add & Edit
══════════════════════════════════════════════════════════ */
const songModal       = document.getElementById("song-modal");
const songModalTitle  = document.getElementById("song-modal-title");
const songModalIdInp  = document.getElementById("song-modal-id");
const songForm        = document.getElementById("song-form");
const smTitle         = document.getElementById("sm-title");
const smArtist        = document.getElementById("sm-artist");
const smAiModel       = document.getElementById("sm-ai-model");
const smYoutubeUrl    = document.getElementById("sm-youtube-url");
const smFile          = document.getElementById("sm-file");
const smFileGroup     = document.getElementById("sm-file-group");
const smFileError     = document.getElementById("sm-file-error");
const smCoverAddGroup = document.getElementById("sm-cover-add-group");
const smCoverInp      = document.getElementById("sm-cover");
const smCoverAddPrevWrap = document.getElementById("sm-cover-add-preview-wrap");
const smCoverAddPrev  = document.getElementById("sm-cover-add-preview");
const smCoverAddClear = document.getElementById("sm-cover-add-clear");
const smCoverEditGroup = document.getElementById("sm-cover-edit-group");
const smCoverEditPrevWrap = document.getElementById("sm-cover-edit-preview-wrap");
const smCoverEditInp  = document.getElementById("sm-cover-edit-input");
const smCoverRemoveBtn = document.getElementById("sm-cover-remove-btn");
const smActiveGroup   = document.getElementById("sm-active-group");
const smActive        = document.getElementById("sm-active");
const smActiveLabel   = document.getElementById("sm-active-label");
const smProgressWrap  = document.getElementById("sm-progress-wrap");
const smProgressBar   = document.getElementById("sm-progress-bar");
const smProgressLabel = document.getElementById("sm-progress-label");
const smError         = document.getElementById("sm-error");
const songModalSubmit = document.getElementById("song-modal-submit");

const ALLOWED_EXTS   = [".mp3", ".mp4", ".m4a"];
const MAX_FILE_BYTES = 50 * 1024 * 1024; // 50 MB
const ALLOWED_COVER_EXTS = [".jpg", ".jpeg", ".png", ".webp"];
const MAX_COVER_BYTES = 5 * 1024 * 1024; // 5 MB
let addCoverPreviewUrl = null;

function revokeAddCoverPreview() {
  if (addCoverPreviewUrl) {
    URL.revokeObjectURL(addCoverPreviewUrl);
    addCoverPreviewUrl = null;
  }
  smCoverAddPrev.src = "";
  hide(smCoverAddPrevWrap);
}

function validateCoverFile(file) {
  const dot = file.name.lastIndexOf(".");
  const ext = dot >= 0 ? file.name.substring(dot).toLowerCase() : "";
  if (!ALLOWED_COVER_EXTS.includes(ext)) {
    return "Invalid cover image type. Allowed: .jpg, .jpeg, .png, .webp";
  }
  if (file.size > MAX_COVER_BYTES) {
    return "Cover image exceeds 5 MB limit.";
  }
  return null;
}

function renderEditCoverPreview(coverUrl, title = "") {
  if (coverUrl) {
    smCoverEditPrevWrap.innerHTML = `<img src="${esc(coverUrl)}" alt="${esc(title)}" class="cover-preview-img" />`;
    show(smCoverRemoveBtn);
  } else {
    smCoverEditPrevWrap.innerHTML = `<div class="cover-preview-placeholder" aria-hidden="true">🎵</div>`;
    hide(smCoverRemoveBtn);
  }
}

/** Open "Add Song" modal. */
function openAddSongModal() {
  songForm.reset();
  songModalIdInp.value = "";
  smYoutubeUrl.value = "";
  revokeAddCoverPreview();
  setText(songModalTitle, "Add Song");
  hide(smActiveGroup);
  show(smFileGroup);
  show(smCoverAddGroup);
  hide(smCoverEditGroup);
  hide(smError);
  hide(smFileError);
  hide(smProgressWrap);
  smProgressBar.style.width = "0%";

  buildCategoryCheckboxes([]);
  songModalSubmit.textContent = "Upload";
  openModal("song-modal");
  smTitle.focus();
}

/** Open "Edit Song" modal, pre-fill from API. */
async function openEditSongModal(songId) {
  songForm.reset();
  revokeAddCoverPreview();
  songModalIdInp.value = songId;
  setText(songModalTitle, "Edit Song");
  hide(smFileGroup);    // no file re-upload in edit mode
  hide(smCoverAddGroup);
  show(smCoverEditGroup);
  show(smActiveGroup);
  hide(smError);
  hide(smFileError);
  hide(smProgressWrap);

  songModalSubmit.textContent = "Save";
  songModalSubmit.disabled = true;

  openModal("song-modal");

  try {
    // Find song in already-loaded list first, else fetch it
    let song = state.songs.find(s => s.id === songId);
    if (!song) song = await api(`/songs/${songId}`);

    smTitle.value   = song.title;
    smArtist.value  = song.artist;
    smAiModel.value = song.ai_model_used ?? "";
    smYoutubeUrl.value = song.youtube_url ?? "";
    smActive.checked = song.is_active !== false;
    setText(smActiveLabel, smActive.checked ? "Active" : "Inactive");
    renderEditCoverPreview(song.cover_url, song.title);

    buildCategoryCheckboxes(song.categories.map(c => c.id));
  } catch (err) {
    toast("Failed to load song details: " + err.message, "error");
    closeModal("song-modal");
  } finally {
    songModalSubmit.disabled = false;
  }
}

/* Active toggle label */
smActive.addEventListener("change", () => {
  setText(smActiveLabel, smActive.checked ? "Active" : "Inactive");
});

/* File validation on selection */
smFile.addEventListener("change", () => {
  hide(smFileError);
  const file = smFile.files[0];
  if (!file) return;

  const ext = file.name.substring(file.name.lastIndexOf(".")).toLowerCase();
  if (!ALLOWED_EXTS.includes(ext)) {
    smFileError.textContent = `Invalid file type. Allowed: ${ALLOWED_EXTS.join(", ")}`;
    show(smFileError);
    smFile.value = "";
    return;
  }
  if (file.size > MAX_FILE_BYTES) {
    smFileError.textContent = "File exceeds 50 MB limit.";
    show(smFileError);
    smFile.value = "";
  }
});

/* Add-mode cover image selection & clear */
smCoverInp.addEventListener("change", () => {
  revokeAddCoverPreview();
  const file = smCoverInp.files[0];
  if (!file) return;

  const err = validateCoverFile(file);
  if (err) {
    toast(err, "error");
    smCoverInp.value = "";
    return;
  }
  addCoverPreviewUrl = URL.createObjectURL(file);
  smCoverAddPrev.src = addCoverPreviewUrl;
  show(smCoverAddPrevWrap);
});

smCoverAddClear.addEventListener("click", () => {
  smCoverInp.value = "";
  revokeAddCoverPreview();
});

/* Edit-mode cover replace */
smCoverEditInp.addEventListener("change", async () => {
  const file = smCoverEditInp.files[0];
  if (!file) return;

  const err = validateCoverFile(file);
  if (err) {
    toast(err, "error");
    smCoverEditInp.value = "";
    return;
  }

  const songId = parseInt(songModalIdInp.value, 10);
  if (!songId) return;

  const fd = new FormData();
  fd.append("cover", file);

  try {
    const updated = await api(`/admin/songs/${songId}/cover`, {
      method: "PUT",
      body: fd,
    });
    renderEditCoverPreview(updated.cover_url, updated.title);
    toast("Cover image updated.", "success");
    await loadSongs();
  } catch (e) {
    toast(e.message, "error");
  } finally {
    smCoverEditInp.value = "";
  }
});

/* Edit-mode cover remove */
smCoverRemoveBtn.addEventListener("click", async () => {
  const songId = parseInt(songModalIdInp.value, 10);
  if (!songId) return;

  const ok = await confirm("Remove Cover", "Remove the cover image from this song?", "Remove");
  if (!ok) return;

  try {
    await api(`/admin/songs/${songId}/cover`, { method: "DELETE" });
    renderEditCoverPreview(null);
    toast("Cover image removed.", "success");
    await loadSongs();
  } catch (e) {
    toast(e.message, "error");
  }
});

/* Add song button */
document.getElementById("add-song-btn").addEventListener("click", openAddSongModal);

/* Modal submit */
songModalSubmit.addEventListener("click", async () => {
  hide(smError);
  const editId = songModalIdInp.value ? parseInt(songModalIdInp.value, 10) : null;

  if (editId) {
    await submitEditSong(editId);
  } else {
    await submitAddSong();
  }
});

/** Submit Add Song via XHR (for progress). */
function submitAddSong() {
  return new Promise((resolve) => {
    const title = smTitle.value.trim();
    if (!title) { showSongError("Title is required."); resolve(); return; }

    const file = smFile.files[0];
    if (!file) { showSongError("Please select an audio file."); resolve(); return; }

    // Client-side checks (belt & suspenders)
    const ext = file.name.substring(file.name.lastIndexOf(".")).toLowerCase();
    if (!ALLOWED_EXTS.includes(ext)) { showSongError("Invalid file type."); resolve(); return; }
    if (file.size > MAX_FILE_BYTES)  { showSongError("File is too large (max 50 MB)."); resolve(); return; }

    const formData = new FormData();
    formData.append("title",  title);
    formData.append("artist", smArtist.value.trim() || "AI Generated");
    if (smAiModel.value.trim()) formData.append("ai_model_used", smAiModel.value.trim());
    if (smYoutubeUrl.value.trim()) formData.append("youtube_url", smYoutubeUrl.value.trim());

    // Collect selected category IDs → comma-separated string
    const catIds = Array.from(
      document.querySelectorAll("#sm-categories input[type=checkbox]:checked")
    ).map(cb => cb.value).join(",");
    if (catIds) formData.append("category_ids", catIds);

    formData.append("file", file);

    const coverFile = smCoverInp.files[0];
    if (coverFile) {
      const coverErr = validateCoverFile(coverFile);
      if (coverErr) {
        toast(coverErr, "error");
        showSongError(coverErr);
        resolve();
        return;
      }
      formData.append("cover", coverFile);
    }

    // Use XMLHttpRequest for upload progress
    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/admin/songs");
    xhr.setRequestHeader("Authorization", `Bearer ${state.token}`);

    show(smProgressWrap);
    songModalSubmit.disabled = true;

    xhr.upload.addEventListener("progress", (ev) => {
      if (ev.lengthComputable) {
        const pct = Math.round((ev.loaded / ev.total) * 100);
        smProgressBar.style.width = pct + "%";
        setText(smProgressLabel, `${pct}%`);
      }
    });

    xhr.addEventListener("load", () => {
      songModalSubmit.disabled = false;
      if (xhr.status === 201) {
        closeModal("song-modal");
        toast("Song uploaded successfully!", "success");
        state.songsPage = 1;
        loadSongs();
      } else if (xhr.status === 401) {
        logout(true);
        toast("Session expired.", "error");
      } else {
        let detail = `HTTP ${xhr.status}`;
        try {
          const j = JSON.parse(xhr.responseText);
          detail = Array.isArray(j.detail)
            ? j.detail.map(d => d.msg).join("; ")
            : (j.detail || detail);
        } catch { /* ignore */ }
        showSongError(detail);
        hide(smProgressWrap);
      }
      resolve();
    });

    xhr.addEventListener("error", () => {
      songModalSubmit.disabled = false;
      showSongError("Network error during upload.");
      hide(smProgressWrap);
      resolve();
    });

    xhr.send(formData);
  });
}

/** Submit Edit Song via JSON PUT. */
async function submitEditSong(songId) {
  const title = smTitle.value.trim();
  if (!title) { showSongError("Title is required."); return; }

  const catIds = Array.from(
    document.querySelectorAll("#sm-categories input[type=checkbox]:checked")
  ).map(cb => parseInt(cb.value, 10));

  const payload = {
    title,
    artist:    smArtist.value.trim() || "AI Generated",
    is_active: smActive.checked,
    category_ids: catIds,
    youtube_url: smYoutubeUrl.value.trim() || null,
  };
  if (smAiModel.value.trim()) payload.ai_model_used = smAiModel.value.trim();

  songModalSubmit.disabled = true;
  try {
    await api(`/admin/songs/${songId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
    closeModal("song-modal");
    toast("Song updated.", "success");
    await loadSongs();
  } catch (err) {
    showSongError(err.message);
  } finally {
    songModalSubmit.disabled = false;
  }
}

function showSongError(msg) {
  smError.textContent = msg;
  show(smError);
}


/* ══════════════════════════════════════════════════════════
   AUDIO PLAYER (blob approach for auth'd stream)
══════════════════════════════════════════════════════════ */
const playerBar     = document.getElementById("audio-player-bar");
const playerCoverWrap = document.getElementById("player-cover-wrap");
const playerTitle   = document.getElementById("player-title");
const playerArtist  = document.getElementById("player-artist");
const playerAudio   = document.getElementById("player-audio");
const playerLoading = document.getElementById("player-loading");
const playerClose   = document.getElementById("player-close");

/** Revoke the previous blob URL and clear player. */
function stopPlayer() {
  if (state.currentBlobUrl) {
    URL.revokeObjectURL(state.currentBlobUrl);
    state.currentBlobUrl = null;
  }
  playerAudio.src = "";
  state.currentSongId = null;
  playerCoverWrap.innerHTML = "";
  hide(playerBar);
}

/** Fetch audio with auth header, convert to blob, play. */
async function playPreview(songId, title, artist, coverUrl = null) {
  // If same song, just show/play
  if (state.currentSongId === songId && state.currentBlobUrl) {
    playerAudio.play();
    return;
  }

  // Revoke old blob
  if (state.currentBlobUrl) {
    URL.revokeObjectURL(state.currentBlobUrl);
    state.currentBlobUrl = null;
  }

  // Show player bar with loading state
  playerCoverWrap.innerHTML = coverUrl
    ? `<img src="${esc(coverUrl)}" alt="${esc(title || "")}" class="player-cover" />`
    : `<div class="player-cover-placeholder" aria-hidden="true">🎵</div>`;
  setText(playerTitle, title || "Loading…");
  setText(playerArtist, artist || "");
  playerAudio.src = "";
  show(playerLoading);
  show(playerBar);

  try {
    const res = await fetch(`/songs/${songId}/stream`, {
      headers: { Authorization: `Bearer ${state.token}` },
    });

    if (res.status === 401) { logout(true); return; }
    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    const blob = await res.blob();
    const url  = URL.createObjectURL(blob);

    state.currentBlobUrl = url;
    state.currentSongId  = songId;

    playerAudio.src = url;
    playerAudio.play().catch(() => {/* autoplay policy — user will press play */});
  } catch (err) {
    toast("Could not load audio: " + err.message, "error");
    stopPlayer();
  } finally {
    hide(playerLoading);
  }
}

playerClose.addEventListener("click", () => { playerAudio.pause(); stopPlayer(); });


/* ══════════════════════════════════════════════════════════
   CATEGORIES SECTION
══════════════════════════════════════════════════════════ */
const categoriesWrap = document.getElementById("categories-wrap");

/** Load categories and render the management table. */
async function loadCategoriesSection() {
  categoriesWrap.innerHTML = `<div class="spinner-wrap"><div class="spinner"></div></div>`;
  try {
    await loadCategories(); // refreshes state.categories
    renderCategoriesTable();
  } catch (err) {
    categoriesWrap.innerHTML = `<div class="empty-state"><div class="empty-icon">⚠️</div><p>${esc(err.message)}</p></div>`;
  }
}

/** Render the categories table. */
function renderCategoriesTable() {
  const q = (state.categoriesQuery || "").trim().toLowerCase();
  const filtered = q
    ? state.categories.filter(c =>
        c.name.toLowerCase().includes(q) || c.slug.toLowerCase().includes(q)
      )
    : state.categories;

  if (!filtered.length) {
    categoriesWrap.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">🏷️</div>
        <p>${q ? `No categories matching "${esc(state.categoriesQuery)}".` : 'No categories yet. Click "＋ Add Category" above!'}</p>
      </div>`;
    return;
  }

  const rows = filtered.map(cat => `
    <tr id="cat-row-${cat.id}">
      <td id="cat-cell-name-${cat.id}">${esc(cat.name)}</td>
      <td><code>${esc(cat.slug)}</code></td>
      <td class="actions-cell">
        <button class="btn btn-ghost btn-icon" title="Edit" data-cat-action="edit" data-id="${cat.id}" data-name="${esc(cat.name)}">✏️</button>
        <button class="btn btn-danger btn-icon" title="Delete" data-cat-action="delete" data-id="${cat.id}" data-name="${esc(cat.name)}">🗑</button>
      </td>
    </tr>`).join("");

  categoriesWrap.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>Name</th>
          <th>Slug</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>`;

  categoriesWrap.querySelectorAll("[data-cat-action]").forEach(btn => {
    btn.addEventListener("click", handleCatAction);
  });
}

async function handleCatAction(e) {
  const btn    = e.currentTarget;
  const action = btn.dataset.catAction;
  const id     = parseInt(btn.dataset.id, 10);
  const name   = btn.dataset.name;

  if (action === "delete") {
    const ok = await confirm("Delete Category", `Delete "${name}"? Songs in this category will NOT be deleted, just unlinked.`);
    if (ok) {
      try {
        await api(`/admin/categories/${id}`, { method: "DELETE" });
        toast(`Category "${name}" deleted.`, "success");
        await loadCategoriesSection();
      } catch (err) {
        toast(err.message, "error");
      }
    }
  } else if (action === "edit") {
    startInlineCatEdit(id, name);
  }
}

/** Turn a category row into an inline edit form. */
function startInlineCatEdit(catId, currentName) {
  const nameCell = document.getElementById(`cat-cell-name-${catId}`);
  const row      = document.getElementById(`cat-row-${catId}`);
  if (!nameCell || !row) return;

  // Swap name cell to input
  const inp = document.createElement("input");
  inp.type  = "text";
  inp.value = currentName;
  inp.maxLength = 80;
  inp.className = "cat-row-edit";
  nameCell.innerHTML = "";
  nameCell.appendChild(inp);
  inp.focus();
  inp.select();

  // Replace action buttons with Save / Cancel
  const actCell = row.querySelector(".actions-cell");
  actCell.innerHTML = `
    <button class="btn btn-primary btn-icon" id="cat-save-${catId}" title="Save">✔</button>
    <button class="btn btn-ghost btn-icon"   id="cat-cancel-${catId}" title="Cancel">✕</button>`;

  document.getElementById(`cat-save-${catId}`).addEventListener("click", () => saveCatEdit(catId, inp));
  document.getElementById(`cat-cancel-${catId}`).addEventListener("click", () => renderCategoriesTable());
  inp.addEventListener("keydown", e => {
    if (e.key === "Enter")  saveCatEdit(catId, inp);
    if (e.key === "Escape") renderCategoriesTable();
  });
}

async function saveCatEdit(catId, inp) {
  const newName = inp.value.trim();
  if (!newName || newName.length < 2) {
    toast("Category name must be at least 2 characters.", "error");
    return;
  }
  try {
    await api(`/admin/categories/${catId}`, {
      method: "PUT",
      body: JSON.stringify({ name: newName }),
    });
    toast("Category updated.", "success");
    await loadCategoriesSection();
  } catch (err) {
    toast(err.message, "error");
  }
}

/* Search Categories */
const catSearchInput = document.getElementById("cat-search");
const catSearchBtn   = document.getElementById("cat-search-btn");

function doCatSearch() {
  state.categoriesQuery = catSearchInput.value.trim();
  renderCategoriesTable();
}

catSearchBtn.addEventListener("click", doCatSearch);
catSearchInput.addEventListener("input", doCatSearch);
catSearchInput.addEventListener("keydown", e => {
  if (e.key === "Enter") doCatSearch();
});

/* Add Category modal */
const addCatBtn        = document.getElementById("add-cat-btn");
const categoryForm     = document.getElementById("category-form");
const cmName           = document.getElementById("cm-name");
const cmError          = document.getElementById("cm-error");
const catModalSubmit   = document.getElementById("category-modal-submit");

function showCmError(msg) {
  cmError.textContent = msg;
  show(cmError);
}

addCatBtn.addEventListener("click", () => {
  categoryForm.reset();
  hide(cmError);
  openModal("category-modal");
  cmName.focus();
});

catModalSubmit.addEventListener("click", addCategory);
cmName.addEventListener("keydown", e => {
  if (e.key === "Enter") {
    e.preventDefault();
    addCategory();
  }
});

async function addCategory() {
  hide(cmError);
  const name = cmName.value.trim();
  if (!name || name.length < 2) {
    showCmError("Category name must be at least 2 characters.");
    cmName.focus();
    return;
  }

  catModalSubmit.disabled = true;
  catModalSubmit.textContent = "Adding…";

  try {
    await api("/admin/categories", {
      method: "POST",
      body: JSON.stringify({ name }),
    });
    closeModal("category-modal");
    toast(`Category "${name}" added.`, "success");
    await loadCategoriesSection();
  } catch (err) {
    showCmError(err.message);
  } finally {
    catModalSubmit.disabled = false;
    catModalSubmit.textContent = "Add Category";
  }
}


/* ══════════════════════════════════════════════════════════
   ADMINS SECTION
══════════════════════════════════════════════════════════ */
const adminsTableWrap   = document.getElementById("admins-table-wrap");
const addAdminBtn       = document.getElementById("add-admin-btn");
const adminModal        = document.getElementById("admin-modal");
const adminForm         = document.getElementById("admin-form");
const admName           = document.getElementById("adm-name");
const admEmail          = document.getElementById("adm-email");
const admPassword       = document.getElementById("adm-password");
const admError          = document.getElementById("adm-error");
const adminModalSubmit  = document.getElementById("admin-modal-submit");

async function loadAdminsSection() {
  adminsTableWrap.innerHTML = `<div class="spinner-wrap"><div class="spinner"></div></div>`;
  try {
    const admins = await api("/admin/admins");
    renderAdminsTable(admins);
  } catch (err) {
    adminsTableWrap.innerHTML = `<div class="empty-state"><div class="empty-icon">⚠️</div><p>${esc(err.message)}</p></div>`;
  }
}

function renderAdminsTable(admins) {
  if (!admins || !admins.length) {
    adminsTableWrap.innerHTML = `
      <div class="empty-state">
        <div class="empty-icon">👥</div>
        <p>No admins found.</p>
      </div>`;
    return;
  }

  const rows = admins.map(adm => {
    const isSelf = state.adminUser && adm.id === state.adminUser.id;
    const actionsHtml = isSelf
      ? `<span class="badge badge-primary">You</span>`
      : `<button class="btn btn-danger btn-icon" title="Delete Admin" data-admin-action="delete" data-id="${adm.id}" data-name="${esc(adm.full_name)}">🗑</button>`;

    return `
      <tr>
        <td>
          <div style="font-weight:600">${esc(adm.full_name)}</div>
        </td>
        <td><code>${esc(adm.email)}</code></td>
        <td><span class="badge badge-success">Admin</span></td>
        <td>${formatDate(adm.created_at)}</td>
        <td class="actions-cell">${actionsHtml}</td>
      </tr>
    `;
  }).join("");

  adminsTableWrap.innerHTML = `
    <table>
      <thead>
        <tr>
          <th>NAME</th>
          <th>EMAIL</th>
          <th>ROLE</th>
          <th>ADDED</th>
          <th>ACTIONS</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;

  // Attach delete handlers
  adminsTableWrap.querySelectorAll("[data-admin-action='delete']").forEach(btn => {
    btn.addEventListener("click", () => handleDeleteAdmin(btn.dataset.id, btn.dataset.name));
  });
}

async function handleDeleteAdmin(adminId, adminName) {
  const confirmed = await confirm(
    "Delete Admin",
    `Are you sure you want to delete admin "${adminName}"? This action cannot be undone.`,
    "Delete"
  );
  if (!confirmed) return;

  try {
    await api(`/admin/admins/${adminId}`, { method: "DELETE" });
    toast(`Admin "${adminName}" deleted successfully.`, "success");
    await loadAdminsSection();
  } catch (err) {
    toast(err.message, "error");
  }
}

// Add Admin modal opening
addAdminBtn.addEventListener("click", () => {
  adminForm.reset();
  hide(admError);
  openModal("admin-modal");
  admName.focus();
});

// Add Admin form submission
adminModalSubmit.addEventListener("click", async () => {
  hide(admError);

  const fullName = admName.value.trim();
  const email    = admEmail.value.trim();
  const password = admPassword.value;

  if (!fullName) {
    showAdmError("Please enter full name.");
    return;
  }
  if (!email) {
    showAdmError("Please enter a valid email address.");
    return;
  }
  if (!password || password.length < 8) {
    showAdmError("Password must be at least 8 characters.");
    return;
  }

  adminModalSubmit.disabled = true;
  adminModalSubmit.textContent = "Creating…";

  try {
    await api("/admin/admins", {
      method: "POST",
      body: JSON.stringify({
        full_name: fullName,
        email: email,
        password: password,
      }),
    });

    closeModal("admin-modal");
    toast(`Admin "${fullName}" created successfully!`, "success");
    await loadAdminsSection();
  } catch (err) {
    showAdmError(err.message);
  } finally {
    adminModalSubmit.disabled = false;
    adminModalSubmit.textContent = "Create Admin";
  }
});

function showAdmError(msg) {
  admError.textContent = msg;
  show(admError);
}


/* ══════════════════════════════════════════════════════════
   CHANGE PASSWORD
══════════════════════════════════════════════════════════ */
const changePwdBtn    = document.getElementById("change-pwd-btn");
const changePwdModal  = document.getElementById("change-pwd-modal");
const changePwdForm   = document.getElementById("change-pwd-form");
const cpCurrent       = document.getElementById("cp-current");
const cpNew           = document.getElementById("cp-new");
const cpConfirm       = document.getElementById("cp-confirm");
const cpError         = document.getElementById("cp-error");
const cpSubmit        = document.getElementById("cp-submit");

/** Open modal and reset form. */
changePwdBtn.addEventListener("click", () => {
  changePwdForm.reset();
  hide(cpError);
  openModal("change-pwd-modal");
  cpCurrent.focus();
});

/** Submit handler. */
cpSubmit.addEventListener("click", async () => {
  hide(cpError);

  const current  = cpCurrent.value;
  const newPwd   = cpNew.value;
  const confirm  = cpConfirm.value;

  // Client-side validation
  if (!current) { showCpError("Please enter your current password."); return; }
  if (newPwd.length < 8) { showCpError("New password must be at least 8 characters."); return; }
  if (newPwd !== confirm) { showCpError("New passwords do not match."); return; }
  if (current === newPwd) { showCpError("New password must differ from current password."); return; }

  cpSubmit.disabled = true;
  cpSubmit.textContent = "Updating…";

  try {
    await api("/auth/change-password", {
      method: "POST",
      body: JSON.stringify({
        current_password: current,
        new_password: newPwd,
        confirm_password: confirm
      }),
    });
    closeModal("change-pwd-modal");
    changePwdForm.reset();
    toast("Password changed successfully! Please log in again.", "success", 4000);
    // Force re-login so the new password takes effect cleanly
    setTimeout(() => logout(true), 1500);
  } catch (err) {
    showCpError(err.message);
  } finally {
    cpSubmit.disabled = false;
    cpSubmit.textContent = "Update Password";
  }
});

/** Also allow Enter key inside the form fields. */
changePwdForm.addEventListener("keydown", (e) => {
  if (e.key === "Enter") { e.preventDefault(); cpSubmit.click(); }
});

function showCpError(msg) {
  cpError.textContent = msg;
  show(cpError);
}


/* ══════════════════════════════════════════════════════════
   FORGOT PASSWORD & RESET PASSWORD
══════════════════════════════════════════════════════════ */

const forgotLink    = document.getElementById("forgot-pwd-link");
const forgotPanel   = document.getElementById("forgot-panel");
const forgotCancel  = document.getElementById("forgot-cancel");
const forgotEmail   = document.getElementById("forgot-email");
const forgotSubmit  = document.getElementById("forgot-submit");
const forgotMsg     = document.getElementById("forgot-msg");

const resetPanel    = document.getElementById("reset-panel");
const resetNewPwd   = document.getElementById("reset-new-pwd");
const resetConfirm  = document.getElementById("reset-confirm-pwd");
const resetSubmit   = document.getElementById("reset-submit");
const resetMsg      = document.getElementById("reset-msg");

/** On page load: check URL for ?reset_token= and show reset panel if present. */
function checkResetToken() {
  const params = new URLSearchParams(window.location.search);
  const token  = params.get("reset_token");
  if (token) {
    // Show reset panel; hide the login form + forgot link
    document.getElementById("login-form").classList.add("hidden");
    document.getElementById("forgot-pwd-link").classList.add("hidden");
    show(resetPanel);
    resetSubmit.dataset.token = token;
    // Clean the token from the URL bar without reloading
    const cleanUrl = window.location.pathname;
    history.replaceState(null, "", cleanUrl);
  }
}

/* ── Forgot password flow ── */
forgotLink.addEventListener("click", (e) => {
  e.preventDefault();
  show(forgotPanel);
  hide(forgotMsg);
  forgotEmail.value = document.getElementById("login-email").value || "";
  forgotEmail.focus();
});

forgotCancel.addEventListener("click", () => {
  hide(forgotPanel);
  forgotEmail.value = "";
  hide(forgotMsg);
});

forgotSubmit.addEventListener("click", sendForgotPassword);
forgotEmail.addEventListener("keydown", e => { if (e.key === "Enter") sendForgotPassword(); });

async function sendForgotPassword() {
  hide(forgotMsg);
  const email = forgotEmail.value.trim();
  if (!email) { showForgotMsg("Please enter your email address.", false); return; }

  forgotSubmit.disabled = true;
  forgotSubmit.textContent = "Sending…";

  try {
    const res = await fetch("/auth/forgot-password", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    });
    const data = await res.json().catch(() => ({}));
    // Always show success message (backend never reveals if email exists)
    showForgotMsg(
      data.message || "If that email is registered, a reset link has been sent.",
      true
    );
    forgotEmail.value = "";
  } catch {
    showForgotMsg("Network error. Please try again.", false);
  } finally {
    forgotSubmit.disabled = false;
    forgotSubmit.textContent = "Send Reset Link";
  }
}

function showForgotMsg(msg, success) {
  forgotMsg.textContent = msg;
  forgotMsg.style.color = success ? "var(--success)" : "var(--danger)";
  show(forgotMsg);
}

/* ── Reset password flow ── */
resetSubmit.addEventListener("click", submitResetPassword);
[resetNewPwd, resetConfirm].forEach(inp =>
  inp.addEventListener("keydown", e => { if (e.key === "Enter") submitResetPassword(); })
);

async function submitResetPassword() {
  hide(resetMsg);
  const token   = resetSubmit.dataset.token;
  const newPwd  = resetNewPwd.value;
  const confirm = resetConfirm.value;

  if (newPwd.length < 8)   { showResetMsg("Password must be at least 8 characters.", false); return; }
  if (newPwd !== confirm)   { showResetMsg("Passwords do not match.", false); return; }

  resetSubmit.disabled = true;
  resetSubmit.textContent = "Updating…";

  try {
    const res = await fetch("/auth/reset-password", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, new_password: newPwd }),
    });

    if (res.status === 204) {
      showResetMsg("✅ Password reset successfully! Redirecting to login…", true);
      setTimeout(() => {
        // Restore login form, hide reset panel
        document.getElementById("login-form").classList.remove("hidden");
        show(document.getElementById("forgot-pwd-link"));
        hide(resetPanel);
        resetNewPwd.value = "";
        resetConfirm.value = "";
        hide(resetMsg);
      }, 2000);
    } else {
      const data = await res.json().catch(() => ({}));
      const detail = typeof data.detail === "string"
        ? data.detail
        : (data.detail?.[0]?.msg || `HTTP ${res.status}`);
      showResetMsg(detail, false);
    }
  } catch {
    showResetMsg("Network error. Please try again.", false);
  } finally {
    resetSubmit.disabled = false;
    resetSubmit.textContent = "Set New Password";
  }
}

function showResetMsg(msg, success) {
  resetMsg.textContent = msg;
  resetMsg.style.color = success ? "var(--success)" : "var(--danger)";
  show(resetMsg);
}


/* ══════════════════════════════════════════════════════════
   BOOT
══════════════════════════════════════════════════════════ */
checkResetToken();   // Must run before initAuth so reset panel shows on token URL
initAuth();

