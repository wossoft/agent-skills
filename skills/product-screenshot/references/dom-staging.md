# DOM Staging Snippets

Ready-to-use `browser_evaluate` snippets (`() => { ... }`) for stabilizing, cleaning, and repairing local app layouts prior to `browser_take_screenshot`.

## 1. Visual readiness check

Run before staging to confirm fonts, visible images, and dimensions are settled:

```js
async () => {
  await document.fonts.ready;
  const brokenImages = [...document.images]
    .filter((img) => {
      const rect = img.getBoundingClientRect();
      return rect.width > 0 && rect.height > 0 && (!img.complete || img.naturalWidth === 0);
    })
    .map((img) => img.currentSrc || img.src || img.alt || '(unnamed img)');

  return {
    dpr: window.devicePixelRatio,
    viewport: { width: window.innerWidth, height: window.innerHeight },
    scroll: { width: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight },
    brokenImages,
  };
}
```

## 2. Reversible `#__shot-cleanup__` style helper

Upsert all temporary CSS overrides into one style element so they can be updated cleanly across QA iterations or removed afterward:

```js
(cssText) => {
  let style = document.getElementById('__shot-cleanup__');
  if (!style) {
    style = document.createElement('style');
    style.id = '__shot-cleanup__';
    document.head.appendChild(style);
  }
  style.textContent = cssText;
  return true;
}
```

Teardown after capture:

```js
() => {
  document.getElementById('__shot-cleanup__')?.remove();
  return true;
}
```

## 3. Base capture hygiene CSS

Include this block in `#__shot-cleanup__` to eliminate motion artifacts, carets, and scrollbars:

```css
*, *::before, *::after {
  animation-duration: 0s !important;
  animation-delay: 0s !important;
  transition-duration: 0s !important;
  transition-delay: 0s !important;
  caret-color: transparent !important;
}

html, body, * {
  scrollbar-width: none !important;
}
*::-webkit-scrollbar {
  display: none !important;
}
```

## 4. Common local-dev overlays & noisy widgets

Only append selectors verified against the live DOM (or safe framework overlay selectors that cannot match product UI):

```css
/* Next.js dev indicator & build watcher */
nextjs-portal,
#__next-build-watcher,
[data-nextjs-toast],
[data-nextjs-dev-tools-button] {
  display: none !important;
}

/* Vite error/HMR overlays */
vite-error-overlay {
  display: none !important;
}

/* TanStack / React Query / Router DevTools */
.tsqd-parent-container,
.TanStackRouterDevtools,
[data-tanstack-devtools] {
  display: none !important;
}

/* Vue / Nuxt DevTools */
#__vue-devtools-container__,
#nuxt-devtools-container {
  display: none !important;
}

/* Toast portals (Sonner, Radix) when stray dev alerts appear */
[data-sonner-toaster],
[data-radix-toast-viewport] {
  display: none !important;
}

/* Third-party chat / feedback bubbles */
#intercom-container,
#crisp-chatbox,
.drift-widget-container {
  display: none !important;
}
```

## 5. Layout repair patterns after hiding chrome

Hiding a sidebar or header with `display: none` often leaves empty grid tracks or fixed offsets. Inspect the parent container's computed styles first, then apply the matching repair inside `#__shot-cleanup__`:

- **CSS Grid shell with sidebar column**: collapse the template columns so main content fills the space:

```css
.app-shell {
  grid-template-columns: 1fr !important;
}
```

- **Fixed sidebar leaving left margin/padding on `<main>`**: reset the offset:

```css
aside.sidebar {
  display: none !important;
}
main.content {
  margin-left: 0 !important;
  padding-left: 24px !important;
  width: 100% !important;
  max-width: none !important;
}
```

- **Sticky/fixed top header or announcement banner**: remove top offset and reclaim height:

```css
header.top-nav {
  display: none !important;
}
main.content {
  padding-top: 24px !important;
  margin-top: 0 !important;
  min-height: 100vh !important;
}
```

- **Element capture clipping box-shadows or rounded borders**: wrap or pad the parent container temporarily, or capture a slightly wider ancestor with clean background:

```css
.target-card-wrapper {
  padding: 24px !important;
  background: #ffffff !important;
}
```

- **Toolbar button hidden without shifting siblings**: use `visibility: hidden !important` instead of `display: none !important` so adjacent buttons stay aligned.

- **shadcn/ui `SidebarInset` shell**: hide `[data-slot="sidebar"]` and `[data-slot="sidebar-inset"] > header`, clear the inset frame margins/radius, and force an opaque background on the captured `<main>` so element captures do not turn transparent:

```css
[data-slot="sidebar"],
[data-slot="sidebar-inset"] > header {
  display: none !important;
}
[data-slot="sidebar-inset"] {
  margin: 0 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
}
[data-slot="sidebar-inset"] > main {
  background-color: var(--background, #ffffff) !important;
}
```

## 6. Safe leaf-node text sanitization

When demo data or PII needs cleanup, replace `textContent` only on verified leaf elements (never overwrite `innerHTML`, and never mutate container elements that hold child markup):

```js
() => {
  const replacements = [
    ['[data-testid="user-email"]', 'alex@acme.dev'],
    ['[data-testid="api-key"]', 'sk_demo_••••••••42a9'],
  ];
  const changed = [];
  for (const [selector, nextText] of replacements) {
    const el = document.querySelector(selector);
    if (el && el.children.length === 0) {
      changed.push({ selector, from: el.textContent, to: nextText });
      el.textContent = nextText;
    }
  }
  return changed;
}
```

## 7. In-session 2x sharpness fallback (when DPR is 1)

When `window.devicePixelRatio === 1` and configuring `deviceScaleFactor: 2` in Playwright MCP is not an option yet, you can force Chromium to rasterize fonts and SVGs at `2x` pixel density in-session:

1. Call `browser_resize` with `2×` the logical viewport (for example, `2560 × 1600` for a `1280 × 800` desktop layout).
2. Add `zoom: 2` to `#__shot-cleanup__`:

```css
html {
  zoom: 2 !important;
}
```

**Caveats (verify in Visual QA):**
- `100vh` sections, `position: fixed` overlays, and third-party popover/chart tooltip coordinates can shift under CSS `zoom: 2`.
- If the layout distorts, drop `zoom: 2`, resize back to the `1x` viewport, and ask the user to enable `deviceScaleFactor: 2` in Playwright MCP config (see [presets.md](presets.md) and [auth-session.md](auth-session.md)).
