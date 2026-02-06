#!/usr/bin/env python3
"""
Generate all SFX and voice MP3 files for Deal or No Deal using ElevenLabs API.

Usage:
    python generate-audio.py                    # Generate all missing files
    python generate-audio.py --dry-run          # List what would be generated
    python generate-audio.py --sfx-only         # Only generate SFX
    python generate-audio.py --voice-only       # Only generate voice lines
    python generate-audio.py --only-missing     # Skip existing files (default)
    python generate-audio.py --force            # Regenerate everything
    python generate-audio.py --voice-id ID      # Override voice selection
"""

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
AUDIO_DIR = os.path.join(PROJECT_DIR, "audio")
SFX_DIR = os.path.join(AUDIO_DIR, "sfx")
VOICE_DIR = os.path.join(AUDIO_DIR, "voice")

API_KEY = os.environ.get("ELEVENLABS_API_KEY", "sk_99659545867285bdecfdb437bb9a404c684dba1731d05773")
DEFAULT_VOICE_ID = "aaHNjm7ksE1iw31dNOq5"  # "Phoenix - Smooth, Charming and Rich"
TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
SFX_URL = "https://api.elevenlabs.io/v1/sound-generation"

MAX_RETRIES = 3
RETRY_BACKOFF = 2  # exponential backoff base in seconds
RATE_LIMIT_SLEEP = 1.0  # seconds between API calls

# ── SFX definitions ──────────────────────────────────────────────────────────

SFX_ITEMS = [
    {
        "key": "briefcase-open",
        "prompt": "Short percussive briefcase click and latch opening, metallic",
        "duration": 1.0,
        "tier": 1,
    },
    {
        "key": "low-value-reveal",
        "prompt": "Bright ascending three-note chime, positive game show reveal",
        "duration": 1.5,
        "tier": 1,
    },
    {
        "key": "high-value-reveal",
        "prompt": "Dramatic descending three-note sting, tense game show moment",
        "duration": 2.0,
        "tier": 1,
    },
    {
        "key": "phone-ring",
        "prompt": "Vintage telephone ringing, old-fashioned rotary phone, 3 rings",
        "duration": 3.0,
        "tier": 2,
    },
    {
        "key": "offer-tick",
        "prompt": "Single short digital tick sound, electronic counter beep",
        "duration": 0.5,
        "tier": 2,
    },
    {
        "key": "deal-accepted",
        "prompt": "Triumphant four-note ascending fanfare, game show celebration",
        "duration": 3.0,
        "tier": 2,
    },
    {
        "key": "no-deal",
        "prompt": "Bold dramatic buzzer sting, game show rejection, short punchy",
        "duration": 1.5,
        "tier": 2,
    },
    {
        "key": "big-win",
        "prompt": "Exciting ascending victory melody, game show jackpot with confetti",
        "duration": 4.0,
        "tier": 2,
    },
    {
        "key": "small-win",
        "prompt": "Sad descending wah-wah trombone, humorous disappointment",
        "duration": 2.5,
        "tier": 2,
    },
    {
        "key": "drum-roll",
        "prompt": "Suspenseful snare drum roll building tension, game show reveal",
        "duration": 3.0,
        "tier": 2,
    },
    {
        "key": "button-hover",
        "prompt": "Very short soft UI click, subtle button feedback",
        "duration": 0.5,
        "tier": 1,
    },
    {
        "key": "title-jingle",
        "prompt": "Game show opening theme jingle, exciting brass and strings",
        "duration": 5.0,
        "tier": 1,
    },
    {
        "key": "ambience-loop",
        "prompt": "Low atmospheric studio ambience, subtle tension hum, game show",
        "duration": 10.0,
        "tier": 1,
    },
    {
        "key": "tension-swell",
        "prompt": "Rising tension orchestral swell, building suspense, crescendo",
        "duration": 2.0,
        "tier": 2,
    },
]

# ── Voice line definitions ───────────────────────────────────────────────────

VOICE_ITEMS = [
    # ── Static lines ─────────────────────────────────────────────────────────
    {"key": "pick-your-case", "text": "Choose your briefcase! This will be YOUR case for the entire game.", "tier": 1},
    {"key": "banker-calling-1", "text": "The banker is calling!", "tier": 2},
    {"key": "banker-calling-2", "text": "Hold on, the banker wants to talk!", "tier": 2},
    {"key": "banker-calling-3", "text": "It's the banker! Pick up the phone!", "tier": 2},
    {"key": "no-deal-1", "text": "NO DEAL! The game continues!", "tier": 2},
    {"key": "no-deal-2", "text": "No deal! You're staying in the game!", "tier": 2},
    {"key": "no-deal-3", "text": "No deal! Bold move, let's keep going!", "tier": 2},
    {"key": "deal-accepted-1", "text": "DEAL! You've accepted the banker's offer!", "tier": 2},
    {"key": "deal-accepted-2", "text": "Deal! Locking it in!", "tier": 2},
    {"key": "deal-accepted-3", "text": "You took the deal! Smart or risky? Let's find out!", "tier": 2},
    {"key": "final-round", "text": "Final round! You can swap your case, or keep it.", "tier": 2},
    {"key": "you-swapped", "text": "You swapped! Let's see what you've won!", "tier": 2},
    {"key": "you-kept", "text": "You're keeping your case! Let's see what's inside!", "tier": 2},
    {"key": "lets-go", "text": "Let's go!", "tier": 2},

    # ── Round start variants (3 per round count) ─────────────────────────────
    {"key": "open-6-cases-1", "text": "Open six briefcases this round!", "tier": 2},
    {"key": "open-6-cases-2", "text": "Six cases to open! Let's see what's hiding!", "tier": 2},
    {"key": "open-6-cases-3", "text": "Round one! Six briefcases, here we go!", "tier": 2},
    {"key": "open-5-cases-1", "text": "Open five briefcases!", "tier": 2},
    {"key": "open-5-cases-2", "text": "Five briefcases! The pressure is building!", "tier": 2},
    {"key": "open-5-cases-3", "text": "Five to open! What's it gonna be?", "tier": 2},
    {"key": "open-4-cases-1", "text": "Open four briefcases!", "tier": 2},
    {"key": "open-4-cases-2", "text": "Four cases this round! Choose wisely!", "tier": 2},
    {"key": "open-4-cases-3", "text": "Four briefcases to go! Every pick matters!", "tier": 2},
    {"key": "open-3-cases-1", "text": "Open three briefcases!", "tier": 2},
    {"key": "open-3-cases-2", "text": "Three briefcases! Every one counts now!", "tier": 2},
    {"key": "open-3-cases-3", "text": "Just three this round! Make them count!", "tier": 2},
    {"key": "open-2-cases-1", "text": "Open two briefcases!", "tier": 2},
    {"key": "open-2-cases-2", "text": "Two cases to open! Big decisions ahead!", "tier": 2},
    {"key": "open-2-cases-3", "text": "Only two this round! The stakes are high!", "tier": 2},
    {"key": "open-1-case-1", "text": "Open one briefcase!", "tier": 2},
    {"key": "open-1-case-2", "text": "Just one case! Make it count!", "tier": 2},
    {"key": "open-1-case-3", "text": "One briefcase! This one's gonna matter!", "tier": 2},

    # ── "N more to go" variants (3 per count) ────────────────────────────────
    {"key": "open-5-more-1", "text": "Five more to go!", "tier": 2},
    {"key": "open-5-more-2", "text": "Five left to open! Keep going!", "tier": 2},
    {"key": "open-5-more-3", "text": "Still five more! Pick another one!", "tier": 2},
    {"key": "open-4-more-1", "text": "Four more to go!", "tier": 2},
    {"key": "open-4-more-2", "text": "Four more! You're rolling!", "tier": 2},
    {"key": "open-4-more-3", "text": "Four left! Keep 'em coming!", "tier": 2},
    {"key": "open-3-more-1", "text": "Three more to go!", "tier": 2},
    {"key": "open-3-more-2", "text": "Three to go! Almost there!", "tier": 2},
    {"key": "open-3-more-3", "text": "Three more! The round's heating up!", "tier": 2},
    {"key": "open-2-more-1", "text": "Two more to go!", "tier": 2},
    {"key": "open-2-more-2", "text": "Two left! Getting close!", "tier": 2},
    {"key": "open-2-more-3", "text": "Just two more this round!", "tier": 2},
    {"key": "open-1-more-1", "text": "Just one more!", "tier": 2},
    {"key": "open-1-more-2", "text": "Last one this round! Make it good!", "tier": 2},
    {"key": "open-1-more-3", "text": "One more and the banker calls!", "tier": 2},

    # ── Case selection (26 files) ─────────────────────────────────────────────
    *[{"key": f"case-is-yours-{i:02d}", "text": f"Case number {i} is yours!", "tier": 2} for i in range(1, 27)],

    # ── Reactions — high value eliminated (10 variants) ───────────────────────
    {"key": "react-high-1", "text": "Oh no! That was a big one!", "tier": 2},
    {"key": "react-high-2", "text": "The banker is smiling right now!", "tier": 2},
    {"key": "react-high-3", "text": "That hurts! A big value off the board!", "tier": 2},
    {"key": "react-high-4", "text": "Ouch! You didn't want to see that go!", "tier": 2},
    {"key": "react-high-5", "text": "There goes a big one!", "tier": 2},
    {"key": "react-high-6", "text": "That's a tough one to lose!", "tier": 2},
    {"key": "react-high-7", "text": "Oh, the banker is loving this right now!", "tier": 2},
    {"key": "react-high-8", "text": "A big number just walked out the door!", "tier": 2},
    {"key": "react-high-9", "text": "That one stings! The board just shifted!", "tier": 2},
    {"key": "react-high-10", "text": "Wow, you did NOT want that to happen!", "tier": 2},

    # ── Reactions — low value eliminated (10 variants) ────────────────────────
    {"key": "react-low-1", "text": "Yes! That's what you want to see!", "tier": 2},
    {"key": "react-low-2", "text": "Great news! A small one off the board!", "tier": 2},
    {"key": "react-low-3", "text": "Fantastic! The big values are still in play!", "tier": 2},
    {"key": "react-low-4", "text": "That's exactly what you needed!", "tier": 2},
    {"key": "react-low-5", "text": "Beautiful! Keep those big numbers alive!", "tier": 2},
    {"key": "react-low-6", "text": "Small number, big relief!", "tier": 2},
    {"key": "react-low-7", "text": "The board is looking good for you!", "tier": 2},
    {"key": "react-low-8", "text": "Another little one gone! Love it!", "tier": 2},
    {"key": "react-low-9", "text": "That's music to your ears!", "tier": 2},
    {"key": "react-low-10", "text": "Your case is looking better and better!", "tier": 2},

    # ── Offer reactions (6 variants) ──────────────────────────────────────────
    {"key": "offer-strong-1", "text": "That's a strong offer from the banker!", "tier": 2},
    {"key": "offer-strong-2", "text": "Wow, the banker is feeling generous today!", "tier": 2},
    {"key": "offer-weak-1", "text": "The banker is being stingy with that one!", "tier": 2},
    {"key": "offer-weak-2", "text": "Come on, banker, you can do better than that!", "tier": 2},
    {"key": "offer-interesting-1", "text": "Interesting offer! What's it going to be?", "tier": 2},
    {"key": "offer-interesting-2", "text": "Now THAT is a tempting number! Deal or no deal?", "tier": 2},

    # ── End game — big win (3 variants) ───────────────────────────────────────
    {"key": "react-big-win-1", "text": "Incredible! What an amazing win!", "tier": 2},
    {"key": "react-big-win-2", "text": "You crushed it! Absolutely incredible!", "tier": 2},
    {"key": "react-big-win-3", "text": "What a champion! Take a bow!", "tier": 2},

    # ── End game — nice win (3 variants) ──────────────────────────────────────
    {"key": "react-nice-win-1", "text": "Not bad at all! A solid result!", "tier": 2},
    {"key": "react-nice-win-2", "text": "Hey, that's money in the bank! Well played!", "tier": 2},
    {"key": "react-nice-win-3", "text": "A respectable result! You should be proud!", "tier": 2},

    # ── End game — small win (3 variants) ─────────────────────────────────────
    {"key": "react-small-win-1", "text": "Well, better luck next time!", "tier": 2},
    {"key": "react-small-win-2", "text": "Sometimes the game gets you. Come back and try again!", "tier": 2},
    {"key": "react-small-win-3", "text": "It's not the jackpot, but hey, you played the game!", "tier": 2},

    # ── Special modes ─────────────────────────────────────────────────────────
    {"key": "special-mode-million-madness", "text": "Million Dollar Madness! The stakes just got insane!", "tier": 2},
    {"key": "special-mode-super-millions", "text": "Super Millions mode! Values go all the way to five million!", "tier": 2},
]


def api_request(url, data=None, headers=None, method="POST"):
    """Make an API request with retry logic."""
    if headers is None:
        headers = {}

    for attempt in range(MAX_RETRIES):
        try:
            if data is not None:
                if isinstance(data, dict):
                    data = json.dumps(data).encode("utf-8")
                    headers.setdefault("Content-Type", "application/json")
                req = urllib.request.Request(url, data=data, headers=headers, method=method)
            else:
                req = urllib.request.Request(url, headers=headers, method=method)

            with urllib.request.urlopen(req, timeout=120) as resp:
                return resp.read(), resp.status
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            if e.code == 429:
                wait = RETRY_BACKOFF ** (attempt + 1) * 2
                print(f"  Rate limited. Waiting {wait}s before retry {attempt + 1}/{MAX_RETRIES}...")
                time.sleep(wait)
                continue
            elif e.code >= 500:
                wait = RETRY_BACKOFF ** (attempt + 1)
                print(f"  Server error {e.code}. Waiting {wait}s before retry {attempt + 1}/{MAX_RETRIES}...")
                time.sleep(wait)
                continue
            else:
                print(f"  HTTP {e.code}: {body}")
                return None, e.code
        except Exception as e:
            wait = RETRY_BACKOFF ** (attempt + 1)
            print(f"  Error: {e}. Waiting {wait}s before retry {attempt + 1}/{MAX_RETRIES}...")
            time.sleep(wait)

    print(f"  Failed after {MAX_RETRIES} retries.")
    return None, 0


def generate_sfx(item, dry_run=False, force=False):
    """Generate a single SFX file."""
    filename = f"{item['key']}.mp3"
    filepath = os.path.join(SFX_DIR, filename)

    if os.path.exists(filepath) and not force:
        print(f"  [SKIP] {filename} (already exists)")
        return filepath

    if dry_run:
        print(f"  [DRY] Would generate SFX: {filename} — \"{item['prompt']}\" ({item['duration']}s)")
        return filepath

    print(f"  [GEN] SFX: {filename} — \"{item['prompt']}\"")

    payload = {
        "text": item["prompt"],
        "duration_seconds": item["duration"],
        "prompt_influence": 0.3,
    }

    headers = {
        "xi-api-key": API_KEY,
        "Content-Type": "application/json",
    }

    data, status = api_request(SFX_URL, data=payload, headers=headers)

    if data and status == 200:
        with open(filepath, "wb") as f:
            f.write(data)
        size_kb = len(data) / 1024
        print(f"         Saved {filename} ({size_kb:.1f} KB)")
        return filepath
    else:
        print(f"         FAILED to generate {filename}")
        return None


def generate_voice(item, voice_id, dry_run=False, force=False):
    """Generate a single voice line."""
    filename = f"{item['key']}.mp3"
    filepath = os.path.join(VOICE_DIR, filename)

    if os.path.exists(filepath) and not force:
        print(f"  [SKIP] {filename} (already exists)")
        return filepath

    if dry_run:
        print(f"  [DRY] Would generate voice: {filename} — \"{item['text']}\"")
        return filepath

    print(f"  [GEN] Voice: {filename} — \"{item['text']}\"")

    url = TTS_URL.format(voice_id=voice_id)

    payload = {
        "text": item["text"],
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.4,
            "similarity_boost": 0.75,
            "style": 0.8,
            "use_speaker_boost": True,
        },
    }

    headers = {
        "xi-api-key": API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }

    data, status = api_request(url, data=payload, headers=headers)

    if data and status == 200:
        with open(filepath, "wb") as f:
            f.write(data)
        size_kb = len(data) / 1024
        print(f"         Saved {filename} ({size_kb:.1f} KB)")
        return filepath
    else:
        print(f"         FAILED to generate {filename}")
        return None


def generate_manifest(results):
    """Generate audio-manifest.json mapping keys to file paths and load tiers."""
    manifest = {}

    for category in ["sfx", "voice"]:
        for key, info in results.get(category, {}).items():
            manifest[key] = {
                "path": info["path"],
                "tier": info["tier"],
                "category": category,
            }

    manifest_path = os.path.join(SCRIPT_DIR, "audio-manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    print(f"\nManifest written to {manifest_path} ({len(manifest)} entries)")

    # Also copy to project root for web access
    web_manifest_path = os.path.join(AUDIO_DIR, "manifest.json")
    with open(web_manifest_path, "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    print(f"Web manifest written to {web_manifest_path}")


def main():
    parser = argparse.ArgumentParser(description="Generate Deal or No Deal audio files")
    parser.add_argument("--dry-run", action="store_true", help="List what would be generated")
    parser.add_argument("--force", action="store_true", help="Regenerate all files")
    parser.add_argument("--sfx-only", action="store_true", help="Only generate SFX")
    parser.add_argument("--voice-only", action="store_true", help="Only generate voice lines")
    parser.add_argument("--voice-id", default=DEFAULT_VOICE_ID, help="ElevenLabs voice ID")
    parser.add_argument("--only-missing", action="store_true", default=True, help="Skip existing (default)")
    args = parser.parse_args()

    do_sfx = not args.voice_only
    do_voice = not args.sfx_only

    os.makedirs(SFX_DIR, exist_ok=True)
    os.makedirs(VOICE_DIR, exist_ok=True)

    results = {"sfx": {}, "voice": {}}
    total = 0
    generated = 0
    failed = 0

    if do_sfx:
        print(f"\n{'='*60}")
        print(f"  GENERATING SFX ({len(SFX_ITEMS)} files)")
        print(f"{'='*60}\n")

        for item in SFX_ITEMS:
            total += 1
            path = generate_sfx(item, dry_run=args.dry_run, force=args.force)
            if path:
                results["sfx"][item["key"]] = {
                    "path": f"audio/sfx/{item['key']}.mp3",
                    "tier": item["tier"],
                }
                if not args.dry_run and not (os.path.exists(os.path.join(SFX_DIR, f"{item['key']}.mp3")) and not args.force):
                    generated += 1
            else:
                failed += 1
            if not args.dry_run:
                time.sleep(RATE_LIMIT_SLEEP)

    if do_voice:
        print(f"\n{'='*60}")
        print(f"  GENERATING VOICE LINES ({len(VOICE_ITEMS)} files)")
        print(f"  Voice ID: {args.voice_id}")
        print(f"{'='*60}\n")

        for item in VOICE_ITEMS:
            total += 1
            path = generate_voice(item, args.voice_id, dry_run=args.dry_run, force=args.force)
            if path:
                results["voice"][item["key"]] = {
                    "path": f"audio/voice/{item['key']}.mp3",
                    "tier": item["tier"],
                }
                if not args.dry_run and not (os.path.exists(os.path.join(VOICE_DIR, f"{item['key']}.mp3")) and not args.force):
                    generated += 1
            else:
                failed += 1
            if not args.dry_run:
                time.sleep(RATE_LIMIT_SLEEP)

    # Always generate manifest (even in dry-run, from what exists on disk)
    # Build manifest from existing files + just-generated
    full_results = {"sfx": {}, "voice": {}}

    for item in SFX_ITEMS:
        fp = os.path.join(SFX_DIR, f"{item['key']}.mp3")
        if os.path.exists(fp):
            full_results["sfx"][item["key"]] = {
                "path": f"audio/sfx/{item['key']}.mp3",
                "tier": item["tier"],
            }

    for item in VOICE_ITEMS:
        fp = os.path.join(VOICE_DIR, f"{item['key']}.mp3")
        if os.path.exists(fp):
            full_results["voice"][item["key"]] = {
                "path": f"audio/voice/{item['key']}.mp3",
                "tier": item["tier"],
            }

    generate_manifest(full_results)

    print(f"\n{'='*60}")
    print(f"  SUMMARY")
    print(f"{'='*60}")
    print(f"  Total items: {total}")
    print(f"  SFX on disk: {len(full_results['sfx'])}/{len(SFX_ITEMS)}")
    print(f"  Voice on disk: {len(full_results['voice'])}/{len(VOICE_ITEMS)}")
    if failed:
        print(f"  FAILED: {failed}")
    print()


if __name__ == "__main__":
    main()
