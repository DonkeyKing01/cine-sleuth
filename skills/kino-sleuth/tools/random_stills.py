#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy", "opencv-python-headless"]
# ///
"""Validation harness: draw random movie stills the way a fan would hand them over.

  random_stills.py --seed 20261206 --n 4 --out validation/stills [--skip slug,slug] [--only slug]

A seeded draw picks films from POOL, then for each film one landscape frame from a keyword image
search ("<title> 剧照/截图"), preferring source-resolution copies. It writes <slug>.jpg plus
stills.json (seed, queries, source page and image URL for every still), so a run can be repeated.

This tool exists to test the skill end to end. It is not part of the fan workflow: in real use the
user supplies their own screenshot. Movie stills are copyrighted; the files stay on this machine.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import _vendor  # noqa: E402

POOL = [
    {"slug": "roman-holiday", "zh": "罗马假日", "en": "Roman Holiday", "year": 1953},
    {"slug": "in-the-mood-for-love", "zh": "花样年华", "en": "In the Mood for Love", "year": 2000},
    {"slug": "chungking-express", "zh": "重庆森林", "en": "Chungking Express", "year": 1994},
    {"slug": "blade-runner", "zh": "银翼杀手", "en": "Blade Runner", "year": 1982},
    {"slug": "the-godfather", "zh": "教父", "en": "The Godfather", "year": 1972},
    {"slug": "vertigo", "zh": "迷魂记", "en": "Vertigo", "year": 1958},
    {"slug": "before-sunrise", "zh": "爱在黎明破晓前", "en": "Before Sunrise", "year": 1995},
    {"slug": "amelie", "zh": "天使爱美丽", "en": "Amélie", "year": 2001},
    {"slug": "brokeback-mountain", "zh": "断背山", "en": "Brokeback Mountain", "year": 2005},
    {"slug": "grand-budapest-hotel", "zh": "布达佩斯大饭店", "en": "The Grand Budapest Hotel", "year": 2014},
    {"slug": "farewell-my-concubine", "zh": "霸王别姬", "en": "Farewell My Concubine", "year": 1993},
    {"slug": "infernal-affairs", "zh": "无间道", "en": "Infernal Affairs", "year": 2002},
    {"slug": "love-letter", "zh": "情书", "en": "Love Letter", "year": 1995},
    {"slug": "midnight-in-paris", "zh": "午夜巴黎", "en": "Midnight in Paris", "year": 2011},
    {"slug": "lost-in-translation", "zh": "迷失东京", "en": "Lost in Translation", "year": 2003},
    {"slug": "pulp-fiction", "zh": "低俗小说", "en": "Pulp Fiction", "year": 1994},
    {"slug": "the-dark-knight", "zh": "蝙蝠侠 黑暗骑士", "en": "The Dark Knight", "year": 2008},
    {"slug": "the-sound-of-music", "zh": "音乐之声", "en": "The Sound of Music", "year": 1965},
    {"slug": "psycho", "zh": "惊魂记", "en": "Psycho", "year": 1960},
    {"slug": "rear-window", "zh": "后窗", "en": "Rear Window", "year": 1954},
    {"slug": "casablanca", "zh": "卡萨布兰卡", "en": "Casablanca", "year": 1942},
    {"slug": "north-by-northwest", "zh": "西北偏北", "en": "North by Northwest", "year": 1959},
    {"slug": "thelma-and-louise", "zh": "末路狂花", "en": "Thelma & Louise", "year": 1991},
    {"slug": "mad-max", "zh": "疯狂的麦克斯", "en": "Mad Max", "year": 1979},
    {"slug": "manchester-by-the-sea", "zh": "海边的曼彻斯特", "en": "Manchester by the Sea", "year": 2016},
    {"slug": "suzhou-river", "zh": "苏州河", "en": "Suzhou River", "year": 2000},
    {"slug": "eat-drink-man-woman", "zh": "饮食男女", "en": "Eat Drink Man Woman", "year": 1994},
    {"slug": "youth", "zh": "芳华", "en": "Youth", "year": 2017},
    {"slug": "la-la-land", "zh": "爱乐之城", "en": "La La Land", "year": 2016},
    {"slug": "in-the-mood-for-love-2", "zh": "2046", "en": "2046", "year": 2004},
]

BAD_WORDS = ("海报", "poster", "头像", "写真", "封面", "演员", "明星", "剧照集", "图片大全", "壁纸", "桌面",
             "logo", "商标", "广告", "表情包", "截图大全", "gif", "动图", "头像图片")


def search(word: str, proxy: str | None, rn: int = 60) -> list[dict]:
    url = ("https://image.baidu.com/search/acjson?tn=resultjson_com&ipn=rj&ct=201326592&fp=result"
           f"&word={_vendor.urllib.parse.quote(word)}&pn=0&rn={rn}")
    raw = _vendor.http_text(url, proxy, timeout=30,
                            headers={"Referer": "https://image.baidu.com/", "Accept-Language": "zh-CN,zh;q=0.9"})
    clean = re.sub(r'[\x00-\x1f]', ' ', raw)
    clean = re.sub(r'\\(?!["\\/bfnrtu])', r'\\\\', clean)
    data = json.loads(clean)
    return [x for x in data.get("data", []) if x.get("thumbURL")]


def candidates(film: dict, proxy: str | None) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    for word in (f"{film['zh']} 电影 剧照 场景", f"{film['zh']} 电影截图", f"{film['en']} film still scene"):
        try:
            items = search(word, proxy)
        except Exception as e:  # noqa: BLE001
            print(f"  search failed for {word!r}: {e}", file=sys.stderr)
            continue
        for it in items:
            try:
                w, h = int(it.get("width") or 0), int(it.get("height") or 0)
            except ValueError:
                continue
            title = (it.get("fromPageTitleEnc") or "") + " " + (it.get("bdFromPageTitlePrefix") or "")
            if w < 640 or h < 360 or w / max(h, 1) < 1.3:
                continue                      # keep landscape frames only: portraits are usually posters or head shots
            if any(b in title.lower() for b in BAD_WORDS):
                continue
            key = it.get("thumbURL")
            if key in seen:
                continue
            seen.add(key)
            src = it.get("thumbURL")
            page = ""
            ru = it.get("replaceUrl")
            if isinstance(ru, list) and ru and isinstance(ru[0], dict):
                src = ru[0].get("ObjURL") or src
                page = ru[0].get("FromURL") or ""
            out.append({"title": title.strip(), "src": src, "fallback": it.get("thumbURL"), "page": page,
                        "w": w, "h": h, "query": word})
    return out


def scene_ok(path: Path) -> tuple[bool, dict]:
    """Cheap screen for "does the frame show a place?".

    Rejects close-ups and portraits (the area around the subject is smooth) and title cards (a flat
    ground with thin strokes on top). It cannot tell a real location from a studio set; that is the
    skill's job. The numbers are written to stills.json so a rejection can be checked.
    """
    import cv2
    import numpy as np
    im = _vendor.imread_unicode(str(path))
    if im is None:
        return False, {"reason": "unreadable"}
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    h, w = g.shape
    edges = cv2.Canny(g, 80, 180) > 0
    outer = np.ones_like(edges)
    outer[int(h * 0.2):int(h * 0.8), int(w * 0.25):int(w * 0.75)] = False
    outer_density = float(edges[outer].mean())
    bs = 16
    stds = [float(g[y:y + bs, x:x + bs].std()) for y in range(0, h - bs, bs) for x in range(0, w - bs, bs)]
    flat_frac = sum(1 for s in stds if s < 6) / max(1, len(stds))
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
    stroke = float(((cv2.morphologyEx(g, cv2.MORPH_TOPHAT, k) > 60) & (g > 185)).mean())
    info = {"outer_edge_density": round(outer_density, 4), "flat_block_fraction": round(flat_frac, 3),
            "stroke_fraction": round(stroke, 4)}
    if outer_density < 0.03:
        info["reason"] = "close-up or portrait: the area around the subject has almost no edges"
        return False, info
    if flat_frac > 0.55 and stroke > 0.02:
        info["reason"] = "title card or text image: flat ground with thin strokes"
        return False, info
    return True, info


def download(c: dict, dest: Path, proxy: str | None) -> tuple[int, int] | None:
    from PIL import Image
    for url in (c["src"], c["fallback"]):
        if not url:
            continue
        try:
            _vendor.http_file(url, dest, proxy, timeout=40,
                              headers={"Referer": "https://image.baidu.com/", "Accept": "image/avif,image/webp,*/*"})
            im = Image.open(dest)
            im.load()
            if im.size[0] >= 600 and im.size[0] / im.size[1] >= 1.25:
                return im.size
        except Exception:  # noqa: BLE001
            continue
    dest.unlink(missing_ok=True)
    return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--skip", default="", help="comma-separated slugs to exclude from the draw")
    ap.add_argument("--only", default="", help="comma-separated slugs: draw only these (keeps the seed for the record)")
    ap.add_argument("--attempt", type=int, default=0, help="re-draw number for --only films: 0 is the first draw, 1 the next")
    ap.add_argument("--candidates", type=int, default=0,
                    help="for --only films: download up to N screened candidates into <out>/candidates/ and build a contact sheet "
                         "to choose from (use --pick slug=index afterwards)")
    ap.add_argument("--pick", action="append", default=[],
                    help="slug=index: accept candidate <index> from the contact sheet as the film's still")
    ap.add_argument("--proxy", default=None, help=_vendor.PROXY_HELP)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    skip = {s for s in args.skip.split(",") if s}
    pool = [f for f in POOL if f["slug"] not in skip]
    order = pool[:]
    rng.shuffle(order)
    if args.only:
        want = {s for s in args.only.split(",") if s}
        order = [f for f in POOL if f["slug"] in want]
    drawn = order[: args.n]
    print(f"seed {args.seed} attempt {args.attempt}: drew {[f['slug'] for f in drawn]}")

    if args.pick:
        from PIL import Image
        picks = dict(p.split("=", 1) for p in args.pick)
        meta_path = args.out / "stills.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for s in meta["stills"]:
            slug = s["film"]["slug"]
            if slug not in picks:
                continue
            idx = int(picks[slug])
            cdir = args.out / "candidates"
            src = cdir / f"{slug}_{idx}.jpg"
            dest = args.out / f"{slug}.jpg"
            dest.write_bytes(src.read_bytes())
            s["file"] = str(dest)
            s["size"] = list(Image.open(dest).size)
            s["picked_from_sheet"] = idx
            print(f"{slug}: picked candidate {idx} -> {dest} {s['size']}")
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        return

    if args.candidates:
        from PIL import Image, ImageDraw
        cdir = args.out / "candidates"
        cdir.mkdir(parents=True, exist_ok=True)
        for film in drawn:
            cands = candidates(film, args.proxy)
            pick_rng = random.Random(f"{args.seed}:{film['slug']}:{args.attempt}")
            pick_rng.shuffle(cands)
            kept = []
            for c in cands:
                if len(kept) >= args.candidates:
                    break
                dest = cdir / f"{film['slug']}_{len(kept)}.jpg"
                size = download(c, dest, args.proxy)
                if not size:
                    continue
                ok, info = scene_ok(dest)
                if not ok:
                    dest.unlink(missing_ok=True)
                    continue
                kept.append({"index": len(kept), "file": str(dest), "size": list(size), "source_title": c["title"],
                             "image_url": c["src"], "page": c["page"], "query": c["query"], "scene_screen": info})
            if not kept:
                print(f"{film['slug']}: no candidate passed the screen")
                continue
            tw, th = 640, 360
            cols = 3
            rows = (len(kept) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * tw, rows * th), "black")
            d = ImageDraw.Draw(sheet)
            for k, item in enumerate(kept):
                im = Image.open(item["file"]).convert("RGB")
                im.thumbnail((tw, th))
                x, y = (k % cols) * tw, (k // cols) * th
                sheet.paste(im, (x + (tw - im.size[0]) // 2, y + (th - im.size[1]) // 2))
                d.rectangle([x, y, x + 260, y + 26], fill="black")
                d.text((x + 6, y + 4), f"{item['index']}  {item['size'][0]}x{item['size'][1]}", fill="yellow",
                       font=_vendor.font(18))
            sheet.save(cdir / f"{film['slug']}_sheet.jpg", quality=85)
            (cdir / f"{film['slug']}_candidates.json").write_text(json.dumps(kept, ensure_ascii=False, indent=1),
                                                                  encoding="utf-8")
            print(f"{film['slug']}: {len(kept)} candidates -> {cdir / (film['slug'] + '_sheet.jpg')}")
        return
    meta_path = args.out / "stills.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {"seed": args.seed, "stills": []}
    by_slug = {s["film"]["slug"]: s for s in meta.get("stills", [])}
    for film in drawn:
        cands = candidates(film, args.proxy)
        print(f"{film['slug']}: {len(cands)} landscape candidates")
        pick_rng = random.Random(f"{args.seed}:{film['slug']}:{args.attempt}")
        pick_rng.shuffle(cands)
        got, rejected = None, []
        for c in cands:
            dest = args.out / f"{film['slug']}.jpg"
            size = download(c, dest, args.proxy)
            if not size:
                continue
            ok, info = scene_ok(dest)
            if not ok:
                rejected.append({"source_title": c["title"], "image_url": c["src"], **info})
                dest.unlink(missing_ok=True)
                print(f"  rejected: {info.get('reason')} ({c['title'][:40]})")
                continue
            got = {"film": film, "file": str(dest), "size": list(size), "source_title": c["title"],
                   "image_url": c["src"], "page": c["page"], "query": c["query"], "attempt": args.attempt,
                   "scene_screen": info}
            break
        if got:
            got["rejected_before_accept"] = rejected[:12]
            by_slug[film["slug"]] = got
            print(f"  -> {got['file']} {got['size'][0]}x{got['size'][1]}  {c['title'][:60]}")
        else:
            print(f"  !! no usable still for {film['slug']}")
    meta["seed"] = args.seed
    meta["stills"] = [by_slug[k] for k in sorted(by_slug)]
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"-> {meta_path} ({len(meta['stills'])} stills)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
