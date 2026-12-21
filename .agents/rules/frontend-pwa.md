---
trigger: glob
globs: "app/static/**"
description: "Vanilla-JS PWA conventions: no build step, els map, escaping, caching, accessibility."
---

# Frontend & PWA Conventions

## No build step

- Plain HTML, CSS, and ES modules. Do not add frameworks, bundlers, or npm dependencies.
- `app.js` runs as a module loaded from `index.html`; all state lives in the top-level `state` object.

## DOM access

- Every element the script touches is registered once in the `els` map via `document.getElementById`.
- New HTML ids must match the `els` entries exactly; keep the two files in sync.
- Prefer event delegation on a stable container over attaching listeners during each render.

## Rendering safety

- Escape every dynamic value with `escapeHtml` before inserting into `innerHTML`; this includes API text, user notes, and references.
- Use `renderReflectionHtml` for companion prose and keep the existing markdown-lite behavior.
- Never interpolate raw file names, intentions, or journal notes into HTML.

## Networking & offline

- GET requests that should survive offline go through `cachedJson(url)`; mutations use plain `fetch`.
- Cache keys strip the `offline` parameter (`cacheKeyFor`) so a passage fetched online is available offline.
- Show the offline badge only when cached data was actually served.

## Accessibility & UX

- Interactive elements are real `<button>`/`<a>` elements with labels; tabs keep `role="tab"`, `aria-selected`, and roving `tabIndex`.
- Respect `prefers-reduced-motion` through the `html[data-reduced-motion]` setting.
- Feedback uses `showToast(...)`, never `alert()`.
- Dialogs use native `<dialog>` with `showModal()`/`close()`.

## PWA

- `manifest.json` and `sw.js` changes require bumping the service-worker `CACHE_NAME`.
- Keep the app installable: manifest icons, `start_url`, `scope`, and shortcuts must stay valid.
