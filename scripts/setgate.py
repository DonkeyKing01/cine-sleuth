#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Is the frame a real place, a studio set, or a mix? The gate a check-in card has to pass.

  setgate.py --film film.json [--align align.json] [--cue "text" --cue-side set|location --cue-weight 2 ...]
             [--geometry-contradicts] [--access public|private|restricted|unknown] --out setgate.json

Three kinds of evidence are weighed:

  film      what the film's own account says (film.json from film.py): "shot on location in X" against
            "the set was built at the studio", "filmed on the backlot", "matte painting".
  frame     what you can see in the frame, entered with --cue (a painted sky, rear projection, no street
            furniture, studio lighting, a real skyline behind a real street).
  geometry  whether today's street view at the claimed spot shows the frame (align.json from reframe.py).

The verdict is one of location / studio-set / hybrid / vfx / unknown, with the evidence that produced
it and the one test that would settle what is still open. The script does not look at the image; the
frame cues are yours and are recorded verbatim.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vendor  # noqa: E402,F401

SET_WORDS = re.compile(r"(backlot|soundstage|sound stage|studio\s+(?:lot|set|stage|backlot)|"
                       r"(?:set|sets|set pieces?)\s+(?:was|were)\s+(?:built|constructed|created|erected)|"
                       r"built\s+(?:on|for)\s+the\s+(?:set|film|backlot)|matte painting|rear projection|"
                       r"process photography|miniature|green screen|"
                       r"(?:Cinecittà|Pinewood|Universal|Warner)\s+studios?|"
                       r"\bstudios?\s+(?:in|at|of)\b|\bon\s+stage\b|"
                       r"搭景|布景|棚内|棚內|摄影棚|攝影棚|内景|內景|绿幕|綠幕|微缩|微縮|模型拍摄|后期合成|後期合成)", re.I)
LOC_WORDS = re.compile(r"(on location|film(?:ed|ing)\s+(?:in|on|at|around|near|throughout)|"
                       r"shot\s+(?:in|on|at|around|near|on location)|exteriors?\s+(?:were\s+)?(?:shot|filmed)|"
                       r"外景|实景|實景|取景地|外景地|实地拍摄|實地拍攝|实景拍摄|實景拍攝)", re.I)
VFX_WORDS = re.compile(r"(visual effects|CGI|computer[- ]generated|digital (?:set|backdrop|environment)|exten[sd]ed?\s+set|"
                       r"特效|数字绘景|數字繪景|虚拟拍摄|虛擬拍攝)", re.I)


def film_evidence(film: dict) -> dict:
    out = {"set": [], "location": [], "vfx": []}
    w = ((film.get("best") or {}).get("wikipedia") or {})
    for s in w.get("sentences", []):
        text = s["text"]
        if SET_WORDS.search(text):
            out["set"].append({"text": text, "url": s["url"], "section": s.get("section")})
        if LOC_WORDS.search(text):
            out["location"].append({"text": text, "url": s["url"], "section": s.get("section")})
        if VFX_WORDS.search(text):
            out["vfx"].append({"text": text, "url": s["url"], "section": s.get("section")})
    facts = (film.get("best") or {}).get("wikidata") or {}
    if facts.get("filming_locations"):
        out["location"].append({"text": "Wikidata filming locations: " + ", ".join(
            f["name"] for f in facts["filming_locations"]), "url": f"https://www.wikidata.org/wiki/{facts.get('qid')}",
            "section": "wikidata"})
    return out


def geometry_evidence(align: dict | None, contradicts: bool = False) -> dict:
    if not align:
        return {"state": "not run", "detail": "no align.json or pose.json given"}
    np_pose = _vendor.normalize_pose(align)
    if np_pose and np_pose["source_kind"] == "site":
        state = "disagrees" if contradicts else "site-only"
        place = np_pose["place_name"] or "confirmed venue"
        return {"state": state, "source_kind": "site", "radius_m": np_pose["radius_m"],
                "place_name": np_pose["place_name"],
                "detail": f"confirmed filming site ({place}, ±{np_pose['radius_m']:.0f} m); pixel-level camera pose not locked"}
    if np_pose and np_pose["source_kind"] == "resection":
        if contradicts:
            state = "disagrees"
        elif np_pose["rms_px"] <= 12.0 and np_pose["points"] >= 5 and np_pose["dof"] >= 2:
            state = "agrees"
        elif np_pose["verified"]:
            state = "weak"
        else:
            state = "unmatched"
        return {"state": state, "source_kind": "resection", "points": np_pose["points"], "rms_px": np_pose["rms_px"],
                "radius_m": np_pose["radius_m"],
                "detail": f"3D landmark resection (pose.py): {np_pose['points']} pts, RMS {np_pose['rms_px']:.1f} px, 95% radius {np_pose['radius_m']:.1f} m"}
    b = align.get("best") or {}
    search = align.get("search") or {}
    inl = b.get("inliers", 0)
    mg = align.get("margin", {})
    spread = align.get("position_spread_m", 0) or 0
    dist = b.get("dist_from_center_m", 0) or 0
    nearest = search.get("nearest_pano_dist_m")
    panos = search.get("panoramas") or 0

    if contradicts:
        state = "disagrees"
    elif inl >= 30 and (mg.get("best_over_median") or 0) >= 5:
        state = "agrees"
    elif inl >= 15 or b.get("semantic_locked"):
        state = "weak"
    elif panos == 0 or (nearest is not None and nearest > 25) or (nearest is None and (spread > 40 or dist > 30)):
        # No street-view panorama stands close to the candidate spot: missing coverage, not a contradiction.
        state = "uncovered"
    else:
        # Panoramas exist near the spot yet automatic SIFT found < 15 inliers (could be age, grading, occlusion,
        # pedestrian angle, or a wrong place / set).
        state = "unmatched"
    return {"state": state, "inliers": inl, "spread": b.get("spread"), "zoom": b.get("zoom"),
            "best_over_median": mg.get("best_over_median"), "panoramas": panos,
            "nearest_pano_dist_m": nearest, "position_spread_m": spread, "best_pano_dist_m": dist,
            "detail": (f"best pose {inl} inliers over {panos} panoramas"
                       + (f" (nearest {nearest} m)" if nearest is not None else "")
                       + f"; median of the sweep {mg.get('coarse_median_inliers')}; position spread {spread} m")}


def decide(film_ev: dict, cues: list[dict], geo: dict) -> dict:
    s, l, v = len(film_ev["set"]), len(film_ev["location"]), len(film_ev["vfx"])
    cue_set = sum(c["weight"] for c in cues if c["side"] == "set")
    cue_loc = sum(c["weight"] for c in cues if c["side"] == "location")
    cue_vfx = sum(c["weight"] for c in cues if c["side"] == "vfx")
    # Film-level mentions are capped so generic studio/location notes never outweigh concrete frame observations.
    score_set = min(s, 2) + cue_set
    score_loc = min(l, 2) + cue_loc
    score_vfx = min(v, 2) + cue_vfx
    if geo["state"] == "agrees":
        score_loc += 3
    elif geo["state"] == "weak":
        score_loc += 1
    elif geo["state"] == "disagrees":
        score_set += 3
    elif geo["state"] == "unmatched":
        score_set += 1

    frame_is_set = cue_set >= 3 or geo["state"] == "disagrees"
    verdict, why = "unknown", []
    if score_vfx >= 3 and score_vfx >= max(score_set, score_loc):
        verdict = "vfx"
        why.append("the frame's environment is described as effects work")
    elif score_set >= 3 and score_loc >= 3 and frame_is_set:
        verdict = "hybrid"
        why.append("a built set and real locations are both in play for this frame")
    elif score_set >= 3 and score_set > score_loc and (cue_set >= 2 or cue_loc < 3):
        verdict = "studio-set"
        why.append("the frame cues and production account point to a built set")
    elif score_loc >= 3 and score_loc >= score_set:
        verdict = "location"
        if s > 0:
            why.append("the frame reads as a real place; the film also used studios for other scenes")
        else:
            why.append("the film's own account and the frame point to a real place")
    if geo["state"] == "disagrees" and verdict in ("location", "unknown"):
        why.append("visual check against today's street view contradicts the claimed spot")
    if geo["state"] == "site-only":
        why.append("filming venue is pinned at site level without pixel-level camera lock (e.g. rebuilt or off-road)")
    elif geo["state"] == "uncovered":
        why.append("no street-view panorama covers the camera position, so geometry neither confirms nor denies")
    elif geo["state"] == "unmatched":
        why.append("automatic SIFT did not lock onto a nearby panorama (<15 inliers); confirm by eye or modern photos")
    if not why:
        why.append("the evidence does not separate a real place from a set")
    return {"verdict": verdict, "scores": {"set": score_set, "location": score_loc, "vfx": score_vfx}, "why": why}


def visitable_of(verdict: str, access: str) -> tuple[bool, str]:
    """Return (visitable_bool, visitable_status) separating confirmed non-visitable from unverified access."""
    if verdict in ("studio-set", "vfx", "unknown"):
        return False, "no"
    if access == "public":
        return True, "yes"
    if access == "restricted":
        return (verdict == "location"), ("restricted" if verdict == "location" else "no")
    if access == "private":
        return False, "no"
    return False, "unknown"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--film", type=Path, required=True)
    ap.add_argument("--align", type=Path)
    ap.add_argument("--cue", action="append", default=[], help="a frame cue, verbatim, repeatable")
    ap.add_argument("--cue-side", action="append", default=[], choices=["set", "location", "vfx"],
                    help="which way each --cue points, in the same order")
    ap.add_argument("--cue-weight", action="append", default=[], type=int, help="1 weak, 2 clear, 3 decisive, in order")
    ap.add_argument("--geometry-contradicts", action="store_true",
                    help="set when visual inspection confirms today's street view contradicts the frame")
    ap.add_argument("--access", default="unknown", choices=["public", "private", "restricted", "unknown"],
                    help="can a visitor stand at the spot?")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    if args.cue and len(args.cue_side) != len(args.cue):
        print(f"warning: {len(args.cue)} --cue(s) given with {len(args.cue_side)} --cue-side(s); "
              "missing sides default to 'set'", file=sys.stderr)
    film = json.loads(args.film.read_text(encoding="utf-8"))
    align = json.loads(args.align.read_text(encoding="utf-8")) if args.align else None
    cues = []
    for i, text in enumerate(args.cue):
        side = args.cue_side[i] if i < len(args.cue_side) else "set"
        weight = max(1, min(3, args.cue_weight[i] if i < len(args.cue_weight) else 1))
        cues.append({"text": text, "side": side, "weight": weight})
    fe = film_evidence(film)
    ge = geometry_evidence(align, contradicts=args.geometry_contradicts)
    d = decide(fe, cues, ge)
    visitable, visitable_status = visitable_of(d["verdict"], args.access)
    out = {
        "film": ((film.get("best") or {}).get("title")),
        "verdict": d["verdict"], "scores": d["scores"], "why": d["why"],
        "evidence": {"film": fe, "frame_cues": cues, "geometry": ge},
        "access": args.access, "visitable": visitable, "visitable_status": visitable_status,
        "what_would_settle_it": {
            "unknown": "find one production fact (a location manager's interview, a studio's production notes) or "
                       "compare the frame with a photograph of the claimed place",
            "location": "compare three invariant features in a ground-level photo of the spot; the card may then "
                        "state the position",
            "studio-set": "look for the set in the studio's archive or on a studio tour; a set can still be visited "
                          "as a set, and the card should say so",
            "hybrid": "decide which parts of the frame are real: the card lists the real part only",
            "vfx": "the place in the frame does not exist; the card names the real shooting site instead",
        }[d["verdict"]],
        "card_rule": ("a check-in card is written only for a location or for the real part of a hybrid; for a set the "
                      "card names the studio and says what a visitor can actually see"),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"verdict: {out['verdict']}  scores {out['scores']}")
    for w in out["why"]:
        print(f"  - {w}")
    print(f"  film sentences: {len(fe['set'])} set, {len(fe['location'])} location, {len(fe['vfx'])} effects")
    for c in cues:
        print(f"  cue ({c['side']} x{c['weight']}): {c['text']}")
    print(f"  geometry: {ge['state']} — {ge.get('detail', '')}")
    print(f"  access: {args.access}; visitable: {visitable} ({visitable_status})")
    print(f"-> {args.out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
