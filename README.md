<div align="center">

# 🎬 cine-sleuth

**An agent skill that finds where a movie still was shot, how the camera stood, and what the spot looks like today — built on [geo-sleuth](https://github.com/Oldcircle/geo-sleuth).**

<p align="center">
  <a href="README.md"><img alt="English" src="https://img.shields.io/badge/English-1f6feb?style=flat-square"></a>
  <a href="README.zh-CN.md"><img alt="Simplified Chinese" src="https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-dbeafe?style=flat-square"></a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-yellow.svg"></a>
  <a href="https://www.python.org/downloads/"><img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-blue.svg"></a>
  <a href="https://agentskills.io"><img alt="Agent Skill: SKILL.md" src="https://img.shields.io/badge/Agent%20Skill-SKILL.md-8A2BE2.svg"></a>
  <a href="https://github.com/Oldcircle/geo-sleuth"><img alt="Built on: geo-sleuth" src="https://img.shields.io/badge/Built%20on-Oldcircle%2Fgeo--sleuth-f29441.svg"></a>
  <a href="CONTRIBUTING.md"><img alt="PRs welcome" src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg"></a>
</p>

<p align="center">
  <b>Works with</b><br>
  <a href="https://code.claude.com/docs/en/skills"><img alt="Claude Code" src="https://img.shields.io/badge/Claude%20Code-D97757?style=for-the-badge&logo=claude&logoColor=white"></a>
  <a href="https://developers.openai.com/codex/skills"><img alt="Codex" src="https://img.shields.io/badge/Codex-000000?style=for-the-badge"></a>
  <a href="https://cursor.com/docs/skills"><img alt="Cursor" src="https://img.shields.io/badge/Cursor-000000?style=for-the-badge&logo=cursor&logoColor=white"></a>
  <a href="https://geminicli.com/docs/cli/skills/"><img alt="Gemini CLI" src="https://img.shields.io/badge/Gemini%20CLI-1A73E8?style=for-the-badge&logo=googlegemini&logoColor=white"></a>
  <a href="https://opencode.ai/docs/skills/"><img alt="OpenCode" src="https://img.shields.io/badge/OpenCode-211E1E?style=for-the-badge&logo=opencode&logoColor=white"></a>
  <a href="https://docs.github.com/en/copilot/concepts/agents/about-agent-skills"><img alt="GitHub Copilot" src="https://img.shields.io/badge/GitHub%20Copilot-000000?style=for-the-badge&logo=githubcopilot&logoColor=white"></a>
  <br><sub>…and MiniMax Code, DeepSeek Harness, or any other agent that reads <code>SKILL.md</code> and runs shell commands.</sub>
</p>

<img src="docs/hero.png" width="880" alt="From a scene to a matched Street View pose and satellite view wedge">

*Clean the frame. Check film records. Align local Street View or Baidu panorama tiles with RootSIFT + DINOv2. Pass the set-vs-location gate. Emit a bilingual check-in card — zero API keys.*

</div>

---

## Quick start

Copy or install the `cine-sleuth` folder into your agent's skills directory (see [Installation](#installation)), verify your setup once, and hand your agent a movie screenshot:

```bash
uv run scripts/doctor.py --network     # verify tools, browser, Wikipedia, Wikidata, GSV, Baidu & Esri
uv run tests/test_cine_sleuth.py       # 22 offline unit tests (no network required)
```

Then ask your agent:

> where was this movie scene shot, how did the camera stand, and what does it look like now?

The agent reads `SKILL.md`, runs the scripts, and returns the filming place, camera position and angle, a then/now comparison, sun and golden-hour windows, and a printable check-in card (`card.jpg`) — or an honest statement that the frame is a studio set, VFX composite, or outside street-view coverage.

## Why cine-sleuth

- **One movie screenshot, one check-in card.** Hand your agent a still you captured from a film; get back where to stand, which bearing to face, the 35 mm equivalent focal length, when the light matches, and a satellite view wedge.
- **Built directly on [Oldcircle/geo-sleuth](https://github.com/Oldcircle/geo-sleuth).** The complete upstream `geo-sleuth` skill is vendored unmodified under `vendor/geo-sleuth/`, giving `cine-sleuth` full access to its evidence board, OSM corridors, DEM skylines, 3D landmark resection (`pose.py`), satellite tiles, and region packs while adding a dedicated cinema layer on top.
- **Set-vs-location discipline.** A film still is never assumed to be a real street. `setgate.py` weighs production records, frame cues, and today's geometry to separate real locations, studio sets, VFX, and hybrid rooftop/backlot shots before any coordinate is printed.
- **Works across decades, colour grades, murals, and mainland China.** Both Google Street View (with legacy 2008–2013 tile-padding trimming) and Baidu Panoramas (local `qt=pdata` tile stitching + underground tunnel filtering) re-project locally. Fast RootSIFT + closed-form homography runs first; when age, dusk, snow, or new murals break pixel gradients, a lazy DINOv2 dense-patch RANSAC fallback steps in under strict anti-false-positive gates.
- **Honest when street view stops.** Pedestrian courtyards, steps, gardens, and overlooks are never fabricated into fake road coordinates: `cine-sleuth` supports 3D control-point resection (`vendor/geo-sleuth/scripts/pose.py`) and modern reference-photo comparison (`thennow.py --now-photo`).
- **Every number points at a file.** Zero API keys, zero accounts, zero paid services; bilingual English/Chinese check-in cards (`--lang auto|en|zh`).

## Cases

To respect film copyrights (Rule 7 in `SKILL.md`), the visual cases committed in `docs/` use **public-domain classic film stills** and **Creative Commons photographs** from Wikimedia Commons. Real-world tests on modern copyrighted films are reported as numerical metrics in [Benchmarks](#benchmarks) without redistributing studio frames.

<table>
<tr>
<td width="33%" align="center"><a href="#1-us-163-monument-valley-full-solved-pipeline"><img src="docs/cases/01-monument-thumb.jpg" alt="US-163 highway looking toward Monument Valley buttes"></a></td>
<td width="33%" align="center"><a href="#2-charade-1963-palais-royal-colonnade-paris"><img src="docs/cases/02-charade-thumb.jpg" alt="Audrey Hepburn under the Palais-Royal colonnade at night in Charade (1963)"></a></td>
<td width="33%" align="center"><a href="#3-safety-last-1923-908-s-broadway-los-angeles"><img src="docs/cases/03-safety-last-thumb.jpg" alt="Harold Lloyd hanging from the clock above South Broadway in Safety Last! (1923)"></a></td>
</tr>
<tr>
<td><b>1 · US-163 Monument Valley</b><br><sub>Full Street View pose solve + satellite wedge + EN/ZH check-in cards.</sub></td>
<td><b>2 · Charade (1963, PD)</b><br><sub>Night courtyard still → honest <code>uncovered</code> gate + <code>--now-photo</code> comparison.</sub></td>
<td><b>3 · Safety Last! (1923, PD)</b><br><sub>Academy 1.37 B&amp;W scan → Wikipedia rooftop set record → <code>hybrid</code> verdict.</sub></td>
</tr>
<tr>
<td align="center"><b>231° / 74 mm · 37 inliers</b><br><sub>Utah, USA (20.1 s)</sub></td>
<td align="center"><b>Location · Uncovered (29.6 m)</b><br><sub>Palais-Royal, Paris</sub></td>
<td align="center"><b>Hybrid (Rooftop Set + Real Street)</b><br><sub>Downtown Los Angeles</sub></td>
</tr>
</table>

### 1. US-163 Monument Valley (full solved pipeline)

An open-license photograph of *Forrest Gump Point* on US Route 163 (`File:Forrest Gump Point, Monument Valley, Utah.jpg`, CC BY-SA 4.0, Christian David) standing in for the 1994 highway scene to demonstrate the complete 8-step check-in flow without redistributing copyrighted footage.

**image → `still.py` → `film.py` (16 filming sentences) → `reframe.py` (20.1 s, 37 inliers) → `setgate.py` (`location`) → `card.py` (EN + ZH)**

| Step | Command & output | Result |
|---|---|---|
| **Clean & read** | `still.py clean` — 1280×720, 16:9, colour, light grain (`sigma 2.97`) | Clean frame |
| **Film facts** | `film.py id --title "Forrest Gump" --title "阿甘正传" --year 1994` | `Q134773`, IMDb `tt0109830`, 16 filming sentences (EN + ZH agree) |
| **Pose solve** | `reframe.py align --at 37.101468,-109.990844 --radius 150 --panos 8` | **20.1 s**, **37 RootSIFT inliers**, `37.101235, -109.991216`, heading **231°**, pitch **+1°**, hfov **28°** (**74 mm**), zoom **1.00**, capture `2025-09` |
| **Set gate** | `setgate.py --access public` | `location` (`geometry: agrees`, `visitable: True`) |
| **Light & card** | `lightmatch.py --pose align.json --tz America/Denver` + `card.py --lang en` / `--lang zh` | Sunrise/sunset + morning & evening golden hours, bilingual cards |

<div align="center">
<img src="docs/cases/01-monument-align.jpg" width="840" alt="Alignment sheet: input frame, best Street View match, 50/50 blend, and top panoramas"><br>
<sub>Alignment sheet (<code>align.jpg</code>): input scene, matched 2025-09 Street View, 50/50 blend, and distinct nearby panoramas.</sub><br><br>
<img src="docs/cases/01-monument-card-en.jpg" width="420" alt="English check-in card for US-163 Monument Valley"> <img src="docs/cases/01-monument-card-zh.jpg" width="420" alt="Chinese check-in card for US-163 Monument Valley"><br>
<sub>Native English (<code>--lang en</code>) and Simplified Chinese (<code>--lang zh</code>) check-in cards produced from the same JSON artifacts.</sub>
</div>

### 2. Charade (1963): Palais-Royal Colonnade, Paris

A **public-domain** 1963 theatrical frame of Audrey Hepburn under the Palais-Royal colonnade at night (`File:Charade 1963 Audrey Hepburn.jpg`, Wikimedia Commons, Public Domain).

- `still.py` strips the top/bottom letterbox bars (`20 px / 22 px`) and reads exact **1.85 flat widescreen**.
- `film.py` resolves `Charade (1963 film)` (`Q496266`, Dir. Stanley Donen, IMDb `tt0056923`) and extracts 17 Wikipedia production sentences confirming Paris location shooting + Studios de Boulogne interiors.
- `reframe.py` finds 10 panoramas around the palace, the nearest standing **29.6 m** outside the pedestrian courtyard, and returns 6 inliers (`unconfirmed`).
- `setgate.py` reads `nearest_pano_dist_m = 29.6 m` as **`uncovered`** (missing coverage, never misread as a contradiction), keeps verdict **`location`** (`visitable: True`), and `thennow.py --now-photo` pairs the 1963 night scene against a modern Wikimedia Commons photograph of the same colonnade (`File:Colonnade du Palais Royal.jpg`, CC BY-SA 4.0) while `card.py` honestly withholds a road coordinate.

<div align="center">
<img src="docs/cases/02-charade-card.jpg" width="660" alt="Check-in card for Charade (1963) Palais-Royal Colonnade"><br>
<sub>Honest pedestrian-courtyard card: coordinate withheld, site access &amp; daylight hours kept, modern colonnade reference photo paired.</sub>
</div>

### 3. Safety Last! (1923): 908 S Broadway, Los Angeles

A **public-domain** 1923 silent-era frame of Harold Lloyd hanging from the giant clock (`File:Safety Last (1923) sceenshot.jpg`, Wikimedia Commons, Public Domain).

- `still.py` trims the left pillarbox bar (`48 px`) and reads **Academy 1.37**, **black-and-white**, **strong film grain** (`sigma 7.22`).
- `film.py` resolves `Safety Last! (1923)` (`Q778755`, IMDb `tt0014429`) and quotes Wikipedia's Production section verbatim: *"The giant clock scene was filmed on the roof of Broadway Leasehold Building… with sets built on their roofs to match the facade of the main building."*
- `setgate.py` weighs both the built rooftop clock façade (`set ×3`) and the real 1923 South Broadway streetscape visible ten floors below (`location ×3`), returning **`hybrid`** so the check-in card tells fans the rooftop set was struck while pointing them to the real historic street view from the public sidewalk.

<div align="center">
<img src="docs/cases/03-safety-last-card.jpg" width="660" alt="Hybrid set-vs-location card for Safety Last! (1923)"><br>
<sub>The set gate catches hybrid rooftop sets so visitors are never told to look for a clock that was struck a century ago.</sub>
</div>

---

## Installation

### Manual install (works with every Agent Skill host)

```bash
git clone https://github.com/DonkeyKing01/cine-sleuth cine-sleuth
mkdir -p ~/.agents/skills ~/.claude/skills
cp -r cine-sleuth ~/.agents/skills/cine-sleuth
ln -s ~/.agents/skills/cine-sleuth ~/.claude/skills/cine-sleuth    # Claude Code
```

Keep the complete `cine-sleuth/` folder intact, including `vendor/geo-sleuth/`, `scripts/`, `references/`, and `tests/`.

| Agent | User-level skills dir | Project-level skills dir |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/` | `.claude/skills/` |
| [Codex](https://developers.openai.com/codex/skills) | `~/.agents/skills/` | `.agents/skills/` |
| [Cursor](https://cursor.com/docs/skills) | `~/.cursor/skills/` or `~/.agents/skills/` | `.cursor/skills/` or `.agents/skills/` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `~/.gemini/skills/` or `~/.agents/skills/` | `.gemini/skills/` or `.agents/skills/` |
| [OpenCode](https://opencode.ai/docs/skills/) | `~/.config/opencode/skills/` or `~/.agents/skills/` | `.opencode/skills/` or `.agents/skills/` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) | `~/.copilot/skills/` or `~/.agents/skills/` | `.github/skills/` or `.agents/skills/` |
| [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.md) | `~/.dsh/skills/` or `~/.agents/skills/` | `.dsh/skills/` or `.agents/skills/` |
| MiniMax Code | `~/.minimax/skills/` | — |

## How it works

`cine-sleuth` adds a film-domain workflow on top of `geo-sleuth`'s three-layer architecture: scripts collect facts, compute geometry and rank candidates; the model inspects the top visual sheets and decides.

```mermaid
flowchart LR
  A["Movie still"] --> B["still.py<br/>strip bars · mask subs/logos · format &amp; grain"]
  B --> C["intake.py (geo-sleuth) + film.py<br/>reverse search · OCR · Wikipedia &amp; Wikidata"]
  C --> D["geo-sleuth core<br/>board.py · poi.py · osm.py · tiles.py · sat_scan.py"]
  D --> E{"Street view<br/>covers spot?"}
  E -->|Yes| F["reframe.py (+ lazy _dino.py)<br/>Google / Baidu local tiles · RootSIFT + DINOv2"]
  E -->|No| G["pose.py / terrain.py (geo-sleuth)<br/>3D landmark resection · DEM skylines"]
  F --> H["setgate.py<br/>location · hybrid · studio-set · vfx"]
  G --> H
  H --> I["thennow.py<br/>historical vs latest capture · or --now-photo"]
  I --> J["lightmatch.py · card.py · route.py<br/>golden hour · EN/ZH check-in card · walking route"]
```

| Layer | Who | Tools |
|---|---|---|
| **Frame reading**: letterbox/white margins, subtitles, watermarks, aspect ratio, grain | Script measures, model reads | `still.py` |
| **Film facts**: title disambiguation, Wikidata IDs & P915/P840, cross-language Wikipedia filming sentences | Script | `film.py` |
| **Candidate place**: evidence board, OCR, reverse search, OSM, satellite CLIP scan, DEM skylines | Vendored `geo-sleuth` ranks, model judges | `vendor/geo-sleuth/scripts/*` |
| **Camera pose**: street-view alignment (Google/Baidu) or 3D landmark resection (`pose.py`) | Script searches, model verifies by eye | `reframe.py`, `_dino.py`, `vendor/.../pose.py` |
| **Set-vs-location gate**: weighs film records, frame cues, and geometry coverage | Script weighs, model supplies frame cues | `setgate.py` |
| **Then/now & delivery**: historical comparison, lighting windows, bilingual check-in card, multi-still route | Script | `thennow.py`, `lightmatch.py`, `card.py`, `route.py` |

## Toolbox

### Film-layer scripts (`scripts/`)

| What it does | Script |
|---|---|
| Local & network health diagnostics (tools, browser, Wikipedia, Wikidata, GSV, Baidu, Esri, DINOv2 cache) | `doctor.py` |
| Strip black/white screenshot margins, detect/mask subtitle bands (`--no-sub`), measure aspect ratio, colour, grain, pixel grid | `still.py` |
| Film ID with batch disambiguation, Wikidata P915/P840 facts, cross-language Wikipedia filming sentences, `films-at` SPARQL | `film.py` |
| Local equirectangular tile projection (Google + Baidu with tunnel filter & legacy padding trim), RootSIFT + homography recovery + `--focus` + `--film-year` | `reframe.py` |
| Lazy-loaded DINOv2 (`facebook/dinov2-small`) global + dense-patch RANSAC matcher for hard cross-decade/dusk/mural/snow stills | `_dino.py` |
| Real location vs studio set vs VFX vs hybrid gate (`nearest_pano_dist_m` coverage separation + `visitable_status`) | `setgate.py` |
| Historical vs latest street-view comparison + change map (with DINOv2 pair alignment) and pedestrian `--now-photo` mode | `thennow.py` |
| Matching sun-azimuth dates, sunrise/sunset, morning & evening golden hours (accepts `align.json` or `pose.py` JSON) | `lightmatch.py` |
| Bento-grid EN/ZH check-in card (`--lang auto|en|zh`): 3× vector compass/FOV dial, 24h daylight bar, confidence pills, scannable QR navigation (Amap + Google in mainland China; Google outside China) | `card.py` |
| Multi-still walking itinerary with unverified-pose filtering, adaptive satellite wedges, Google Maps & Amap links | `route.py` |
| End-to-end runner (`tools/run_case.sh`) and seeded random-still validation harness (`tools/random_stills.py`) | `tools/` |

### Vendored `geo-sleuth` core (`vendor/geo-sleuth/`)

Unmodified copy of [`Oldcircle/geo-sleuth`](https://github.com/Oldcircle/geo-sleuth) (`commit 4f62919`), supplying 20+ core geolocation tools: `intake.py`, `ocr.py`, `revimg.py`, `board.py`, `clues.py`, `regions.py`, `poi.py`, `gazetteer.py`, `osm.py`, `tiles.py`, `sat_scan.py`, `gsv.py`, `baidu_pano.py`, `match.py`, `sun.py`, `terrain.py`, `pose.py`, `geo.py`, `evidence.py`.

## Benchmarks

### 1. Real-movie 10-still stress test (copyrighted stills tested locally; not committed)

Before adding the lazy DINOv2 fallback, legacy GSV padding trim, and Baidu tunnel filter, pure RootSIFT solved **1 of 4** street-view-covered real film scenes. After upgrading, **4 of 4** solvable street scenes locked accurately with **0 false positives** across all negative/obstructed controls (full logs in [`VALIDATION.md`](VALIDATION.md)):

| # | Film still | Challenge | RootSIFT only | Hybrid RootSIFT + DINOv2 |
|---|---|---|---|---|
| 1 | *The Dark Knight* (2008), Chicago | 18y gap, legacy 2008 GSV, actor | 222 s, no 2008 then/now | **24 s (9.3×)**, SIFT locked + **2008→2026 change map (19%)** |
| 2 | *Forrest Gump* (1994), Monument Valley | 31y gap, bilingual subs, white margins | 13 inliers (rejected) | White margins stripped; **solved (`232° / +2° / 40°`, sim 0.84 / 43p) + 2008→2025 change map (8%)** |
| 3 | *Before Sunrise* (1995), Vienna | 30y gap, 2 foreground actors | 6 inliers (wrong building) | **Solved (`130° / 0°`, exact Zollamtssteg bridge + lion statue, sim 0.69 / 20p)** |
| 4 | *Joker* (2019), Bronx Stairs | +28° steep pitch, **painted rainbow mural** | 4 inliers (wrong brick wall) | **Solved (`278° / +28° / 89°`, Trekker stairs through mural, sim 0.70 / 36p)** |
| 5 | *Inception* (2010), Paris | Top 55% CGI folding sky | 7 inliers, 204 s | **Exact Rue Bouchut ranked #1** (`52 s` with `--focus`); conservatively unconfirmed |
| 6 | *Roman Holiday* (1953) `--now-photo` | 71y gap, colourised grain vs 2024 photo | 0 inliers | **Same landmark confirmed (sim 0.75 / 44p)**; parallax guard keeps clean unwarped sheet |
| 7 | *Roman Holiday* (1953) GSV *(negative)* | Pedestrian steps, no GSV | Unconfirmed | **Unconfirmed (`semantic_locked=False`) — 0 false positive** |
| 8 | *La La Land* (2016), Pasadena Bridge | Twilight + post-2016 wire fence | Unconfirmed | **Unconfirmed (sim 0.43) — honest** |
| 9 | Waibaidu Bridge *(Baidu, Shanghai)* | Baidu engine, embankment offset | 7 inliers + tunnel | **Surface roads only, #1 exact bridge**, honestly unconfirmed |
| 10 | *Crazy Stone* (2006) *(Baidu, Chongqing)* | Baidu engine, underground tunnels | 6/6 underground tunnels | **6/6 surface streets outside Luohan Temple**, honestly unconfirmed |

### 2. Operator & regression checks

| Check | Scope | Result |
|---|---|---|
| Baidu local tile solver (`qt=pdata`) | Shanghai North Suzhou Creek Rd truth `100°/0°/60°` & `250°/+5°/45°` | Recovered **`100°/0°/60°`** (1,347 inl, 28.7 s) & **`251°/+4°/45°`** (1,432 inl, 30.8 s) |
| Legacy 2008 GSV padding trim | May 2008 Chicago pano `240w8twzjMypFFbNHBIYUQ` (`3328×1664` in `4096×2048`) | North calibration inliers **242 → 1,646** (6.8×); zero black `zoom=4` renders |
| Offline test suite | `uv run tests/test_cine_sleuth.py` (clean-room directory) | **22 / 22 passed** (~1.1 s, zero network) |
| Cross-hemisphere & dual-engine render | Sydney `-33.8568,151.2153` (`lightmatch.py`, `film.py films-at`), `reframe.py render` (GSV + Baidu) | All passed cleanly |

## Requirements and setup

- **Python 3.10+**, [`uv`](https://docs.astral.sh/uv/), and **`curl`**. Each script declares minimal PEP 723 dependencies (`film.py` and `setgate.py` need zero third-party packages; `lightmatch.py` adds `tzdata` automatically on Windows; `still.py` includes `pillow-heif` for HEIC/AVIF screenshots).
- **Reverse image search**: local Google Chrome, with automatic fallback to Playwright Chromium (`uvx playwright install chromium`; Linux: `uvx playwright install --with-deps chromium`).
- **DINOv2 fallback (`_dino.py`)**: runs on CUDA → MPS → CPU (`GEO_DEVICE=cpu|cuda|mps` overrides). Loaded lazily only when RootSIFT falls below 15 inliers; pass `--matcher sift` to keep runs purely lightweight. Shares `~/.cache/huggingface` with vendored `match.py`.

Run setup diagnostics and offline tests from inside `cine-sleuth/`:

```bash
uv run scripts/doctor.py
uv run scripts/doctor.py --network
uv run tests/test_cine_sleuth.py
```

### Troubleshooting

| Symptom | Next step |
|---|---|
| `uv` or `curl` not found | Install the missing tool, reopen the terminal, rerun `scripts/doctor.py`. |
| Wikipedia or Wikidata rate-limits | Replies are cached for 7 days under `.cine-cache/wikipedia/`. Pass `--langs en` or retry after a brief pause. |
| Google Street View unavailable (mainland China) | `--engine auto` switches to Baidu Panoramas inside China automatically; pass `--engine baidu` to force it. |
| Underground tunnels returned in Chinese cities | Tunnels (`隧道`) are skipped by default; pass `--include-tunnels` only for tunnel scenes. |
| Pose fails on pedestrian steps / plazas / parks | Check `nearest_pano_dist_m` in `align.json`; switch to vendored `pose.py` / `terrain.py` for coordinates or `thennow.py --now-photo` for a visual comparison. |
| Foreground actors or CGI sky dominate the frame | Pass `--focus x0,y0,x1,y1` (full-frame inclusion mask) or `--skip x0,y0,x1,y1` measured from `still/frame_grid.jpg`. |
| Black satellite tiles on the check-in card | `card.py` and `route.py` automatically fall back from Google satellite tiles to Esri World Imagery. |

## Roadmap

- [ ] CI matrix running `tests/test_cine_sleuth.py` on Linux, macOS, and Windows
- [ ] Optional shot-boundary helper to extract candidate exterior frames from user-supplied local video clips
- [ ] Multi-city public-domain benchmark suite with end-to-end blind agent runs

## Contributing

Issues and pull requests are welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md). Keep `vendor/geo-sleuth/` unmodified (upstream fixes belong at [Oldcircle/geo-sleuth](https://github.com/Oldcircle/geo-sleuth)), never commit copyrighted movie stills into the repository, and verify every change with `uv run tests/test_cine_sleuth.py`.

## Acknowledgements

- **[`Oldcircle/geo-sleuth`](https://github.com/Oldcircle/geo-sleuth)** (MIT License, Copyright © 2026 Oldcircle) — the foundational photo-geolocation agent skill that `cine-sleuth` is built upon. Its complete core (`board.py`, `intake.py`, `gsv.py`, `baidu_pano.py`, `tiles.py`, `sun.py`, `terrain.py`, `pose.py`, `osm.py`, `sat_scan.py`, `match.py`, and region packs) is vendored unmodified under `vendor/geo-sleuth/`. See [`NOTICE.md`](NOTICE.md).
- **Wikipedia & Wikidata** contributors (CC BY-SA 4.0 / CC0) for film production facts and filming-location records.
- **OpenStreetMap** contributors (ODbL) and **Esri World Imagery** for open geographic context and fallback satellite tiles.
- **Meta AI (DINOv2)** and **OpenAI (CLIP)** for open vision backbones.
- **Documentation showcase media (`docs/`)**:
  - `File:Forrest Gump Point, Monument Valley, Utah.jpg` — Christian David, Wikimedia Commons ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).
  - `File:Charade 1963 Audrey Hepburn.jpg` — *Charade* (1963), Wikimedia Commons (**Public Domain**).
  - `File:Colonnade du Palais Royal.jpg` — Stockholm, Wikimedia Commons ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)).
  - `File:Safety Last (1923) sceenshot.jpg` — *Safety Last!* (1923), Wikimedia Commons (**Public Domain**).

## License

MIT License — see [`LICENSE`](LICENSE) and [`NOTICE.md`](NOTICE.md) (preserving both `Oldcircle` and `cine-sleuth` copyright notices).

<sub>**Responsible use:** Movie stills belong to their copyright holders — keep user-supplied stills local and never redistribute them. Respect private property, residents, and on-site photography rules when visiting any filming location.</sub>
