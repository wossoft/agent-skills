# Capture Presets & Output Guide

Default dimensions, framing modes, and format choices when the user does not specify exact parameters.

## Preset Matrix

| Use Case | Framing Mode | Viewport (`width x height`) | `scale` | `type` | Notes |
| --- | --- | --- | --- | --- | --- |
| Product Hero / Main App UI | `viewport` | `1440 x 900` | `device` | `png` | Standard desktop showcase; keeps dense UI crisp |
| Feature / Dashboard Screen | `viewport` | `1280 x 800` | `device` | `png` | Slightly tighter framing so cards and text read larger |
| Focused Component / Panel | `element` | `1440 x 900` | `device` | `png` | Resize viewport first so desktop layout applies, then target element |
| Docs / Changelog Inline Shot | `element` or `viewport` | `1200 x 750` | `device` or `css` | `webp` / `png` | Use `webp` for lightweight web docs, `png` for lossless UI text |
| OG / Social Preview | `viewport` | `1200 x 630` | `css` | `png` or `jpeg` | Use `css` when exact `1200x630` pixel output is required |
| Mobile Web View | `viewport` | `390 x 844` | `device` | `png` | Verify mobile responsive nav/drawers after resize |
| Full Landing Page | `fullPage: true` | `1440 x 900` | `css` | `png` or `webp` | Avoid `device` on very tall pages if file size spikes |

## Choosing `scale`: `"device"` vs `"css"`

- **`"device"` (HiDPI / Retina)**: Produces sharper text, icons, and 1px borders. Note that saved image dimensions equal `viewport × window.devicePixelRatio` (for example, `1440×900` at DPR 2 outputs `2880×1800` px).
- **`"css"` (1:1 CSS pixels)**: Output dimensions match the requested viewport (`1440×900` outputs `1440×900` px). Prefer `"css"` when the user asks for an exact final pixel size (such as `1200×630`) or when capturing very tall `fullPage` pages.

### Playwright MCP `dpr = 1` Pitfall

Playwright MCP launches with `devicePixelRatio = 1` by default, so passing `scale: "device"` alone still outputs `1x` pixels. For true `2x` Retina renders, configure `deviceScaleFactor: 2` via `@playwright/mcp --config ./playwright-mcp.json` (or combine it with `userDataDir` as shown in [auth-session.md](auth-session.md)):

```json
{
  "browser": {
    "contextOptions": {
      "deviceScaleFactor": 2
    }
  }
}
```

If you cannot change the MCP config in the current session, use the in-session `2x` viewport + `html { zoom: 2 !important; }` fallback in [dom-staging.md](dom-staging.md).

## Choosing `type`: `"png"` vs `"webp"` vs `"jpeg"`

- **`png`** (default): Lossless, crispest edges on SaaS typography, thin borders, and charts. Always use `png` for UI product shots unless smaller file size is requested.
- **`webp`**: Best balance for landing-page assets and docs where smaller file size matters while keeping UI edges cleaner than JPEG.
- **`jpeg`**: Use only when explicitly requested or for photo-heavy landing sections; avoid for small UI text due to compression ringing.
