/**
 * app.js - Shared frontend helpers & hand-crafted inline SVG illustrations.
 *
 * Keeps auth state in localStorage, wraps `fetch()` with the Bearer token,
 * renders the warm navbar/footer, and generates cozy city-specific SVG art
 * so every homestay card looks rich and warm even completely offline.
 */

const TOKEN_KEY = "gharstay_token";
const USER_KEY = "gharstay_user";

function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function getUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function saveSession(token, user) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

function clearSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function apiFetch(url, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(url, { ...options, headers });
  let data = null;
  const text = await response.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    const message =
      (data && (data.detail || data.message)) ||
      `Request failed (${response.status})`;
    const err = new Error(message);
    err.status = response.status;
    throw err;
  }

  return data;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatPrice(amount) {
  return "₹" + Number(amount || 0).toLocaleString("en-IN");
}

function initialsOf(name) {
  const parts = String(name || "G").trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 1).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

function foodBadgeHtml(foodType) {
  const type = String(foodType || "").toLowerCase();
  if (type === "veg") {
    return `<span class="badge badge-veg">● Pure Veg</span>`;
  }
  if (type === "jain") {
    return `<span class="badge badge-jain">● Jain Food</span>`;
  }
  return `<span class="badge badge-nonveg">● Veg &amp; Non-Veg</span>`;
}

function statusBadgeHtml(status) {
  const s = String(status || "").toLowerCase();
  if (s === "accepted") return `<span class="badge badge-accepted">✓ Accepted</span>`;
  if (s === "declined") return `<span class="badge badge-declined">Declined</span>`;
  return `<span class="badge badge-pending">◷ Pending</span>`;
}

function starsText(rating) {
  const full = Math.round(Number(rating || 0));
  return "★".repeat(full) + "☆".repeat(Math.max(0, 5 - full));
}

/**
 * Hand-crafted cozy SVG homestay scenery per city.
 * Gives every listing card warm illustrated character with zero external images.
 */
function citySceneSvg(city, seed = 1) {
  const c = String(city || "").toLowerCase();
  const gid = `g_${c.replace(/[^a-z]/g, "")}_${seed}`;

  if (c.includes("jaipur") || c.includes("udaipur")) {
    // Terracotta haveli arches, warm setting sun & glowing lanterns
    return `
      <svg class="scene-svg" viewBox="0 0 420 210" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="${gid}" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#e9a96f"/>
            <stop offset="55%" stop-color="#c96446"/>
            <stop offset="100%" stop-color="#7c3128"/>
          </linearGradient>
        </defs>
        <rect width="420" height="210" fill="url(#${gid})"/>
        <circle cx="325" cy="64" r="38" fill="#ffe7b8" opacity="0.88"/>
        <circle cx="325" cy="64" r="56" fill="#ffd99a" opacity="0.22"/>
        <path d="M0 146 Q105 112 210 138 T420 124 L420 210 L0 210 Z" fill="#994231" opacity="0.65"/>
        <!-- Haveli silhouette -->
        <path d="M40 210 V120 H88 V100 Q108 78 128 100 V120 H188 V92 Q212 64 236 92 V120 H290 V105 Q310 85 330 105 V120 H375 V210 Z" fill="#5b221e" opacity="0.92"/>
        <!-- Glowing arched windows -->
        <path d="M98 152 V136 Q108 124 118 136 V152 Z" fill="#ffd48a" opacity="0.9"/>
        <path d="M200 150 V130 Q212 115 224 130 V150 Z" fill="#ffd48a" opacity="0.95"/>
        <path d="M300 152 V136 Q310 124 320 136 V152 Z" fill="#ffd48a" opacity="0.85"/>
        <path d="M148 188 V162 Q160 148 172 162 V188 Z" fill="#f7be6d" opacity="0.72"/>
        <path d="M248 188 V162 Q260 148 272 162 V188 Z" fill="#f7be6d" opacity="0.72"/>
        <!-- Soft rooftop garland lights -->
        <path d="M40 124 Q110 142 188 124 Q255 142 375 124" stroke="#ffe5ad" stroke-width="1.2" fill="none" opacity="0.55"/>
        <circle cx="90" cy="132" r="2.2" fill="#fff3c9"/>
        <circle cx="135" cy="133" r="2.2" fill="#fff3c9"/>
        <circle cx="242" cy="133" r="2.2" fill="#fff3c9"/>
        <circle cx="315" cy="132" r="2.2" fill="#fff3c9"/>
        <path d="M0 192 Q210 180 420 196 L420 210 L0 210 Z" fill="#3a1613"/>
      </svg>
    `;
  }

  if (c.includes("kochi") || c.includes("goa")) {
    // Calm Kerala backwaters, coconut palms & golden dusk reflection
    return `
      <svg class="scene-svg" viewBox="0 0 420 210" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#f2bd7e"/>
            <stop offset="48%" stop-color="#4e9487"/>
            <stop offset="100%" stop-color="#194d4b"/>
          </linearGradient>
        </defs>
        <rect width="420" height="210" fill="url(#${gid})"/>
        <circle cx="122" cy="78" r="32" fill="#fff0c6" opacity="0.88"/>
        <circle cx="122" cy="78" r="50" fill="#ffe1a6" opacity="0.22"/>
        <!-- Distant hills & water -->
        <path d="M0 132 Q120 112 240 128 T420 122 L420 210 L0 210 Z" fill="#235f59" opacity="0.72"/>
        <rect y="140" width="420" height="70" fill="#1b5452" opacity="0.85"/>
        <!-- Sun reflection ripples -->
        <ellipse cx="122" cy="154" rx="44" ry="3" fill="#ffe6b2" opacity="0.55"/>
        <ellipse cx="122" cy="164" rx="30" ry="2.5" fill="#ffe6b2" opacity="0.4"/>
        <ellipse cx="122" cy="174" rx="18" ry="2" fill="#ffe6b2" opacity="0.3"/>
        <!-- Warm tiled cottage -->
        <polygon points="222,138 268,108 314,138" fill="#5e2e20"/>
        <rect x="234" y="136" width="68" height="26" fill="#f6e3c6" opacity="0.9"/>
        <rect x="259" y="142" width="16" height="16" rx="2" fill="#f3b659"/>
        <!-- Coconut palm tree -->
        <path d="M350 185 Q342 125 322 80" stroke="#183834" stroke-width="7" fill="none" stroke-linecap="round"/>
        <path d="M322 80 Q290 66 266 86" stroke="#183834" stroke-width="5" fill="none" stroke-linecap="round"/>
        <path d="M322 80 Q352 54 388 72" stroke="#183834" stroke-width="5" fill="none" stroke-linecap="round"/>
        <path d="M322 80 Q312 46 286 48" stroke="#183834" stroke-width="4.5" fill="none" stroke-linecap="round"/>
        <path d="M322 80 Q346 86 372 108" stroke="#183834" stroke-width="4.5" fill="none" stroke-linecap="round"/>
        <!-- Little canoe -->
        <path d="M138 176 Q178 188 214 176 Q176 196 138 176 Z" fill="#2c1d16"/>
      </svg>
    `;
  }

  if (c.includes("bengaluru") || c.includes("pune") || c.includes("mysuru")) {
    // Leafy garden verandah with glowing window and string lights
    return `
      <svg class="scene-svg" viewBox="0 0 420 210" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="${gid}" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#8ab08b"/>
            <stop offset="52%" stop-color="#3f6e55"/>
            <stop offset="100%" stop-color="#1f3e32"/>
          </linearGradient>
        </defs>
        <rect width="420" height="210" fill="url(#${gid})"/>
        <circle cx="88" cy="58" r="28" fill="#fef0c7" opacity="0.82"/>
        <circle cx="88" cy="58" r="46" fill="#fbe4a4" opacity="0.2"/>
        <!-- Soft tree canopy -->
        <circle cx="38" cy="118" r="56" fill="#2d5440" opacity="0.72"/>
        <circle cx="378" cy="108" r="64" fill="#274a38" opacity="0.78"/>
        <circle cx="322" cy="140" r="40" fill="#325d46" opacity="0.7"/>
        <!-- Cozy bungalow -->
        <polygon points="116,130 210,74 304,130" fill="#4f2d21"/>
        <rect x="134" y="128" width="152" height="68" rx="4" fill="#f7ebda" opacity="0.95"/>
        <rect x="158" y="146" width="32" height="26" rx="4" fill="#f2b85f"/>
        <rect x="230" y="146" width="32" height="26" rx="4" fill="#f2b85f"/>
        <path d="M196 196 V158 Q210 146 224 158 V196 Z" fill="#6b3e2e"/>
        <!-- Garden string lights -->
        <path d="M40 94 Q120 120 210 96 Q300 120 390 88" stroke="#f7e7bf" stroke-width="1.4" fill="none" opacity="0.65"/>
        <circle cx="84" cy="104" r="3" fill="#ffeaa7"/>
        <circle cx="136" cy="108" r="3" fill="#ffeaa7"/>
        <circle cx="282" cy="107" r="3" fill="#ffeaa7"/>
        <circle cx="342" cy="102" r="3" fill="#ffeaa7"/>
        <rect y="190" width="420" height="20" fill="#183328"/>
      </svg>
    `;
  }

  if (c.includes("varanasi")) {
    // Golden river ghats, temple spires & floating diyas
    return `
      <svg class="scene-svg" viewBox="0 0 420 210" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#f2bd6b"/>
            <stop offset="48%" stop-color="#c2632b"/>
            <stop offset="100%" stop-color="#4e231a"/>
          </linearGradient>
        </defs>
        <rect width="420" height="210" fill="url(#${gid})"/>
        <circle cx="212" cy="70" r="36" fill="#ffefc7" opacity="0.88"/>
        <circle cx="212" cy="70" r="58" fill="#ffd991" opacity="0.22"/>
        <!-- Ghat spires -->
        <path d="M36 144 V110 L56 68 L76 110 V144 Z" fill="#5e241b"/>
        <path d="M92 144 V118 L108 86 L124 118 V144 Z" fill="#4b1c15"/>
        <path d="M294 144 V108 L318 60 L342 108 V144 Z" fill="#5e241b"/>
        <path d="M350 144 V120 L368 90 L386 120 V144 Z" fill="#4b1c15"/>
        <!-- Stepped river ghats -->
        <rect y="140" width="420" height="10" fill="#6b2e21"/>
        <rect y="150" width="420" height="10" fill="#59251b"/>
        <rect y="160" width="420" height="50" fill="#2c1718"/>
        <!-- Floating diyas -->
        <circle cx="110" cy="180" r="3" fill="#ffd676"/>
        <circle cx="110" cy="180" r="8" fill="#ffd676" opacity="0.24"/>
        <circle cx="195" cy="188" r="3.5" fill="#ffe194"/>
        <circle cx="195" cy="188" r="9" fill="#ffe194" opacity="0.25"/>
        <circle cx="268" cy="178" r="3" fill="#ffd676"/>
        <circle cx="268" cy="178" r="8" fill="#ffd676" opacity="0.24"/>
        <circle cx="330" cy="192" r="2.5" fill="#ffe194"/>
        <circle cx="330" cy="192" r="7" fill="#ffe194" opacity="0.22"/>
      </svg>
    `;
  }

  // Default cozy family home nestled in warm hills
  return `
    <svg class="scene-svg" viewBox="0 0 420 210" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="${gid}" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#e5aa7a"/>
          <stop offset="55%" stop-color="#b86b49"/>
          <stop offset="100%" stop-color="#5d362b"/>
        </linearGradient>
      </defs>
      <rect width="420" height="210" fill="url(#${gid})"/>
      <circle cx="310" cy="64" r="32" fill="#ffefc7" opacity="0.86"/>
      <path d="M0 154 Q110 108 230 142 T420 124 L420 210 L0 210 Z" fill="#6f3b2e" opacity="0.72"/>
      <polygon points="122,138 208,82 294,138" fill="#46241c"/>
      <rect x="142" y="136" width="132" height="58" rx="4" fill="#faeedd"/>
      <rect x="164" y="152" width="28" height="24" rx="4" fill="#f3b659"/>
      <rect x="224" y="152" width="28" height="24" rx="4" fill="#f3b659"/>
      <path d="M196 194 V162 Q208 150 220 162 V194 Z" fill="#703e2c"/>
      <rect y="190" width="420" height="20" fill="#3a2019"/>
    </svg>
  `;
}

/** Small warm hero illustration for the home page header */
function heroIllustrationSvg() {
  return `
    <svg viewBox="0 0 320 220" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="heroSky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#f6c68a"/>
          <stop offset="55%" stop-color="#d87f4f"/>
          <stop offset="100%" stop-color="#6e3627"/>
        </linearGradient>
      </defs>
      <rect width="320" height="220" fill="url(#heroSky)"/>
      <circle cx="242" cy="58" r="34" fill="#fff0ca" opacity="0.9"/>
      <circle cx="242" cy="58" r="52" fill="#ffe1a4" opacity="0.22"/>
      <path d="M0 156 Q80 124 168 148 T320 132 L320 220 L0 220 Z" fill="#5b2c22" opacity="0.58"/>
      <!-- Cozy home with lit windows & chimney chai smoke -->
      <rect x="198" y="88" width="16" height="32" fill="#4e2319"/>
      <path d="M206 82 Q214 70 206 60 Q198 50 208 40" stroke="#fff2d8" stroke-width="2.5" fill="none" stroke-linecap="round" opacity="0.55"/>
      <polygon points="74,132 162,76 250,132" fill="#401f18"/>
      <rect x="92" y="130" width="140" height="72" rx="4" fill="#fbf0de"/>
      <rect x="112" y="146" width="32" height="28" rx="5" fill="#f2b85f"/>
      <rect x="180" y="146" width="32" height="28" rx="5" fill="#f2b85f"/>
      <path d="M148 202 V164 Q162 150 176 164 V202 Z" fill="#6f3e2d"/>
      <!-- Warm garden string lights -->
      <path d="M12 110 Q80 138 162 114 Q245 140 310 106" stroke="#ffebc2" stroke-width="1.3" fill="none" opacity="0.72"/>
      <circle cx="48" cy="122" r="3" fill="#fff3c7"/>
      <circle cx="96" cy="126" r="2.8" fill="#fff3c7"/>
      <circle cx="228" cy="125" r="2.8" fill="#fff3c7"/>
      <circle cx="276" cy="118" r="3" fill="#fff3c7"/>
      <rect y="196" width="320" height="24" fill="#2f1712"/>
    </svg>
  `;
}

let toastTimer = null;
function showToast(message, type = "info") {
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    el.className = "toast";
    document.body.appendChild(el);
  }
  el.textContent = message;
  el.className = `toast show ${type}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    el.className = "toast";
  }, 3600);
}

function renderNavbar(activePath = "/") {
  const navHost = document.getElementById("navbar-root");
  if (!navHost) return;

  const user = getUser();
  let rightLinks = `<a class="nav-link ${activePath === "/" ? "active" : ""}" href="/">Explore Stays</a>`;

  if (user && user.role === "host") {
    rightLinks += `<a class="nav-link ${activePath === "/host" ? "active" : ""}" href="/host">Host Dashboard</a>`;
  } else if (user && user.role === "guest") {
    rightLinks += `<a class="nav-link ${activePath === "/bookings" ? "active" : ""}" href="/bookings">My Bookings</a>`;
  }

  let authSection = "";
  if (user) {
    authSection = `
      <span class="user-pill">
        <span class="avatar">${escapeHtml(initialsOf(user.name))}</span>
        ${escapeHtml(user.name)}
        <span class="role-tag">${escapeHtml(user.role)}</span>
      </span>
      <button class="btn btn-secondary btn-sm" id="logout-btn" type="button">Log out</button>
    `;
  } else {
    authSection = `<a class="btn btn-primary btn-sm" href="/auth">Log in / Sign up</a>`;
  }

  navHost.innerHTML = `
    <header class="navbar">
      <div class="nav-inner">
        <a class="brand" href="/">
          <span class="brand-mark" aria-hidden="true">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M3 11.5 12 4l9 7.5"/>
              <path d="M5.5 10.5V20h13v-9.5"/>
              <path d="M10 20v-5.5a2 2 0 0 1 4 0V20"/>
            </svg>
          </span>
          <span>
            GharStay
            <span class="brand-sub">Family Homestays</span>
          </span>
        </a>
        <nav class="nav-links">
          ${rightLinks}
          ${authSection}
        </nav>
      </div>
    </header>
  `;

  const logoutBtn = document.getElementById("logout-btn");
  if (logoutBtn) {
    logoutBtn.addEventListener("click", async () => {
      try {
        await apiFetch("/api/auth/logout", { method: "POST" });
      } catch {
        // Ignore if session already expired.
      }
      clearSession();
      showToast("Logged out. See you soon!", "success");
      setTimeout(() => {
        window.location.href = "/";
      }, 320);
    });
  }
}

function renderFooter() {
  const host = document.getElementById("footer-root");
  if (!host) return;
  host.innerHTML = `
    <footer class="footer">
      <div class="container">
        <strong>GharStay</strong> · Private family rooms, warm hospitality &amp; home-cooked meals ·
        <a href="/docs" target="_blank" style="text-decoration: underline;">API Docs (/docs)</a>
      </div>
    </footer>
  `;
}

function countNights(checkIn, checkOut) {
  if (!checkIn || !checkOut) return 0;
  const start = new Date(checkIn + "T00:00:00");
  const end = new Date(checkOut + "T00:00:00");
  const diff = Math.round((end - start) / (1000 * 60 * 60 * 24));
  return diff > 0 ? diff : 0;
}
