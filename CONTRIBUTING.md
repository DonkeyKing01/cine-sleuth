# Contributing to kino-sleuth

Thanks for your interest in improving **kino-sleuth**. Follow these guidelines so the skill stays reliable, fast, honest about uncertainty, and legally clean for open-source distribution.

## 1. Keep `skills/kino-sleuth/vendor/geo-sleuth/` unmodified

`skills/kino-sleuth/vendor/geo-sleuth/` is a verbatim vendored copy of [Oldcircle/geo-sleuth](https://github.com/Oldcircle/geo-sleuth) (MIT). Improvements to general photo-geolocation tools (`board.py`, `intake.py`, `gsv.py`, `baidu_pano.py`, `terrain.py`, `pose.py`, region packs) belong upstream at `Oldcircle/geo-sleuth`, then pulled in via a clean vendor bump that updates `vendor/geo-sleuth/UPSTREAM_COMMIT` and `NOTICE.md`.

## 2. Changes to film-layer scripts (`scripts/`)

Every PR modifying a script in `scripts/` should include:

1. **The failure or gap**: a concrete case or bug the current script gets wrong (with the command and output).
2. **A general fix**: no per-film magic constants. New thresholds or fallback matchers must be capped and have a CLI switch to reproduce the baseline (e.g. `--matcher sift`, `--coarse-mode grid`, `--no-dino`, `--no-sub`).
3. **Offline unit tests** in `tests/test_kino_sleuth.py` that run without network access.
4. **Clean PEP 723 dependencies**: declare only what the script actually imports so `uv run` stays fast across macOS, Linux, and Windows.

## 3. Copyright and privacy rules (strict)

- **Never commit copyrighted movie stills** into `docs/`, `tests/`, or `examples/`. Any image added to this repository must be verified **Public Domain**, **CC0**, or **CC BY / CC BY-SA** with explicit source URL, author, and license recorded in `NOTICE.md` and both READMEs.
- **Never publish private residences or trespass instructions** in worked examples or notes.

## 4. Translations and documentation

`README.md` (English) is the primary reference; keep `README.zh-CN.md` aligned in structure, images, and benchmark numbers. Keep `SKILL.md` concise and put detailed guides in `references/`.

## 5. Before opening a PR

Run these checks from inside `kino-sleuth/`:

```bash
uv run skills/kino-sleuth/tests/test_kino_sleuth.py
uv run skills/kino-sleuth/scripts/doctor.py
python3 -m py_compile scripts/*.py tools/*.py tests/*.py
```
