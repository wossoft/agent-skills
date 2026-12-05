# Authenticated Sessions (Playwright MCP)

Keep login sessions persistent across agent runs without sharing passwords or bypassing auth.

## 1. Recommended: Persistent Browser Profile + 2x Retina (`--config`)

Point Playwright MCP at a JSON config file (`--config`) that sets a dedicated `userDataDir` outside your project repo and enables `deviceScaleFactor: 2` for crisp Retina captures. Cookies, `localStorage`, and `IndexedDB` survive across sessions:

```json
{
  "browser": {
    "isolated": false,
    "userDataDir": "/Users/<you>/.cache/playwright-mcp-profile",
    "contextOptions": {
      "deviceScaleFactor": 2
    }
  }
}
```

Register Playwright MCP with `--config`:

```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": [
        "@playwright/mcp@latest",
        "--config=/Users/<you>/.config/playwright-mcp.json"
      ]
    }
  }
}
```

*(If you only need persistent login without a config file, pass `--user-data-dir=/Users/<you>/.cache/playwright-mcp-profile` directly in `args`.)*

### One-time sign-in flow

1. Start Playwright MCP in headed mode (omit `--headless`).
2. Open the local app (for example, `http://localhost:3000`) and sign in manually once—this works with passwords, OAuth, SSO, QR codes, and MFA.
3. All future screenshot sessions using the same `--user-data-dir` start already authenticated, even if you later switch to headless mode.

> Keep the profile directory outside any repository (never commit browser profile folders or session tokens).

## 2. Alternative: Attach to an Existing Chrome Session (`--cdp-endpoint`)

If you already stay signed into your local app in Chrome, launch Chrome with remote debugging enabled and attach Playwright MCP:

```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": [
        "@playwright/mcp@latest",
        "--cdp-endpoint=http://localhost:9222"
      ]
    }
  }
}
```

## 3. When a Session Expires or Runs Headless

- **Headed mode**: Pause when redirected to `/login`, let the user sign in inside the visible browser window, then continue capturing—the refreshed session persists automatically in `--user-data-dir`.
- **Headless mode**: Stop and report that the session is unauthenticated. Ask the user to sign in once in headed mode against the same `--user-data-dir` (or attach via `--cdp-endpoint`), unless they explicitly provide local dev test credentials or authorize a local dev-login button.
