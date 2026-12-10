# NOTICE

cine-sleuth is a derivative work of **geo-sleuth** (https://github.com/Oldcircle/geo-sleuth), MIT License,
Copyright (c) 2026 Oldcircle.

## What is vendored

`vendor/geo-sleuth/` is an **unmodified copy** of `skills/geo-sleuth/` from the upstream repository at

    commit 4f62919e0df45241148ccdd681bf51521a644534 (2026-12-02)

plus the upstream `LICENSE` and a file `UPSTREAM_COMMIT` recording that commit. Nothing inside
`vendor/geo-sleuth/` was edited; `diff -r` against a fresh clone of that commit is empty.

## What is new

Everything outside `vendor/` is new work by the cine-sleuth contributors and is released under the same MIT terms:

| Path | Purpose |
|---|---|
| `SKILL.md` | The film-still workflow: film identification, set-vs-location gate, camera pose, then/now, check-in card |
| `scripts/doctor.py` | Environment, browser, DINOv2 cache, and endpoint health diagnostics |
| `scripts/_vendor.py` | Import bootstrap for the vendored scripts and shared HTTP/cache/date/coordinate helpers |
| `scripts/_dino.py` | Lazy-loaded DINOv2 global + dense-patch semantic-geometric matcher (invoked only when RootSIFT < 15 inliers) |
| `scripts/still.py` | Still clean-up: black/white letterbox crop, subtitle/watermark masks, aspect-ratio and film-stock readings |
| `scripts/film.py` | Film identification and cross-language production facts (Wikidata + Wikipedia), films-shot-here lookup |
| `scripts/setgate.py` | Real location vs studio set vs VFX verdict from film facts, frame cues and geometry |
| `scripts/reframe.py` | Camera pose by local panorama tile projection (Google & Baidu), RootSIFT + closed-form homography + DINOv2 fallback |
| `scripts/thennow.py` | Then/now comparison at the solved pose (historical vs latest captures) or against a modern reference photo |
| `scripts/lightmatch.py` | Dates, golden hours and sun windows that reproduce the still's lighting |
| `scripts/card.py` | Dynamic-height check-in card for a fan visiting the spot |
| `scripts/route.py` | Walking itinerary across several verified stills of one film |
| `references/*.md` | Method notes and worked examples |
| `tests/test_cine_sleuth.py` | Offline unit tests covering all core modules |
| `tools/random_stills.py` | Validation harness: seeded random stills for end-to-end tests (not part of the fan workflow) |
| `tools/run_case.sh` | Runs steps 4–8 end to end for a prepared case directory |

## Terms of the upstream license that apply here

The MIT License requires the copyright notice and permission notice to be included in all copies or
substantial portions of the Software. `LICENSE` in this folder carries both notices, and
`vendor/geo-sleuth/LICENSE` keeps the upstream notice next to the vendored code.

## Third-party data and services

The scripts query public endpoints that need no key (Wikidata, Wikipedia, OpenStreetMap Overpass,
Google Street View and satellite tiles, Esri World Imagery, Baidu image search / panoramas), following
the same access patterns as upstream geo-sleuth. Optional DINOv2 fallback reuses `facebook/dinov2-small`
already cached by vendored `match.py`. Movie stills are copyrighted by their owners; this skill analyses
stills the user supplies and never redistributes them.

## Documentation showcase assets (`docs/`)

No copyrighted movie stills are included in this repository. All images in `docs/` are derived from
verified Public Domain or Creative Commons Wikimedia Commons media plus live outputs rendered by
`cine-sleuth`:

- `File:Forrest Gump Point, Monument Valley, Utah.jpg` — Christian David, Wikimedia Commons (CC BY-SA 4.0)
- `File:Charade 1963 Audrey Hepburn.jpg` — *Charade* (1963), Wikimedia Commons (Public Domain)
- `File:Colonnade du Palais Royal.jpg` — Stockholm, Wikimedia Commons (CC BY-SA 4.0)
- `File:Safety Last (1923) sceenshot.jpg` — *Safety Last!* (1923), Wikimedia Commons (Public Domain)
