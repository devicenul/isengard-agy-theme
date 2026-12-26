# Isengard (Orthanc & the Pits)

A paired **Light & Dark** Antigravity UI theme telling the two ages of Isengard — the peaceful, orchard-ringed fortress of Orthanc before Saruman's fall in Light mode, and the smoking, excavated forge-pits of the Two Towers in Dark mode.

| Light Mode (Before the Fall) | Dark Mode (The War-Pits) |
| :---: | :---: |
| ![Isengard — Light](docs/preview-light.jpg) | ![Isengard — Dark](docs/preview-dark.jpg) |

*Static previews — inside Antigravity, pale moths drift through Orthanc's sunlit gardens by day, while by night foundry smoke, embers, and circling crebain rise around the black tower.*

## What's Inside

- **Light Mode — Pre-War Ring of Isengard (`isengard-light`)** — Grounded stone parchment (`#ecece6`), obsidian-slate ink (`#1c2024`), woodland-pine primary (`#2a5c3d`), warm bronze code (`#6b4914`), and mountain-stream links (`#1b5678`).
  - Towering black obsidian spire of Orthanc encircled by lush ancient green trees, drifting mountain clouds, high gliding birds (Home), sunlit orchard pollen motes, and tiny pale moths fluttering through the gardens.
- **Dark Mode — Saruman's War-Pits (`isengard-dark`)** — Sooty obsidian (`#0b0c10`), ash-silver text (`#e4e7ee`), forge-ember orange primary (`#f26a21`), molten-gold inline code (`#f2cb80`), and storm-slate links (`#86bce6`).
  - Glowing orange-red subterranean forge vents pulsing asynchronously from the excavated caverns around Orthanc (softened on Chat), billowing dark foundry smoke and rising sparks into the storm sky, distant storm-sheet lightning behind Orthanc (Home), and tiny *crebain* crows circling Orthanc's four-horned pinnacle.

All color pairs pass WCAG 2.1 contrast checks automatically, all four SVGs stay under `400 KiB` (zero JS), and `@media (prefers-reduced-motion: reduce)` pauses every animation cleanly.

## How to Install

### Option 1: From a Release Zip (Easiest)

1. Download `isengard-theme.zip` from the [Releases](https://github.com/devicenul/isengard-agy-theme/releases) page — or grab all nine realms in one install with the [Middle-earth Theme Bundle (`devicenul/lotr-agy-theme`)](https://github.com/devicenul/lotr-agy-theme).
2. Unzip it into your Antigravity plugins folder so you end up with `~/.gemini/config/plugins/isengard/`.

### Option 2: Straight from This Repo

```bash
git clone https://github.com/devicenul/isengard-agy-theme.git
mkdir -p ~/.gemini/config/plugins/isengard
cp -r isengard-agy-theme/{plugin.json,README.md,themes,assets} ~/.gemini/config/plugins/isengard/
```

## Applying & Reverting

- **Apply:** Open **Plugins** in Antigravity, enable **Isengard**, and click **Apply** (or pick **Isengard** under **Settings > Appearance > Preset**).
- **Revert:** Switch back to `Default` under **Settings > Appearance > Preset**, or remove `~/.gemini/config/plugins/isengard/`.

## Tweaking & Rebuilding

Built deterministically with stdlib Python 3 — no external packages needed:

```bash
python3 -B tools/generate.py
```

This regenerates both theme JSONs and all four animated SVGs while enforcing WCAG contrast, XML well-formedness, and the `<= 400 KiB` SVG budget (identical to [CI](.github/workflows/build.yml)).
