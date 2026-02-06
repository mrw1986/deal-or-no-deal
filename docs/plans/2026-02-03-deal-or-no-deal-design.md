# Deal or No Deal - Browser Game Design

## Overview
Full TV show recreation as a single-file browser game with two visual themes (Classic TV Show and Retro Arcade), all synthesized audio via Web Audio API, and zero external dependencies.

## Tech Stack
- Single `index.html` file with inline CSS and JS
- Vanilla HTML/CSS/JS, no frameworks
- Web Audio API for synthesized sounds
- No external resources — works offline from filesystem

## Game Format
- 26 briefcases with authentic TV show values ($0.01 to $1,000,000)
- 9 rounds: open 6, 5, 4, 3, 2, 1, 1, 1, 1 cases per round
- Banker offer after each round using expected value algorithm
- Final swap-or-keep option
- Full game state machine: Title > Case Selection > Rounds > Banker Offer > Final Reveal > Game Over

## Briefcase Values
$0.01, $1, $5, $10, $25, $50, $75, $100, $200, $300, $400, $500, $750, $1K, $5K, $10K, $25K, $50K, $75K, $100K, $200K, $300K, $400K, $500K, $750K, $1M

## Banker Algorithm
- Expected value = average of remaining case values
- Multiplier per round: ~[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
- Random variance of +/-5%
- Offer = EV x multiplier, rounded to nearest dollar

## Theme: Classic (TV Show)
- Deep navy/black background, gold (#FFD700) accents, white text, red high-stakes accents
- 3D-style gold briefcases in two rows (13+13) on a stage
- Value board: two side columns, gold for in-play, dim red strikethrough for eliminated
- Banker as dark silhouette with phone ring animation
- Host dialogue with typewriter narration
- Sine/triangle wave synthesized sounds

## Theme: Retro (Arcade)
- Black background with neon colors (cyan, magenta, green, pink, yellow)
- CRT scanline overlay effect
- Pixel-style monospace font
- Neon-glow briefcases with pixel particle explosions
- ASCII/pixel-art banker as skull/robot villain
- Arcade leaderboard-style value board with glitch animations
- Screen shake, pixel dissolve transitions, blinking text
- Square wave chiptune 8-bit sounds

## Audio (Web Audio API, no files)
- Briefcase open: percussive click-whoosh
- Low value revealed: upbeat chime
- High value revealed: dramatic descending tone
- Phone ringing: telephone oscillator pattern
- Banker offer counter: rapid ticking
- Deal accepted: triumphant fanfare chord
- No Deal: bold dramatic sting
- Final reveal: drum roll + outcome fanfare or wah-wah
- Background ambiance: low hum with tension swells
- Button hover: soft tick
- Title screen: game show intro jingle
- Mute/volume toggle available

## Layout & UX
- Responsive flexbox/grid, min width ~768px
- localStorage for theme preference
- Round indicator, smooth CSS transitions
- Deal/No Deal buttons only during offer phase
- Swap-or-keep in final round
- Game over: winnings, case value, best offer, play again
