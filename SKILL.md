---
name: cine-sleuth
description: Find where a movie still was shot, how the camera stood, and what the spot looks like today, for a fan who wants to visit it (movie still geolocation / filming location / 取景地 / 打卡 / 机位 / 今昔对比). Given a still or screenshot from a film, still.py cleans the frame (letterbox, subtitles, watermarks) and reads its format; the vendored geo-sleuth intake.py reverse-searches it; film.py turns the title into production facts from Wikipedia and Wikidata (with disambiguation and cross-language filming notes); reframe.py solves the camera position, heading, pitch and field of view by locally re-projecting street-view panorama tiles (Google or Baidu) with RootSIFT and closed-form homography recovery; setgate.py decides whether the frame is a real place, a studio set or effects work; thennow.py compares the still against historical and latest street-view captures (or a modern reference photo when street view does not cover the spot); lightmatch.py finds the dates and times that reproduce the still's light; card.py writes the check-in card. Use when the user shares a film still or screenshot and asks where it was shot / 拍摄地 / 取景地 / 机位 / 打卡 / what it looks like now / 和现在对比 / 今昔对比.
---

# cine-sleuth

Goal: from a still a fan screenshots, produce a **check-in card that holds up**: the place the frame was shot, the camera position and angle, and a then/now comparison — or a clear statement that the frame is a set and cannot be visited as a place.

Every claim points at a command that ran and a file it produced. The film's own account of itself is a lead; the frame and today's geometry have to agree with it.

> ${CLAUDE_SKILL_DIR} is the directory containing this SKILL.md. Claude Code substitutes it; in other agents run
> `export CLAUDE_SKILL_DIR=<absolute path of this directory>` first, or write the path out.

## Layers

| Layer | Who | Tools |
|---|---|---|
| Film facts: title, year, director, where the production says it shot | **Script** | `film.py` |
| Frame reading: format, colour, subtitles, watermarks, what is in the picture | **Script measures, you read** | `still.py` |
| Place: which city, which street, which building | **Vendored geo-sleuth** (scripts rank, you judge) | `vendor/geo-sleuth/scripts/*` |
| Camera pose: position, heading, pitch, field of view | **Script searches, you confirm** | `reframe.py` |
| Real place or set? | **Script weighs, you decide** | `setgate.py` |
| Then and now | **Script** | `thennow.py` |
| Card, light, route | **Script** | `card.py` `lightmatch.py` `route.py` |

## Hard rules

1. **No coordinate without a command.** A position, a heading, a radius appear in the answer only if a script in this session produced them. Otherwise write "unverified".
2. **A still is not a photograph of a place.** Sets, backlots, matte paintings, rear projection and digital extensions are normal in film. Run the gate (step 6) before promising a visit; a set can be interesting to visit, but the card has to say it is a set.
3. **The film's account is a lead.** "Filmed in Bangkok" does not make a Bangkok street the place in the frame. The frame's own geometry decides.
4. **"Now" is a capture date, not today.** Every street-view image or reference photo carries its capture date; put it next to the claim. The "then" image is the capture closest to the filming year, and the gap in years is printed.
5. **The solved position is the street-view car's position.** The film camera stood within a few metres of it unless the frame shows otherwise; `position_spread_m` is the lower bound on how well the position is pinned.
6. **Inliers rank, they do not prove.** Open the sheet and compare at least three invariant features (building outline, window rhythm, kerb line, ridge, pole positions) before stating a pose. A high count on a repetitive scene (arcades, escalators, brick) is not a match.
7. **The still belongs to its owners.** Keep it on this machine, show it small, credit it. Reverse image search uploads it to the search engines the user is using; say so once. Never publish a still.
8. **No trespass, no private homes.** If the spot is private, a residence, a working site or a closed set, the card stops at the nearest public point and says so. Do not direct anyone into a private garden to recreate a frame.
9. **A failed service blocks that route, not the investigation.** One search engine, one API or one street-view provider being down is normal. Use the next route, say which one you used, and never silently drop a step because it failed once.

## Flow

Steps 1–3 are cheap and often enough to name the film and the city. Do not skip step 6.
`references/worked-example.md` walks real stills through every step with commands and outputs.

### 1. Clean the still and read the frame

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/still.py clean still.jpg --out-dir still/ [--mask x0,y0,x1,y1 ...] [--sub-band y0,y1 | --no-sub]
```

`still/frame.jpg` is the frame without bars (subtitles kept, for reverse search and for the card),
`still/frame_match.jpg` has the subtitle band and masks painted flat, `still/frame_nosub.jpg` has the band
cropped away, `still/frame_grid.jpg` carries a clean round-interval pixel grid for reading off positions,
and `still/still.json` holds the measurements and `skip_boxes_frac`. The subtitle band is a proposal:
if it is wrong, pass `--sub-band y0,y1`, `--mask`, or `--no-sub` to turn it off.

Read the frame yourself and write down what is in it: buildings, street furniture, signs, vegetation, light
direction, and anything that could be a set (see `references/set-vs-location.md`).

### 2. Identify the film — several routes, in this order

```bash
uv run ${CLAUDE_SKILL_DIR}/vendor/geo-sleuth/scripts/intake.py still/frame.jpg --out-dir intake/
uv run ${CLAUDE_SKILL_DIR}/scripts/film.py id --title "<title>" [--title "<original title>"] [--year YYYY] --out film.json
```

- **Reverse image search** (`intake.py`, Baidu + Yandex through a local browser): a film still is usually
  indexed, so the title and often the scene fall out of it. If one engine refuses, the report says so and
  the other still runs.
- **Subtitles and signage**: `intake.md` lists the OCR text; a distinctive subtitle line identifies the
  film and the scene when the image search does not.
- **Keyword image search** (`vendor/geo-sleuth/scripts/revimg.py --query "<film> 剧照"`): useful when the
  film is known and the scene is not.
- **Your own web search**, in the film's language, for the scene, the actors and the location.
- **`film.py`** turns a title into facts: in one batch request per edition it looks up the title plus
  disambiguated variants (`Title (film)`, `Title (电影)`, `Title (YYYY film)`), validates Wikidata
  `is_film_type`, extracts director/colour/aspect ratio/IMDb/Douban/filming & story locations, and
  pulls filming sentences verbatim. When the winning language edition has fewer than three filming
  sentences, it automatically enriches from the companion `enwiki`/`zhwiki` sitelink. Replies are cached
  for a week under `.cine-cache/wikipedia/`.

### 3. Name the candidate place

Use the vendored geo-sleuth core exactly as its own SKILL.md says (`board.py`, `poi.py`, `osm.py`,
`tiles.py`, `sat_scan.py`, `match.py`): put every candidate on the board, rank by evidence, and do not
hand-pick. Film facts give the first candidates (a named street, a hotel, a bridge, a studio). A still that
shows a real skyline, a real street and a real sign is a location candidate; a still that shows a painted
sky and no street furniture is a set candidate. `film.py films-at` lists other films shot near a spot,
which is a cross-check on a place and a pleasant addition to a trip.

### 4. Solve the camera pose

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/reframe.py align still/frame.jpg --at <lat,lon> --radius 60 \
    --film-year YYYY --still-json still/still.json --out align.json
```

Both **Google Street View** and **Baidu Panoramas** (mainland China) are fetched once per panorama as
equirectangular tile images, trimmed of legacy black padding, calibrated to true north (and horizon pitch
on Baidu), and re-projected locally. Coarse search projects overlapping wide-angle tangent views, matches
with RootSIFT + RANSAC (with orientation and aspect-ratio sanity checks), recovers closed-form
`(heading, pitch, hfov)` proposals directly from each valid homography, and runs local refinement +
1° polish. When `--film-year YYYY` is passed and latest panoramas score below 20 inliers, the solver also
checks historical captures closest to the filming year.

- `--engine auto` (default) uses Baidu panoramas inside mainland China and Google everywhere else;
  `--engine gsv|baidu` forces one. Always state which engine and which capture date the pose rests on.
- `--matcher auto` (default) runs fast RootSIFT first and lazily invokes `_dino.py` (`facebook/dinov2-small`
  global + dense-patch RANSAC) only when RootSIFT falls below 15 inliers (decades of grain, dusk/night,
  snow, murals, CGI sky); `--matcher sift` keeps it purely lightweight.
- `--focus x0,y0,x1,y1` restricts matching to real architectural boxes inside the full frame (useful below a
  CGI sky or around large foreground actors) without shifting the optical centre; `--skip` excludes boxes.
- `--heading 120 --spread 40` narrows the arc; `--fov 20,35,50` guides the telephoto fallback; Baidu skips
  underground tunnels (`隧道`) by default unless `--include-tunnels` is passed.
- **When street view does not cover the camera** (steps, parks, waterfronts, mountain overlooks): use the
  vendored `geo-sleuth` geometric solvers (`board.py`, `pose.py solve` with ≥4 3D control points, or
  `terrain.py fit` for mountain skylines). `setgate.py`, `lightmatch.py`, `card.py`, and `route.py` accept
  `pose.py`'s solved JSON directly alongside `align.json` and label its provenance and 95% error radius.
- Outputs: `align.json`, `align.jpg` (still, best view, 50/50 blend, and top distinct panoramas), and
  `align_best_view.jpg`.

### 5. Confirm with your own eyes

Open `align.jpg`. Compare invariant features, not vehicles, signs or foliage. If the top pose is wrong,
look at the next ones; if all are wrong, the place is wrong or the frame is a set.

### 6. The gate: real place, set, or effects

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/setgate.py --film film.json --align align.json \
    --cue "what you see in the frame" --cue-side location|set|vfx --cue-weight 1|2|3 \
    [--geometry-contradicts] --access public|private|restricted|unknown --out setgate.json
```

The script weighs the film's account, your frame cues and today's geometry (using `nearest_pano_dist_m`
to separate missing street-view coverage `uncovered` from `unmatched` and explicit visual contradiction
`--geometry-contradicts`), and writes a verdict plus `visitable_status` (`yes | restricted | unknown | no`).
A verdict of `studio-set` or `vfx` ends the search for a coordinate; the card then names what a visitor
can actually see.

### 7. Then and now

**Street-view mode** (when a pose solved with ≥ 15 inliers):

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/thennow.py still/frame.jpg --pose align.json --film-year YYYY --out thennow.json
```

**Reference-photo mode** (for pedestrian steps, gardens, courtyards, or sites without street-view coverage):

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/thennow.py still/frame.jpg --now-photo today.jpg \
    --still-json still/still.json --now-date YYYY-MM --now-source "<credit>" --film-year YYYY --out thennow.json
```

Writes `thennow.jpg` (still | then | now, blends, change map), `now_view.jpg`, and when available
`then_view.jpg` and `change_map.jpg`. Legacy street-view captures (such as 2008–2009 Google Street View)
are automatically stepped down to their valid zoom and trimmed of tile padding before alignment. When
two captures cannot be geometrically aligned (< 15 inliers), the change heatmap is withheld honestly rather
than drawn over unaligned frames. Read `references/then-now.md` for what to write in the change ledger.

### 8. Light, card, route

```bash
uv run ${CLAUDE_SKILL_DIR}/scripts/lightmatch.py --pose align.json [--sun-rel <deg>] [--elev 20:50] [--tz <IANA tz>] --out light.json
uv run ${CLAUDE_SKILL_DIR}/scripts/card.py --film film.json --still still/still.json --pose align.json \
    --thennow thennow.json --light light.json --setgate setgate.json --notes notes.md --scene "<scene>" --out card.jpg
uv run ${CLAUDE_SKILL_DIR}/scripts/route.py --poses a.align.json b.align.json --out route.json --map route.jpg
```

`notes.md` is yours: what changed since the filming, how to get there, where to stand, what is private or
unsafe, and what a visitor will actually see. `card.py` supports `--lang auto|en|zh`, accepts either
`reframe.py`'s `align.json` or `vendor/geo-sleuth/scripts/pose.py`'s solved JSON, grows dynamically (never
clips), shows a 3-panel strip (`still | then | now`) when `then_view.jpg` aligns, falls back to Esri World
Imagery when Google satellite tiles throttle, renders a compass/FOV dial, 24h daylight bar, confidence
pills and scannable map QR code (dual Amap + Google Maps inside mainland China; Google Maps outside
China), and refuses to print coordinates or QR codes when the pose is unverified or the gate says set.

## Output

1. One sentence: film, scene, place, camera position and heading — or "this frame is a set / cannot be placed".
2. Coordinates (WGS84) with the position spread, heading, pitch, field of view and 35 mm equivalent focal length.
3. The card image and the then/now sheet.
4. The reasoning chain: clue → inference → commands run and files produced.
5. Tiered confidence (table below), each level rated separately.
6. What is excluded and why, and what is still open.
7. When nothing can be placed: the level that is settled, the routes tried, and the one thing that would move it.

| Level | High | Medium | Low |
|---|---|---|---|
| Film | Title confirmed by reverse search and by the article; year matches | Title from one source, year plausible | A guess |
| Place (city / area) | Two independent constraints agree | The film's account plus one frame clue | The film's account alone |
| Camera position | ≥30 inliers, best over median ≥10, spread ≤15 m, and three invariant features confirmed by eye | 15–29 inliers, or the features are thin | Below 15, or unconfirmed |
| Angle | Position high, zoom within 0.9–1.1, roll under 5° | Position medium | Position low |
| Then/now | Both captures show the still's view (≥15 inliers) | One capture does | Neither does |
| Visitable | Public spot, gate says location | Restricted access, or hybrid | Set, effects, or private |

## Budget and stopping

- Reverse search counts as one call. If three different routes find nothing, go back to reading the frame.
- Search the pose with the machine: look at the top rows and `align.jpg`, not at every candidate.
- A place that fails twice is a reason to change the candidate, not to keep scanning the same spot.
- Stop when the gate says set or effects, when the frame has no usable geometry (interior, close-up, night,
  heavy effects), or when no remaining action would separate the candidates. Then say what is known.

## Runtime

- Python 3.10+, `uv`, `curl`. Always `uv run ${CLAUDE_SKILL_DIR}/scripts/xxx.py`; each script declares its dependencies.
- First setup: `uv run ${CLAUDE_SKILL_DIR}/scripts/doctor.py --network` (checks local tools, vendored `geo-sleuth`, browser, Wikipedia, Wikidata, GSV, Baidu, Esri & DINOv2 cache).
- Offline self-test: `uv run ${CLAUDE_SKILL_DIR}/tests/test_cine_sleuth.py`.
- Reverse search uses local Chrome (Playwright Chromium as fallback). OCR prefers Apple Vision on macOS.
- Caches go to `.cine-cache/` in the working directory; `vendor/geo-sleuth` uses `.geo-cache/`.
- No API key, no account, no paid service is required by any script in this skill.

## Files

| Path | What |
|---|---|
| `scripts/doctor.py` | local & network diagnostics for cine-sleuth and vendored geo-sleuth |
| `scripts/still.py` | frame clean-up and readings |
| `scripts/film.py` | film identification, cross-language production facts, films-shot-here |
| `scripts/reframe.py` | camera pose by local panorama tile alignment (Google or Baidu) |
| `scripts/_dino.py` | lazy-loaded DINOv2 semantic + dense-patch fallback matcher |
| `scripts/setgate.py` | real place vs set vs effects |
| `scripts/thennow.py` | then/now at the solved pose or against a reference photo |
| `scripts/lightmatch.py` | dates and times that reproduce the light |
| `scripts/card.py` | the check-in card |
| `scripts/route.py` | itinerary over several verified stills |
| `references/*.md` | method notes, including a worked example |
| `tests/test_cine_sleuth.py` | offline unit tests covering all core modules |
| `vendor/geo-sleuth/` | the upstream photo-geolocation skill, unmodified (MIT) |
| `tools/random_stills.py` | validation harness: seeded random stills |
| `tools/run_case.sh` | steps 4–8 in one command for a prepared case directory |
