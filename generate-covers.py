#!/usr/bin/env python3
"""
Sega Saturn Games Grid Generator
Creates a grid website from saturn_games.json (or sega_saturn_games.json).

Features:
- Toggleable missing cover inclusion via INCLUDE_MISSING_COVERS
- Alphabetical game sorting
- Search results automatically move to the top
- Original order restored when search is cleared or Escape is pressed
- Clickable game cards with ?url= override or default search link
- Real-time ?search= URL parameter sync and initial query auto-fill
- Safe one-shot cover fallback (no image reload loops)
- Search result counter
- Keyboard shortcut (/) and Escape to clear
- Bottom bar with card zoom + go to top
- localStorage zoom and scroll persistence
"""

import json
import os
import re
import html as html_lib

# Configuration
INCLUDE_MISSING_COVERS = False

JSON_CANDIDATES = [
    "saturn_games.json",
    "sega_saturn_games.json",
    "saturn_games_mednafen.json",
]
MISSING_COVERS_FILE = "missing-covers.txt"
OUTPUT_HTML = "index.html"

PLACEHOLDER_IMAGE = (
    "https://raw.githubusercontent.com/igiteam/segasaturn-covers/"
    "refs/heads/main/sega-saturn-cover-default.png"
)

RAW_BASE_URL = (
    "https://raw.githubusercontent.com/igiteam/segasaturn-covers/"
    "refs/heads/main/covers"
)


def normalize_id(raw_id: str) -> str:
    """Normalize game IDs for consistent matching (e.g., 0081052-50B -> 008105250b)."""
    return re.sub(r"[^a-z0-9]", "", raw_id.strip().lower())


def load_missing_cover_ids(missing_file=MISSING_COVERS_FILE):
    """Load game IDs from missing-covers.txt if present."""
    exact_ids = set()
    compact_ids = set()

    if not os.path.exists(missing_file):
        return exact_ids, compact_ids

    with open(missing_file, "r", encoding="utf-8") as f:
        for line in f:
            clean_id = line.strip()
            if not clean_id or clean_id.startswith("#"):
                continue
            exact_ids.add(clean_id.lower())
            compact = normalize_id(clean_id)
            if compact:
                compact_ids.add(compact)

    print(f"📋 Loaded {len(exact_ids)} missing cover IDs from {missing_file}")
    return exact_ids, compact_ids


def resolve_json_file():
    """Find the first available Saturn JSON data file."""
    for candidate in JSON_CANDIDATES:
        if os.path.exists(candidate):
            return candidate
    return JSON_CANDIDATES[0]


def has_real_cover_image(game):
    """Return True if the game has a dedicated cover image rather than the logo placeholder."""
    if game.get("has_cover") is False:
        return False

    cover_url = str(game.get("cover_url") or "").strip()
    cover_3d_url = str(game.get("cover_3d_url") or "").strip()

    if cover_url and cover_url != PLACEHOLDER_IMAGE:
        return True
    if cover_3d_url and cover_3d_url != PLACEHOLDER_IMAGE:
        return True
    return False


def is_missing_cover(game, missing_exact, missing_compact):
    """Return True if the game is listed in missing-covers.txt or lacks a cover."""
    game_id = str(game.get("id") or game.get("serial") or "").strip()
    if game_id:
        lower_id = game_id.lower()
        compact_id = normalize_id(game_id)
        if lower_id in missing_exact or (compact_id and compact_id in missing_compact):
            return True

    return not has_real_cover_image(game)


def load_games_data(json_file, missing_exact, missing_compact, include_missing=INCLUDE_MISSING_COVERS):
    """Load games, optionally filter out missing covers, and remove duplicates by title."""

    if not os.path.exists(json_file):
        print(f"❌ Error: {json_file} not found!")
        print("Checked filenames: " + ", ".join(JSON_CANDIDATES))
        return None

    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict):
        games = data.get("games", [])
    elif isinstance(data, list):
        games = data
    else:
        print(f"❌ Error: Unexpected JSON structure in {json_file}")
        return None

    seen_titles = set()
    unique_games = []
    excluded_missing = 0
    duplicate_count = 0

    for game in games:
        if not isinstance(game, dict):
            continue
        title = str(game.get("title", "")).strip()
        if not title:
            continue

        if not include_missing and is_missing_cover(game, missing_exact, missing_compact):
            excluded_missing += 1
            continue

        title_key = title.lower()
        if title_key in seen_titles:
            duplicate_count += 1
            continue

        seen_titles.add(title_key)
        unique_games.append(game)

    if not include_missing and excluded_missing:
        print(f"🚫 Excluded {excluded_missing} games without covers (INCLUDE_MISSING_COVERS = False)")
    if duplicate_count:
        print(f"✅ Removed {duplicate_count} duplicates by title")

    print(f"✅ Loaded {len(unique_games)} unique games from {json_file}")
    return unique_games


def generate_html(games):
    """Generate the Sega Saturn games grid website."""

    games.sort(key=lambda x: str(x.get("title", "")).lower())

    total_games = len(games)
    safe_placeholder = html_lib.escape(PLACEHOLDER_IMAGE, quote=True)

    html = f"""<!DOCTYPE html>
<html lang="en">

<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <meta name="theme-color" content="#1a1a1a">
  <meta name="description" content="Browse and search {total_games} Sega Saturn game covers with instant filtering, zoom, and saved scroll position.">

  <title>Sega Saturn Games Collection - {total_games} Games</title>

  <link rel="icon" href="https://raw.githubusercontent.com/igiteam/segasaturn-covers/refs/heads/main/sega-saturn-logo.png" type="image/png">
  <link rel="apple-touch-icon" href="https://raw.githubusercontent.com/igiteam/segasaturn-covers/refs/heads/main/sega-saturn-logo.png" sizes="180x180">
  <link rel="icon" type="image/png" href="https://raw.githubusercontent.com/igiteam/segasaturn-covers/refs/heads/main/sega-saturn-logo.png" sizes="192x192">
  <link rel="icon" type="image/png" href="https://raw.githubusercontent.com/igiteam/segasaturn-covers/refs/heads/main/sega-saturn-logo.png" sizes="512x512">

  <meta itemprop="name" content="Sega Saturn Games Collection">
  <meta property="og:title" content="Sega Saturn Games Collection - {total_games} Games">
  <meta property="og:description" content="Browse and search {total_games} Sega Saturn game covers with instant filtering, zoom, and saved scroll position.">
  <meta property="og:image" content="https://raw.githubusercontent.com/igiteam/segasaturn-covers/refs/heads/main/sega-saturn-logo.png">
  <meta property="og:url" content="">
  <meta property="og:type" content="website">
  <meta name="twitter:title" content="Sega Saturn Games Collection - {total_games} Games">
  <meta name="twitter:card" content="summary_large_image">

  <style>
    :root {{
      --zoom: 1;
      color-scheme: dark;
    }}

    *, *::before, *::after {{
      box-sizing: border-box;
    }}

    html {{
      scrollbar-width: thin;
      scrollbar-color: #1a1a1a #000000;
    }}

    html, body {{
      width: 100%;
      min-height: 100vh;
      min-height: 100dvh;
      background-color: #1a1a1a;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI',
        Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
      margin: 0;
      padding: 0 0 calc(64px + env(safe-area-inset-bottom, 0px)) 0;
      overflow-x: hidden;
    }}

    ::-webkit-scrollbar {{
      width: 10px;
      height: 10px;
    }}

    ::-webkit-scrollbar-track {{
      background: #000000;
    }}

    ::-webkit-scrollbar-thumb {{
      background: #1a1a1a;
      border-radius: 6px;
      border: 1px solid #000000;
    }}

    ::-webkit-scrollbar-thumb:hover {{
      background: #2b2b2b;
    }}

    /* Separate top bar with 4px top/bottom and 10px left/right margins */
    #saved-search-container {{
      position: sticky;
      top: 4px;
      z-index: 1000;
      background-color: #1a1a1a;
      margin: 4px 10px;
      padding: 0;
      width: auto;
    }}

    #saved-search-input {{
      padding: 10px;
      width: 100%;
      border: 1px solid #555;
      border-radius: 4px;
      background: #444;
      color: white;
      flex: 1;
      min-width: 0;
      font-size: 16px;
    }}

    .search-row {{
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 0;
    }}

    .icon {{
      width: 34px;
      height: 34px;
      border-radius: 4px;
      object-fit: cover;
      flex-shrink: 0;
    }}

    #saved-search-input::placeholder {{
      color: #aaa;
    }}

    #saved-results-count {{
      color: white;
      font-size: 14px;
      text-align: center;
      margin-top: 5px;
    }}

    /* Separate grid container below top bar */
    #results {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(calc(200px * var(--zoom)), 1fr));
      gap: calc(10px * var(--zoom));
      max-width: 1400px;
      margin: 4px auto 0;
      padding: 0 14px;
      background-color: #1a1a1a;
      position: relative;
      z-index: 1;
    }}

    .title-card-link {{
      display: block;
      text-decoration: none;
      color: inherit;
      min-width: 0;
    }}

    .title-card {{
      background: #2a2a2a;
      border-radius: 8px;
      overflow: hidden;
      transition: transform 0.2s, opacity 0.2s;
    }}

    .title-card:hover {{
      transform: scale(1.04);
      z-index: 10;
    }}

    .title-card-container {{
      width: 100%;
      position: relative;
    }}

    .title-card-image-container {{
      width: 100%;
      aspect-ratio: 18/25;
      overflow: hidden;
      position: relative;
      background-color: #1a1a1a;
    }}

    .title-card-image-container img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      transition: opacity 0.25s;
    }}

    .title-card-image-container img.error {{
      opacity: 0.35;
    }}

    .title-card-image-container .fallback-title {{
      position: absolute;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      text-align: center;
      padding: 10px;
      box-sizing: border-box;
      background: linear-gradient(135deg, rgba(42, 42, 42, 0.88) 0%, rgba(26, 26, 26, 0.94) 100%);
      color: #eee;
      font-size: clamp(11px, calc(13px * var(--zoom)), 17px);
      font-weight: 500;
      word-break: break-word;
      border: 1px solid #333;
    }}

    .fill-color-Playable {{
      background-color: #42991b !important;
      color: white !important;
      font-weight: 700 !important;
    }}

    .card-body {{
      flex: 1 1 auto;
      min-height: 1px;
      padding: calc(0.45rem * var(--zoom)) calc(0.75rem * var(--zoom)) !important;
    }}

    .text-center {{
      text-align: center !important;
    }}

    .py-1 {{
      padding-top: 0.25rem !important;
      padding-bottom: 0.25rem !important;
    }}

    .my-0 {{
      margin-top: 0 !important;
      margin-bottom: 0 !important;
    }}

    small {{
      font-size: clamp(10px, calc(12px * var(--zoom)), 15px);
    }}

    a {{
      text-decoration: none;
      color: inherit;
    }}

    .hidden-game {{
      display: none !important;
    }}

    /* Fixed Bottom Bar: Zoom on left, Go to Top on right (no extra searchbar) */
    .bottom-bar {{
      position: fixed;
      bottom: 0;
      left: 0;
      right: 0;
      width: 100%;
      min-height: calc(46px + env(safe-area-inset-bottom, 0px));
      padding: 6px 14px calc(6px + env(safe-area-inset-bottom, 0px)) 14px;
      z-index: 10001;
      background: rgba(20, 20, 20, 0.95);
      backdrop-filter: blur(10px);
      -webkit-backdrop-filter: blur(10px);
      border-top: 1px solid rgba(255, 255, 255, 0.14);
      box-shadow: 0 -4px 16px rgba(0, 0, 0, 0.6);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}

    .bottom-zoom {{
      display: flex;
      align-items: center;
      gap: 8px;
      min-width: 0;
    }}

    .zoom-icon {{
      color: #bbb;
      font-size: 12px;
      user-select: none;
      flex-shrink: 0;
    }}

    #zoom-slider {{
      width: 120px;
      min-width: 0;
      height: 4px;
      cursor: pointer;
      accent-color: #42991b;
    }}

    #zoom-value {{
      color: #e6e6e6;
      font-size: 12px;
      font-weight: 600;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      min-width: 40px;
      flex-shrink: 0;
    }}

    #scroll-top {{
      background: #42991b;
      color: #ffffff;
      border: none;
      border-radius: 6px;
      height: 30px;
      padding: 0 12px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 5px;
      flex-shrink: 0;
      transition: background-color 0.2s, transform 0.15s;
    }}

    #scroll-top:hover {{
      background: #357a15;
      transform: translateY(-1px);
    }}

    #scroll-top:active {{
      transform: scale(0.96);
    }}

    @media (max-width: 560px) {{
      #results {{
        padding: 0 8px;
      }}
      #zoom-slider {{
        width: 84px;
      }}
      #zoom-value {{
        font-size: 11px;
        min-width: 34px;
      }}
      #scroll-top {{
        padding: 0 10px;
        font-size: 12px;
      }}
    }}
  </style>
</head>

<body>

  <div id="saved-search-container">
    <div class="search-row">

      <a
        href="https://www.saturn9x.com/"
        target="_blank"
        rel="noopener noreferrer"
      >
        <img
          src="https://raw.githubusercontent.com/igiteam/segasaturn-covers/refs/heads/main/sega-saturn-logo.png"
          class="icon"
          alt="Sega Saturn logo"
        >
      </a>

      <input
        type="text"
        id="saved-search-input"
        placeholder="Search {total_games} games... (Press '/' to focus)"
        autocomplete="off"
      >

      <a
        href="https://segaretro.org/SSF"
        target="_blank"
        rel="noopener noreferrer"
      >
        <img
          src="https://raw.githubusercontent.com/igiteam/segasaturn-covers/refs/heads/main/sega-saturn-controller.png"
          class="icon"
          alt="Sega Saturn Controller"
        >
      </a>

      <a
        href="https://igiteam.github.io/segasaturnmagazines/"
        target="_blank"
        rel="noopener noreferrer"
      >
        <img
          src="https://raw.githubusercontent.com/igiteam/segasaturn-covers/refs/heads/main/sega-saturn-magazine.png"
          class="icon"
          alt="Sega Saturn Magazine"
        >
      </a>

    </div>

    <div id="saved-results-count"></div>
  </div>

  <div class="row" id="results">
"""

    # Generate game cards
    for game in games:

        title = str(game.get("title", "")).strip()
        game_id = str(game.get("id") or game.get("serial") or "").strip()
        safe_title = html_lib.escape(title, quote=True)
        safe_id = html_lib.escape(game_id, quote=True)

        raw_cover = str(game.get("cover_url") or "").strip()
        raw_3d = str(game.get("cover_3d_url") or "").strip()

        if raw_cover and raw_cover != PLACEHOLDER_IMAGE:
            selected_cover = raw_cover
        elif raw_3d and raw_3d != PLACEHOLDER_IMAGE:
            selected_cover = raw_3d
        else:
            selected_cover = PLACEHOLDER_IMAGE

        real_cover = has_real_cover_image(game)
        safe_cover = html_lib.escape(selected_cover, quote=True)
        title_display = "flex" if not real_cover else "none"

        html += f"""
    <div
      class="col px-1 mb-4 title-card"
      data-title-name="{safe_title}"
      data-serial="{safe_id}"
      data-title-status="Play"
    >

      <a
        target="_blank"
        rel="noopener noreferrer"
        href="https://github.com/igiteam/segasaturn-covers"
      >

        <div class="mx-auto title-card-container">

          <div class="title-card-image-container">

            <img
              src="{safe_cover}"
              loading="lazy"
              decoding="async"
              title="{safe_title}"
              alt="{safe_title}"
              data-fallback-src="{safe_placeholder}"
              onerror="
                if (!this.dataset.fallbackApplied) {{
                  this.dataset.fallbackApplied = '1';
                  this.classList.add('error');
                  if (this.dataset.fallbackSrc && this.src !== this.dataset.fallbackSrc) {{
                    this.src = this.dataset.fallbackSrc;
                  }}
                  const fb = this.parentNode.querySelector('.fallback-title');
                  if (fb) fb.style.display = 'flex';
                }} else {{
                  this.classList.add('error');
                  const fb = this.parentNode.querySelector('.fallback-title');
                  if (fb) fb.style.display = 'flex';
                }}
              "
            >

            <div
              class="fallback-title"
              style="display: {title_display};"
            >{safe_title}</div>

          </div>

          <div class="fill-color-Playable card-body text-center py-1 my-0">
            <small><strong>Play</strong></small>
          </div>

        </div>

      </a>

    </div>
"""

    html += """
  </div>

  <div class="bottom-bar">
    <div class="bottom-zoom">
      <span class="zoom-icon" title="Smaller covers">▫</span>
      <input type="range" id="zoom-slider" min="50" max="160" value="100" step="5" title="Card Zoom">
      <span class="zoom-icon" title="Larger covers">◻</span>
      <span id="zoom-value">100%</span>
    </div>
    <button id="scroll-top" type="button" title="Go to top">↑ Top</button>
  </div>

  <script>
  document.addEventListener('DOMContentLoaded', function () {

    const resultsContainer = document.getElementById('results');
    const searchInput = document.getElementById('saved-search-input');
    const resultsCount = document.getElementById('saved-results-count');
    const zoomSlider = document.getElementById('zoom-slider');
    const zoomValueEl = document.getElementById('zoom-value');
    const scrollTopBtn = document.getElementById('scroll-top');

    const ZOOM_STORAGE_KEY = 'saturngames-grid-zoom';
    const SCROLL_STORAGE_KEY = 'saturngames-scroll-y';

    let currentZoom = 100;
    let isRestoringScroll = false;
    let scrollSaveTimer = null;

    function loadSavedZoom() {
      try {
        const saved = localStorage.getItem(ZOOM_STORAGE_KEY);
        if (saved && !isNaN(saved)) {
          currentZoom = Math.min(160, Math.max(50, parseInt(saved, 10)));
        }
      } catch (err) {}
      zoomSlider.value = currentZoom;
      zoomValueEl.textContent = currentZoom + '%';
      document.documentElement.style.setProperty('--zoom', currentZoom / 100);
    }

    function applyZoom(newZoom) {
      currentZoom = Math.min(160, Math.max(50, parseInt(newZoom, 10) || 100));
      document.documentElement.style.setProperty('--zoom', currentZoom / 100);
      zoomSlider.value = currentZoom;
      zoomValueEl.textContent = currentZoom + '%';
      try {
        localStorage.setItem(ZOOM_STORAGE_KEY, String(currentZoom));
      } catch (err) {}
    }

    function saveScrollPosition() {
      if (isRestoringScroll) return;
      const activeSearch = String(searchInput?.value || '').trim();
      if (activeSearch) return;
      try {
        const y = Math.max(0, Math.round(window.scrollY || window.pageYOffset || 0));
        localStorage.setItem(SCROLL_STORAGE_KEY, String(y));
      } catch (err) {}
    }

    function clearSavedScrollPosition() {
      try {
        localStorage.removeItem(SCROLL_STORAGE_KEY);
      } catch (err) {}
    }

    function restoreSavedScrollPosition() {
      const params = new URLSearchParams(window.location.search);
      if (params.get('search') && params.get('search').trim() !== '') return;
      let savedY = 0;
      try {
        const raw = localStorage.getItem(SCROLL_STORAGE_KEY);
        if (raw && !isNaN(raw)) {
          savedY = Math.max(0, parseInt(raw, 10));
        }
      } catch (err) {}
      if (savedY <= 20) return;

      isRestoringScroll = true;
      requestAnimationFrame(() => {
        window.scrollTo(0, savedY);
        requestAnimationFrame(() => {
          window.scrollTo(0, savedY);
          isRestoringScroll = false;
        });
      });
    }

    // ==========================================
    // WRAP GAME CARDS WITH SEARCH LINKS
    // ==========================================

    function wrapCardsWithLinks() {

      document.querySelectorAll('.title-card').forEach(card => {

        // Do not wrap a card more than once
        if (card.parentElement?.classList.contains('title-card-link')) {
          return;
        }

        const title = card.getAttribute('data-title-name');
        const serial = card.getAttribute('data-serial');
        const status = card.getAttribute('data-title-status');

        // Remove the original inner GitHub link
        const existingInnerLink = card.querySelector('a');

        if (existingInnerLink) {
          while (existingInnerLink.firstChild) {
            card.insertBefore(existingInnerLink.firstChild, existingInnerLink);
          }

          existingInnerLink.remove();
        }

        // Create URL slug
        let urlPath = '';

        if (title) {
          urlPath = title
            .toLowerCase()
            .replace(/[^\\w\\s-]/g, '')
            .replace(/\\s+/g, '-')
            .replace(/-+/g, '-')
            .replace(/^-|-$/g, '');

        } else if (serial) {
          urlPath = serial.toLowerCase();
        }

        if (!urlPath) return;

        const urlParams = new URLSearchParams(window.location.search);
        const targetUrl = urlParams.get('url');

        const link = document.createElement('a');

        if (targetUrl) {
          link.href = targetUrl.replace(/\\/$/, '') + '/Sega Saturn/' + urlPath;
        } else {
          link.href =
            'https://meyt.macosxjs.com/search/' +
            encodeURIComponent(urlPath + ' Sega Saturn');
        }

        link.className = 'title-card-link';
        link.rel = 'noopener noreferrer';
        link.target = '_blank';

        link.style.display = 'block';
        link.style.textDecoration = 'none';
        link.style.color = 'inherit';

        // Copy data attributes
        if (title) {
          link.setAttribute('data-title-name', title);
        }

        if (serial) {
          link.setAttribute('data-serial', serial);
        }

        if (status) {
          link.setAttribute('data-title-status', status);
        }

        // Wrap the card
        card.parentNode.insertBefore(link, card);
        link.appendChild(card);

      });
    }

    wrapCardsWithLinks();

    // ==========================================
    // SAVE ORIGINAL ALPHABETICAL ORDER
    // ==========================================

    const originalLinks = Array.from(
      resultsContainer.querySelectorAll(':scope > .title-card-link')
    );

    // ==========================================
    // URL ?search= SYNC & SEARCH REORDER
    // ==========================================

    function syncSearchParamToUrl(rawValue) {
      try {
        const url = new URL(window.location.href);
        const trimmed = rawValue.trim();
        if (trimmed) {
          url.searchParams.set('search', trimmed);
        } else {
          url.searchParams.delete('search');
        }
        window.history.replaceState(null, '', url.toString());
      } catch (err) {
        // Ignore history restrictions if opened in restricted context
      }
    }

    function applySearchFilter(rawValue, updateUrl = true) {

      const searchTerm = rawValue.toLowerCase().trim();

      if (updateUrl) {
        syncSearchParamToUrl(rawValue);
      }

      const matchingLinks = [];
      const remainingLinks = [];

      originalLinks.forEach(link => {

        const title = (
          link.getAttribute('data-title-name') || ''
        ).toLowerCase();
        const serial = (
          link.getAttribute('data-serial') || ''
        ).toLowerCase();

        if (searchTerm && (title.includes(searchTerm) || serial.includes(searchTerm))) {
          matchingLinks.push(link);
        } else {
          remainingLinks.push(link);
        }

      });

      // Matching cards first, remaining cards afterwards
      const orderedLinks = searchTerm
        ? [...matchingLinks, ...remainingLinks]
        : originalLinks;

      orderedLinks.forEach(link => {

        const isMatch = matchingLinks.includes(link);

        // Hide non-matching cards
        link.classList.toggle(
          'hidden-game',
          !!searchTerm && !isMatch
        );

        // Physically reorder cards inside the grid
        resultsContainer.appendChild(link);

      });

      // Update results counter
      resultsCount.textContent = searchTerm
        ? `Found ${matchingLinks.length} game${matchingLinks.length !== 1 ? 's' : ''}`
        : '';

      if (!searchTerm) {
        restoreSavedScrollPosition();
      }

    }

    function applySearchFromUrl() {
      const params = new URLSearchParams(window.location.search);
      const initialSearch = params.get('search');
      if (initialSearch && initialSearch.trim() !== '') {
        searchInput.value = initialSearch;
        applySearchFilter(initialSearch, false);
        return true;
      }
      return false;
    }

    loadSavedZoom();

    searchInput.addEventListener('input', function (e) {
      applySearchFilter(e.target.value, true);
    });

    if (!applySearchFromUrl()) {
      restoreSavedScrollPosition();
    }

    if (zoomSlider) {
      zoomSlider.addEventListener('input', (e) => {
        applyZoom(e.target.value);
      });
    }

    if (scrollTopBtn) {
      scrollTopBtn.addEventListener('click', () => {
        clearSavedScrollPosition();
        window.scrollTo({ top: 0, behavior: 'smooth' });
      });
    }

    window.addEventListener('scroll', () => {
      if (isRestoringScroll) return;
      clearTimeout(scrollSaveTimer);
      scrollSaveTimer = setTimeout(saveScrollPosition, 120);
    }, { passive: true });

    window.addEventListener('pagehide', saveScrollPosition);

    // ==========================================
    // KEYBOARD SHORTCUT
    // ==========================================

    document.addEventListener('keydown', function (e) {

      if (
        e.key === '/' &&
        !e.ctrlKey &&
        !e.metaKey &&
        !e.altKey &&
        document.activeElement !== searchInput
      ) {
        e.preventDefault();
        searchInput.focus();
      }

      // Escape clears search and ?search= URL param
      if (e.key === 'Escape' && document.activeElement === searchInput) {
        searchInput.value = '';
        applySearchFilter('', true);
        searchInput.blur();
      }

    });

  });
  </script>

</body>
</html>
"""

    return html


def main():

    print("🎮 Sega Saturn Games Grid Generator")
    print("=" * 50)
    print(f"⚙️  INCLUDE_MISSING_COVERS = {INCLUDE_MISSING_COVERS}")

    missing_exact, missing_compact = load_missing_cover_ids(MISSING_COVERS_FILE)
    json_file = resolve_json_file()
    games = load_games_data(
        json_file,
        missing_exact,
        missing_compact,
        include_missing=INCLUDE_MISSING_COVERS,
    )

    if not games:
        return

    print("🔄 Generating grid website...")

    html_content = generate_html(games)

    with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"✅ Website generated: {OUTPUT_HTML}")

    with_covers = sum(1 for g in games if has_real_cover_image(g))

    print("\n📊 Statistics:")
    print(f"   - Total displayed games: {len(games)}")
    print(f"   - With covers: {with_covers}")


if __name__ == "__main__":
    main()
