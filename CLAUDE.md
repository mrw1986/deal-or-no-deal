# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Deal or No Deal browser game — a self-contained, zero-dependency recreation of the TV show. The entire application is a single `index.html` file (~2,500 lines, 67KB) combining inline CSS, vanilla JavaScript, and HTML. No build system, no package manager, no frameworks.

## Running the Game

Open `index.html` directly in any modern browser. No server, build step, or installation required. Works offline from the filesystem.

## Architecture

### Single-File Structure

Everything lives in `index.html`:
- **Lines 7–1330**: CSS (theme definitions, layout, animations)
- **Lines 1331–1419**: HTML (game screens, overlays, UI structure)
- **Lines 1421–2505**: JavaScript (audio engine, game logic, event handlers)

### Game State Machine

Six phases control the game flow:
```
title → pickCase → playing → banker → swapOrKeep → gameOver
```

The core `state` object (line ~1670) tracks phase, cases, round progress, banker offers, and UI locks. Phase transitions happen through imperative function calls, not a reactive framework.

### Key Subsystems

**AudioEngine** (IIFE, lines 1425–1633): Encapsulated Web Audio API module. Synthesizes all sounds using oscillators — no audio files. Detects active theme to choose waveform type (sine/triangle for Classic, square for Retro).

**Theme System**: Two complete visual themes (Classic TV Show, Retro Arcade) via CSS classes on `<body>` (`theme-classic` / `theme-retro`). Theme preference persists in `localStorage` key `dond-theme`.

**Banker Algorithm** (line ~1985): `offer = expectedValue × roundMultiplier × variance`. Multipliers escalate from 0.1 to 0.9 across 9 rounds. Variance is ±5% random.

**Typewriter Dialogue**: Character-by-character text animation using `setInterval`, simulating game show host narration.

### Layout

CSS Grid with three columns: left value board | briefcase area (13×2 grid) | right value board. Uses `clamp()` for fluid responsive scaling. Minimum recommended width ~768px.

### Click Lock Pattern

`state.clickLock` prevents race conditions during async animations. Must be checked/set in `onCaseClick()` and released after animation sequences complete.

## Design Spec

`docs/plans/2026-02-03-deal-or-no-deal-design.md` contains the original design document with game format, banker algorithm details, theme specifications, and audio requirements.

## Browser Requirements

ES6+, Web Audio API, CSS Grid, CSS Custom Properties. Compatible with Chrome, Firefox, Safari, Edge (2020+). Uses `window.webkitAudioContext` fallback for older Safari.

## Key Constants

- `CASE_VALUES`: 26 authentic TV show values ($0.01 to $1,000,000)
- `ROUNDS`: [6, 5, 4, 3, 2, 1, 1, 1, 1] — cases to open per round
- `BANKER_MULTIPLIERS`: [0.1 to 0.9] — controls offer stinginess progression

## Deployment

Hosted on **Cloudflare Pages** at:
- **Production URL**: https://deal.mrw.one (custom domain)
- **Pages URL**: https://deal-or-no-deal-7hi.pages.dev

### Deploy Command

From the project root:
```bash
CLOUDFLARE_API_TOKEN='<token>' CLOUDFLARE_ACCOUNT_ID='e18645fc7dae73e8ee69b2db2987d784' npx wrangler pages deploy . --project-name=deal-or-no-deal
```

### Deployment Notes
- Use `npx wrangler pages deploy` — do NOT use the Cloudflare direct upload API (`POST /deployments`), as it silently uploads empty file content.
- The API token in the global CLAUDE.md starts with a `-` which breaks `curl -H` parsing. Use `python3 urllib` or wrangler with env vars instead.
- Project name: `deal-or-no-deal`, Account ID: `e18645fc7dae73e8ee69b2db2987d784`
- No build step needed — wrangler uploads the static files directly.

## Working with This Codebase

- No tests, linting, or CI exist. Changes are verified by manual browser testing.
- All DOM manipulation is vanilla (`appendChild`, `innerHTML`, event listeners).
- Async game flow uses `async/await` with a `sleep()` utility (Promise-based delay).
- The `shuffle()` function uses Fisher-Yates algorithm for case value assignment.
- CSS animations use both `@keyframes` and the Web Animations API (`element.animate()`) for particle effects.
- Retro theme generates an 80-star starfield and CRT scanline overlay dynamically.
