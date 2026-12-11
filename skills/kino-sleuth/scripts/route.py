#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy"]
# ///
"""Turn several solved stills of one film into a walking itinerary.

  route.py --poses a.align.json b.align.json ... [--start 0] [--names "A,B,..."] --out route.json [--map route.jpg]

Stops with fewer than 15 inliers are skipped by default so unverified guesses do not enter an itinerary
(pass --allow-unverified to override). Stops are ordered by nearest neighbour from the start; each leg
carries straight-line distance, bearing and walking-time estimate at 4.5 km/h.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vendor  # noqa: E402
import geo  # noqa: E402  (vendored)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--poses", type=Path, nargs="+", required=True, help="align.json files, one per still")
    ap.add_argument("--start", type=int, default=0, help="index of the stop to start from (in valid stops)")
    ap.add_argument("--names", help="comma-separated names for the stops, in the same order as --poses")
    ap.add_argument("--allow-unverified", action="store_true", help="include poses below the 15-inlier floor")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--map", type=Path, help="write a satellite overview with the stops and view wedges")
    ap.add_argument("--proxy", default=None, help=_vendor.PROXY_HELP)
    args = ap.parse_args()

    stops = []
    skipped = []
    names = [n.strip() for n in args.names.split(",")] if args.names else []
    for i, p in enumerate(args.poses):
        np_pose = _vendor.normalize_pose(json.loads(p.read_text(encoding="utf-8")))
        name = names[i] if i < len(names) and names[i] else Path(p).stem
        if not np_pose or (not np_pose["verified"] and not args.allow_unverified):
            skipped.append({"name": name, "pose_file": str(p), "inliers": (np_pose or {}).get("inliers", 0)})
            print(f"  skipped unverified pose {name}", file=sys.stderr)
            continue
        stops.append({"name": name, "lat": np_pose["lat"], "lon": np_pose["lon"], "heading": np_pose["heading"],
                      "hfov": np_pose["hfov"], "inliers": np_pose["inliers"], "source_kind": np_pose["source_kind"],
                      "pose_file": str(p)})
    if not stops:
        raise SystemExit("no verified poses (>= 15 inliers) to build a route; pass --allow-unverified to force")
    if not (0 <= args.start < len(stops)):
        raise SystemExit(f"--start {args.start} out of range for {len(stops)} valid stop(s)")

    order, left = [stops[args.start]], [s for i, s in enumerate(stops) if i != args.start]
    while left:
        nxt = min(left, key=lambda s: geo.distance((order[-1]["lat"], order[-1]["lon"]), (s["lat"], s["lon"])))
        order.append(nxt)
        left.remove(nxt)
    legs = []
    for a, b in zip(order, order[1:]):
        dist = geo.distance((a["lat"], a["lon"]), (b["lat"], b["lon"]))
        legs.append({"from": a["name"], "to": b["name"], "distance_m": round(dist),
                     "bearing": round(geo.bearing((a["lat"], a["lon"]), (b["lat"], b["lon"])), 1),
                     "walk_min": round(dist / 75.0, 1)})
    total = sum(l["distance_m"] for l in legs)
    centre = (sum(s["lat"] for s in order) / len(order), sum(s["lon"] for s in order) / len(order))
    span = max((geo.distance(centre, (s["lat"], s["lon"])) for s in order), default=0.0)
    g_url = "https://www.google.com/maps/dir/" + "/".join(f"{s['lat']:.6f},{s['lon']:.6f}" for s in order)
    nav_links: dict[str, str] = {"google_maps": g_url}
    if _vendor.is_mainland_china(centre[0], centre[1]) and len(order) >= 2:
        s0 = geo.wgs2gcj(order[0]["lat"], order[0]["lon"])
        s1 = geo.wgs2gcj(order[-1]["lat"], order[-1]["lon"])
        nav_links["amap"] = (f"https://uri.amap.com/navigation?from={s0[1]:.6f},{s0[0]:.6f},{_vendor.urllib.parse.quote(order[0]['name'])}"
                             f"&to={s1[1]:.6f},{s1[0]:.6f},{_vendor.urllib.parse.quote(order[-1]['name'])}&mode=walk")

    out = {"stops": order, "skipped": skipped, "legs": legs, "total_distance_m": total,
           "total_walk_min": round(total / 75.0, 1),
           "centre": [round(centre[0], 6), round(centre[1], 6)], "span_m": round(span),
           "google_maps_route": g_url, "links": nav_links,
           "note": "straight-line distances; check the legs on a map for water, rail and closed grounds"}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    if args.map:
        work = args.out.parent / "route_work"
        work.mkdir(parents=True, exist_ok=True)
        pts = work / "pts.json"
        pts.write_text(json.dumps({f"{i + 1} {s['name'][:18]}": [s["lat"], s["lon"]] for i, s in enumerate(order)},
                                  ensure_ascii=False), encoding="utf-8")
        zoom = 19 if span < 120 else 18 if span < 240 else 17 if span < 500 else 16 if span < 1000 else 15
        radius = max(2, min(8, int(span / (256 * geo.meters_per_px(zoom, centre[0])) / 2) + 2))
        sector_m = max(40, min(300, int(span * 0.2)))
        proxy_args = ["--proxy", args.proxy] if args.proxy else []
        sectors = []
        for s in order:
            if s.get("heading") is not None:
                sectors += ["--sector", f"{s['lat']},{s['lon']},{s['heading']:.1f},{s['hfov']:.1f},{sector_m}"]
        mapped = False
        for src in ("google", "esri"):
            raw = work / f"route_raw_{src}.jpg"
            try:
                _vendor.run_vendor("tiles.py", "fetch", f"{centre[0]},{centre[1]}", "--zoom", str(zoom),
                                   "--radius", str(radius), "--source", src, *proxy_args, "--out", str(raw), timeout=90)
                if not raw.exists():
                    continue
                if float(np.asarray(Image.open(raw).convert("RGB").resize((64, 64))).mean()) <= 12.0:
                    continue
                _vendor.run_vendor("tiles.py", "mark", str(raw), "--points", str(pts), "--label", *sectors,
                                   "--out", str(args.map), timeout=90)
                print(f"map ({src}): {args.map}")
                mapped = True
                break
            except Exception as e:  # noqa: BLE001
                print(f"map ({src}) failed: {e}", file=sys.stderr)
        if not mapped:
            print("map skipped: no satellite tile source returned imagery", file=sys.stderr)

    print(f"{len(order)} stops, {total} m in total, about {out['total_walk_min']} min on foot")
    for l in legs:
        print(f"  {l['from']} -> {l['to']}: {l['distance_m']} m, bearing {l['bearing']}°, {l['walk_min']} min")
    for name, url in nav_links.items():
        print(f"route ({name}): {url}")
    print(f"-> {args.out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
