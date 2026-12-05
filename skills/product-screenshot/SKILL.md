---
name: product-screenshot
description: Capture clean, production-ready screenshots of locally developed web apps and landing pages using Playwright MCP only. Use when the user wants product UI renders, docs/changelog screenshots, or landing-page captures with irrelevant DOM hidden, focal areas isolated, controlled viewport size, theme emulation, png/jpeg/webp output, and visual self-QA. Not for decorative mockup frames/gradient backgrounds, visual regression test suites, or modifying app source code.
---

# Product Screenshot

Capture crisp, distraction-free product and landing-page screenshots directly from a running local app using Playwright MCP tools, with reversible DOM staging and visual self-QA.

## Scope & Guardrails

- **Pure Playwright MCP only.** Use Playwright MCP tools (`browser_navigate`, `browser_resize`, `browser_emulate_media`, `browser_snapshot`, `browser_evaluate`, `browser_take_screenshot`, and click/type/hover/wait tools). Do not require `browser_run_code_unsafe`, standalone Playwright scripts, or external image-processing binaries unless explicitly requested. If Playwright MCP is unavailable, stop and report it.
- **No decorative framing.** Output clean, raw screenshots only—do not wrap captures in device mockups, gradient backdrops, or synthetic browser chrome.
- **Never edit app source code.** Do not modify repository code to hide UI or fake data for a screenshot. Keep all staging ephemeral in the live browser DOM.
- **No credential guessing or auth bypass.** Rely on a persistent Playwright MCP browser profile (`--user-data-dir`) or an attached browser session (`--cdp-endpoint`) for authenticated pages—see [references/auth-session.md](references/auth-session.md). Never invent credentials or bypass auth; only submit a login form if the user explicitly supplies local dev test credentials or authorizes a dev-login button.
- **Reversible DOM staging.** Inject CSS overrides through a single `<style id="__shot-cleanup__">` element instead of calling `element.remove()`, which breaks Flex/Grid layouts and triggers React/Vue reconciliation errors.

## Workflow

### 1. Confirm the shot brief

Extract or confirm the capture parameters before navigating:

- **Target**: Local URL or route (e.g., `http://localhost:3000/dashboard`).
- **Framing mode**: `viewport`, `element` (isolated component/panel), or `full-page`.
- **Focus & cleanup**: Elements to isolate, hide (sidebars, banners, dev badges, toasts), or sanitize.
- **UI state & theme**: Tab/modal/hover state, `light` or `dark` theme.
- **Dimensions & scale**: Viewport `width x height` and `scale` (`"device"` vs `"css"`).
- **Output**: Format (`png`, `jpeg`, `webp`) and target filename.

Infer sensible defaults from [references/presets.md](references/presets.md). Ask only when a missing choice would materially change the shot.

### 2. Open & reach the target state

1. Check that the local dev server is reachable; if it is down, report it (confirm before starting any server).
2. Call `browser_resize` first so responsive breakpoints and layouts render at the target viewport.
3. Call `browser_emulate_media` to set `colorScheme` (`"light"` or `"dark"`) and `reducedMotion: "reduce"`. If the app controls theming via a DOM class or attribute (such as `.dark` or `data-theme`) rather than `prefers-color-scheme`, toggle its theme control or set it ephemerally.
4. Navigate with `browser_navigate`, then wait past any transient SPA auth/hydration splash (such as `"Verifying sign-in…"` or a loading shell) before inspecting via `browser_snapshot` or assuming an unauthenticated redirect.
5. **Handle login redirects (if unauthenticated)**:
   - With `--user-data-dir` or `--cdp-endpoint` configured, existing sessions usually load signed in automatically.
   - If the page redirects to a login screen or shows an unauthenticated state:
     - **Headed mode**: Pause and ask the user to sign in once inside the open browser window (the session persists in the profile), then continue once confirmed.
     - **Headless mode (or no persistent profile configured)**: Stop and point the user to [references/auth-session.md](references/auth-session.md) to configure `--user-data-dir` / `--cdp-endpoint` and sign in once.
     - **Explicit local dev credentials**: Only submit a login form automatically if the user explicitly provided local test credentials or authorized clicking a local dev-login button.
6. Use click/type/hover/wait tools to open the exact tab, panel, or populated state.

### 3. Wait for visual stability

Before staging or capturing, verify the view is settled using the readiness check in [references/dom-staging.md](references/dom-staging.md):

- Loading spinners, progress bars, and skeleton placeholders have finished rendering.
- `document.fonts.ready` has resolved so web fonts do not fall back to system fonts.
- Visible `<img>` elements satisfy `complete && naturalWidth > 0`.
- Check `window.devicePixelRatio` so you know whether the browser context renders at `2x` HiDPI or `1x` default before choosing capture scale.

### 4. Stage the DOM non-destructively

Inspect the DOM structure via `browser_snapshot` and targeted `browser_evaluate` queries before applying overrides. Inject base hygiene and targeted cleanup into `<style id="__shot-cleanup__">` (see [references/dom-staging.md](references/dom-staging.md)):

- **Base capture hygiene**: Freeze CSS `animation` and `transition` durations, set `caret-color: transparent`, and hide noisy scrollbars.
- **Local dev overlays**: Suppress framework dev indicators (Next.js, Vite, TanStack/React Query, Vue/Nuxt DevTools), stray toast portals, and chat widgets.
- **Hiding rules**:
  - Use `display: none !important` when removing outer chrome (sidebar, top banner, announcement bar) and pair it with parent CSS Grid/Flex or margin/padding fixes so the remaining content expands cleanly.
  - Use `visibility: hidden !important` when hiding an item inside a toolbar, header, or row where surrounding controls must keep their alignment.
- **Focus isolation ("keep only X")**: Prefer an `element` screenshot of the target container over hiding the entire rest of the page. Only hide surrounding chrome and frame within the viewport when a fixed viewport aspect ratio is required. Add temporary padding or a clean surface background via CSS if tight element bounds clip shadows or rounded corners.
- **Optional demo-text sanitization**: Only when requested or when obvious local PII/placeholder junk appears, update leaf-node `textContent` ephemerally and record every modified string for the final report.

### 5. Capture with exact dimensions & format

Check the active `browser_take_screenshot` parameter schema in your environment (for example, `target` vs `ref` across Playwright MCP versions):

- Always pass an explicit `filename` (avoid leaving stray `page-{timestamp}` files) and a matching `type` (`"png"`, `"jpeg"`, or `"webp"`).
- **Allowed output paths**: Playwright MCP restricts `browser_take_screenshot` writes to allowed workspace roots (the workspace root and `.playwright-mcp/`). Always pass a workspace-relative path or `.playwright-mcp/<name>.<ext>`; if the user asked for an external path (such as `/tmp/...` or `~/Desktop/...`), save into `.playwright-mcp/` first and move it after QA.
- **HiDPI sharpness (`dpr` check)**:
  - `scale: "device"` only produces 2x Retina pixels when `window.devicePixelRatio >= 2` (Playwright MCP defaults to `dpr = 1`). Use `scale: "css"` when exact 1:1 CSS-pixel output dimensions are required.
  - When `dpr === 1` and the user wants a crisp showcase/landing-page shot: prefer configuring `deviceScaleFactor: 2` in Playwright MCP config (see [references/presets.md](references/presets.md) and [references/auth-session.md](references/auth-session.md)). As an in-session zero-config fallback in Chromium, resize the viewport to `2×` target width/height and add `html { zoom: 2 !important; }` inside `#__shot-cleanup__` (see [references/dom-staging.md](references/dom-staging.md)), then verify in visual QA that `vh` units and fixed/popover layers did not distort; if layout breaks, revert to `1x` and tell the user how to enable `deviceScaleFactor: 2`.
- Never pass `fullPage: true` together with an element target/ref.
- If the user requests an option the MCP tool does not expose (such as custom JPEG/WebP compression quality, arbitrary DPR override, or post-capture cropping), state that MCP boundary clearly instead of guessing.

### 6. Visual self-QA (mandatory)

Read and visually inspect the saved image file before reporting completion:

- **Framing & clipping**: Shadows, borders, rounded corners, dropdowns, and tooltips are intact and balanced.
- **Cleanup leaks**: No dev tool badges, stray scrollbars, toast popups, blinking carets, or empty gutters left behind by hidden sidebars.
- **Render completeness**: Web fonts, SVG icons, charts/canvases, and images rendered fully with no skeleton loaders.
- **Output spec & sharpness**: File exists at the requested path in the requested format, proportions, and expected pixel dimensions; verify text and thin borders look crisp (never claim HiDPI/Retina output when captured at `1x` without `dpr >= 2` or verified `zoom: 2`).

If any defect appears, adjust the CSS staging or viewport and re-capture (up to 3 rounds). If an app layout constraint prevents clean capture without source changes, report the exact blocker.

### 7. Clean up & report

Remove `#__shot-cleanup__` via `browser_evaluate` (unless the user wants to continue iterating in the live tab), and remove temporary Playwright MCP artifacts (such as auto-generated `.playwright-mcp/page-*.yml` snapshots and an empty `.playwright-mcp/` folder) so `git status` stays clean. Then report:

- Saved file path(s) and format (`png` / `jpeg` / `webp`)
- Actual output pixel dimensions, framing mode (`viewport` / `element` / `full-page`), logical viewport, and effective scale (`2x` HiDPI vs `1x`)
- Summary of hidden/adjusted DOM elements and any sanitized demo copy
- Any remaining limitations or manual steps (such as local auth or configuring `deviceScaleFactor: 2`)
