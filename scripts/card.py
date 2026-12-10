#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy"]
# ///
"""The check-in card: where to stand, which way to face, what lens, when, and what changed.

  card.py --film film.json --pose align.json [--still still.json] [--thennow thennow.json]
          [--light light.json] [--setgate setgate.json] [--notes notes.md]
          [--lang auto|en|zh] --out card.jpg

Accepts either reframe.py's align.json (street-view alignment) or vendored geo-sleuth pose.py's
solved JSON (3D control-point resection for steps, parks, waterfronts and mountain viewpoints).
Every number on the card traces back to a command that ran; it refuses to print a coordinate when
the pose is unverified or the gate calls the frame a set or effects work.

The still is shown small and credited; movie stills belong to their owners and the card is for the
fan's own use.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vendor  # noqa: E402
import geo  # noqa: E402  (vendored)

W = 1600
MARGIN = 60
NO_START = set("。，、；：！？）》”’】」』〉》.,!?;:)]}%~·")
NO_END = set("（《“‘【「『〈([{")
TOKEN_RE = re.compile(r"https?://\S+|[A-Za-z0-9]+(?:[._:/@?=&%+\-#'][A-Za-z0-9]+)*|\s+|.", re.UNICODE)
CJK_RE = re.compile(r"[\u4e00-\u9fff]")

STRINGS = {
    "zh": {
        "unconfirmed_film": "未确认影片",
        "director": "导演 ",
        "default_scene": "取景打卡卡",
        "sec_how": "怎么站、怎么拍",
        "sec_nav": "导航",
        "sec_notes": "变化与提示",
        "k_coords": "坐标 (WGS84)",
        "k_coords_none": "坐标",
        "k_heading": "朝向 / 俯仰",
        "k_fov": "视角 / 等效焦段",
        "k_source": "定位来源",
        "k_pose_note": "机位说明",
        "k_roll": "画面倾斜",
        "k_access": "现场可达性",
        "k_aspect": "画幅",
        "k_ref_cmp": "实景参考对比",
        "k_then": "当年对比",
        "k_now": "现在",
        "k_change": "变化面积",
        "k_light_best": "光线最接近",
        "k_light": "光线",
        "k_conf_prefix": "置信度·",
        "conf_film": "影片识别",
        "conf_pos": "位置",
        "conf_angle": "机位角度",
        "conf_gate": "实景/棚拍",
        "conf_visit": "可打卡",
        "tier": {"high": "高", "medium": "中", "low": "低", "unconfirmed": "未确认", "unsolved": "未求得"},
        "gate": {"location": "实景", "hybrid": "混合", "studio-set": "棚内搭景", "vfx": "特效", "unknown": "未定"},
        "visit": {"yes": "是", "restricted": "受限可访", "unknown": "未核实", "no": "否"},
        "access": {
            "public": "公共区域，可自由抵达",
            "restricted": "受限区域（可能需购票、预约或限时段开放）",
            "private": "私人或封闭区域（请止步于最近公共点，勿进入）",
            "unknown": "可达性未核实，出行前请确认现场开放情况",
        },
        "still_cap": "剧照（用户提供，版权归原作者）",
        "then_cap": "当年街景（{date}）",
        "now_ref_cap": "现在：实拍参考图（{date}）",
        "now_sv_cap": "现在：同机位街景（{date}）",
        "now_unmatched_cap": "候选点附近街景（与剧照不匹配，仅供参照）",
        "sat_cap": "卫星图：机位与视野扇形（{src}，WGS84）",
        "sat_google": "Google 卫星影像",
        "sat_esri": "Esri 卫星影像",
        "marker": "机位",
        "amap": "高德地图",
        "bmap": "百度地图",
        "no_pose": "未求得：没有可用的机位解，本卡不给出位置",
        "pose_low_sv": "未给出：最佳位姿只有 {inl} 个内点（门槛 15）",
        "pose_low_res": "未给出：3D 反解残差或控点数未达门槛（{pts} 点，RMS {rms:.1f} px）",
        "pose_gate_block": "未给出：闸门判定为{v}，非可站立实景",
        "footer": ("本卡由 cine-sleuth 生成：坐标来自街景对齐或三维控点反解，非影片官方资料。剧照版权归原作者所有，"
                   "仅供个人打卡参考；请勿进入私人领地、攀爬或拍摄受限区域。"),
    },
    "en": {
        "unconfirmed_film": "Unconfirmed Film",
        "director": "Dir. ",
        "default_scene": "Filming Location Check-In Card",
        "sec_how": "Where to Stand & How to Frame",
        "sec_nav": "Navigation",
        "sec_notes": "Notes & What Changed",
        "k_coords": "Coordinates (WGS84)",
        "k_coords_none": "Coordinates",
        "k_heading": "Heading / Pitch",
        "k_fov": "FOV / 35mm Equiv.",
        "k_source": "Pose Source",
        "k_pose_note": "Camera Position",
        "k_roll": "Frame Roll",
        "k_access": "Site Access",
        "k_aspect": "Aspect Ratio",
        "k_ref_cmp": "Reference Photo",
        "k_then": "Historical Capture",
        "k_now": "Latest Capture",
        "k_change": "Changed Area",
        "k_light_best": "Best Matching Light",
        "k_light": "Daylight & Golden Hour",
        "k_conf_prefix": "Confidence · ",
        "conf_film": "Film ID",
        "conf_pos": "Position",
        "conf_angle": "Camera Angle",
        "conf_gate": "Place / Set",
        "conf_visit": "Visitable",
        "tier": {"high": "High", "medium": "Medium", "low": "Low", "unconfirmed": "Unconfirmed", "unsolved": "Unsolved"},
        "gate": {"location": "Real Location", "hybrid": "Hybrid (Location + Set/VFX)", "studio-set": "Studio Set", "vfx": "VFX", "unknown": "Unknown"},
        "visit": {"yes": "Yes", "restricted": "Restricted", "unknown": "Unverified", "no": "No"},
        "access": {
            "public": "Public space, open access",
            "restricted": "Restricted access (tickets, hours, or permit may apply)",
            "private": "Private or closed site — stop at the nearest public viewpoint",
            "unknown": "Access unverified; check site rules before visiting",
        },
        "still_cap": "Film still (user-supplied)",
        "then_cap": "Historical Street View ({date})",
        "now_ref_cap": "Now: reference photo ({date})",
        "now_sv_cap": "Now: matched Street View ({date})",
        "now_unmatched_cap": "Nearby Street View (does not match the still; reference only)",
        "sat_cap": "Satellite view: camera position and field-of-view wedge ({src}, WGS84)",
        "sat_google": "Google Satellite",
        "sat_esri": "Esri World Imagery",
        "marker": "Camera",
        "amap": "Amap (GCJ-02)",
        "bmap": "Baidu Maps (BD-09)",
        "no_pose": "Withheld: no verified camera pose available",
        "pose_low_sv": "Withheld: best pose has only {inl} inliers (floor 15)",
        "pose_low_res": "Withheld: 3D resection did not meet threshold ({pts} pts, RMS {rms:.1f} px)",
        "pose_gate_block": "Withheld: gate verdict is {v} (not a visitable real location)",
        "footer": ("Generated by cine-sleuth: coordinates come from street-view alignment or 3D landmark resection, "
                   "not official studio records. Film stills belong to their copyright holders; personal reference only. "
                   "Respect private property and site photography rules."),
    },
}


def load(p: Path | None) -> dict | None:
    if p and p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return None


def detect_lang(choice: str, title: str, scene: str | None, notes: str) -> str:
    if choice in ("en", "zh"):
        return choice
    sample = " ".join(x for x in (scene or "", notes, title) if x)
    return "zh" if CJK_RE.search(sample) else "en"


def wrap(d: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    """Word- and CJK-aware line wrap with kinsoku (keeps English words intact and avoids line-leading punctuation)."""
    raw_tokens = TOKEN_RE.findall(text)
    tokens: list[str] = []
    carry = ""
    for tok in raw_tokens:
        if tok.isspace():
            if carry:
                tokens.append(carry)
                carry = ""
            tokens.append(" ")
        elif tok in NO_END:
            carry += tok
        elif tok in NO_START and tokens and tokens[-1] != " " and not carry:
            tokens[-1] += tok
        else:
            tokens.append(carry + tok)
            carry = ""
    if carry:
        tokens.append(carry)

    lines: list[str] = []
    cur = ""
    for tok in tokens:
        if tok == " ":
            if cur and not cur.endswith(" "):
                if d.textlength(cur + " ", font=font) <= width:
                    cur += " "
            continue
        trial = cur + tok
        if d.textlength(trial, font=font) <= width:
            cur = trial
            continue
        if cur.strip():
            lines.append(cur.rstrip())
            cur = ""
        if d.textlength(tok, font=font) <= width:
            cur = tok
        else:
            piece = ""
            for ch in tok:
                if piece and d.textlength(piece + ch, font=font) > width:
                    lines.append(piece)
                    piece = ch
                else:
                    piece += ch
            cur = piece
    if cur.strip():
        lines.append(cur.rstrip())
    return lines or [""]


def confidence(pose: dict | None, film: dict | None, gate: dict | None, lang: str = "zh") -> dict:
    L = STRINGS[lang]
    T = L["tier"]
    out = {}
    if film and film.get("best"):
        cands = film.get("candidates") or []
        top = film["best"].get("score", 0)
        best_qid = film["best"].get("qid")
        second = next((c["score"] for c in cands
                       if c["title"] != film["best"]["title"] and (not best_qid or c.get("qid") != best_qid)), 0)
        gap = top - second
        same_qid_langs = len({c.get("lang") for c in cands if best_qid and c.get("qid") == best_qid and c.get("score", 0) > 0})
        if (gap >= 2 and top >= 2) or (same_qid_langs >= 2 and top >= 4):
            out[L["conf_film"]] = T["high"]
        elif gap >= 1 and top >= 2:
            out[L["conf_film"]] = T["medium"]
        else:
            out[L["conf_film"]] = T["low"]
    else:
        out[L["conf_film"]] = T["unconfirmed"]

    np_pose = _vendor.normalize_pose(pose)
    if np_pose:
        if np_pose["source_kind"] == "resection":
            rms, rad, pts, dof = np_pose["rms_px"], np_pose["radius_m"], np_pose["points"], np_pose["dof"]
            pos_key = ("high" if rms <= 8.0 and rad <= 25.0 and pts >= 5 and dof >= 2
                       else "medium" if np_pose["verified"] else "low")
            ang_key = ("high" if pos_key == "high" and abs(np_pose["roll"]) <= 5.0
                       else "medium" if np_pose["verified"] else "low")
        else:
            inl, sem = np_pose["inliers"], np_pose["semantic_locked"]
            bom, spread = np_pose["best_over_median"] or 0, np_pose["spread_m"]
            pos_key = ("high" if inl >= 30 and bom >= 10 and spread <= 15
                       else "medium" if (inl >= 15 or sem) else "low")
            ang_key = ("high" if pos_key == "high" and 0.9 <= np_pose["zoom"] <= 1.1 and abs(np_pose["roll"]) <= 5
                       else "medium" if (inl >= 15 or sem) else "low")
        out[L["conf_pos"]] = T[pos_key]
        out[L["conf_angle"]] = T[ang_key]
    else:
        out[L["conf_pos"]] = out[L["conf_angle"]] = T["unsolved"]

    if gate:
        out[L["conf_gate"]] = L["gate"].get(gate.get("verdict", ""), L["gate"]["unknown"])
        vs = gate.get("visitable_status")
        if vs is None:
            vs = "yes" if gate.get("visitable") else "no"
        out[L["conf_visit"]] = L["visit"].get(vs, L["visit"]["no"])
    return out


def links(lat: float, lon: float, lang: str = "zh") -> list[tuple[str, str]]:
    L = STRINGS[lang]
    out = [("Google Maps", f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}"),
           ("Apple Maps", f"https://maps.apple.com/?ll={lat:.6f},{lon:.6f}&q={lat:.6f},{lon:.6f}"),
           ("OpenStreetMap", f"https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lon:.6f}#map=19/{lat:.6f}/{lon:.6f}")]
    if not geo._out_of_china(lat, lon):
        glat, glon = geo.wgs2gcj(lat, lon)
        out.append((L["amap"], f"https://uri.amap.com/marker?position={glon:.6f},{glat:.6f}"))
        blat, blon = geo.gcj2bd(glat, glon)
        out.append((L["bmap"], f"https://api.map.baidu.com/marker?location={blat:.6f},{blon:.6f}&output=html"))
    return out


def satellite(lat: float, lon: float, heading: float, hfov: float, work: Path,
              lang: str = "zh", proxy: str | None = None, timeout: int = 90) -> tuple[Image.Image | None, str]:
    """Satellite crop with the spot and view wedge; tries Google first, then falls back to Esri World Imagery."""
    L = STRINGS[lang]
    work.mkdir(parents=True, exist_ok=True)
    pts = work / "map_pts.json"
    pts.write_text(json.dumps({L["marker"]: [lat, lon]}, ensure_ascii=False), encoding="utf-8")
    proxy_args = ["--proxy", proxy] if proxy else []
    for src, label in (("google", L["sat_google"]), ("esri", L["sat_esri"])):
        raw = work / f"map_raw_{src}.jpg"
        out = work / f"map_{src}.jpg"
        try:
            _vendor.run_vendor("tiles.py", "fetch", f"{lat},{lon}", "--zoom", "19", "--radius", "3",
                               "--source", src, *proxy_args, "--out", str(raw), timeout=timeout)
            if not raw.exists():
                continue
            raw_im = Image.open(raw).convert("RGB")
            if float(np.asarray(raw_im.resize((64, 64))).mean()) <= 12.0:
                print(f"  {src} satellite tiles came back empty; trying next source", file=sys.stderr)
                continue
            _vendor.run_vendor("tiles.py", "mark", str(raw), "--points", str(pts), "--label", "--sector",
                               f"{lat},{lon},{heading:.1f},{hfov:.1f},120", "--out", str(out), timeout=timeout)
            if out.exists():
                return Image.open(out).convert("RGB"), label
        except Exception as e:  # noqa: BLE001
            print(f"  {src} satellite map skipped: {str(e)[:120]}", file=sys.stderr)
    return None, ""


class _GrowCanvas:
    """RGB canvas that grows vertically on demand so long check-in cards are never clipped."""

    def __init__(self, width: int, init_h: int = 2400, bg: tuple[int, int, int] = (250, 248, 244)):
        self.width = width
        self.bg = bg
        self.img = Image.new("RGB", (width, init_h), bg)
        self.draw = ImageDraw.Draw(self.img)

    def ensure(self, min_h: int) -> None:
        if min_h <= self.img.size[1]:
            return
        new_h = max(min_h + 400, int(self.img.size[1] * 1.5))
        bigger = Image.new("RGB", (self.width, new_h), self.bg)
        bigger.paste(self.img, (0, 0))
        self.img = bigger
        self.draw = ImageDraw.Draw(self.img)


def _verdict_text(v: str, lang: str) -> str:
    if lang == "en":
        return v
    if v == "same view":
        return "同视角高置信对齐"
    if v.startswith("weak match"):
        return "弱特征匹配，年代或画质差异请目视核对"
    if v.startswith("does not show"):
        return "该期抓拍未覆盖同一视角"
    if v == "aligned reference photo":
        return "实拍参考图已几何对齐"
    if v.startswith("weak geometric"):
        return "实拍参考图弱对齐"
    if v.startswith("same landmark"):
        return "同地标确认，机位视差较大故无拉伸并排对照"
    if v.startswith("unaligned"):
        return "实拍参考图并排对照"
    return v


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--film", type=Path)
    ap.add_argument("--still", type=Path, help="still.json from still.py")
    ap.add_argument("--pose", type=Path, help="align.json from reframe.py OR solved JSON from pose.py")
    ap.add_argument("--thennow", type=Path, help="thennow.json")
    ap.add_argument("--light", type=Path, help="light.json")
    ap.add_argument("--setgate", type=Path, help="setgate.json")
    ap.add_argument("--notes", type=Path, help="markdown or plain text: what changed, how to get there, safety")
    ap.add_argument("--title", help="override the film title on the card")
    ap.add_argument("--scene", help="one line naming the scene, e.g. 'Mouth of Truth, morning'")
    ap.add_argument("--lang", default="auto", choices=["auto", "en", "zh"],
                    help="card UI language (auto infers zh if title/scene/notes has Chinese, else en)")
    ap.add_argument("--proxy", default=None, help=_vendor.PROXY_HELP)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    film, pose_raw, still = load(args.film), load(args.pose), load(args.still)
    thennow, light, gate = load(args.thennow), load(args.light), load(args.setgate)
    if thennow and thennow.get("error"):
        thennow = None
    notes = args.notes.read_text(encoding="utf-8").strip() if args.notes and args.notes.exists() else ""

    raw_title = args.title or ((film or {}).get("best") or {}).get("title") or ""
    lang = detect_lang(args.lang, raw_title, args.scene, notes)
    L = STRINGS[lang]
    if not raw_title:
        raw_title = L["unconfirmed_film"]
    f_title = re.sub(r"\s*\((?:\d{4}\s+film|film|\d{4}年?电[影視]|电[影視]|電影)\)$", "", raw_title, flags=re.I).strip() or raw_title
    f_year = ((film or {}).get("best") or {}).get("year")
    f_dir = ", ".join((d.get("name_en") if lang == "en" else None) or d["name"] for d in (((film or {}).get("best") or {}).get("wikidata") or {}).get("directors", [])
                      if not re.fullmatch(r"Q\d+", str(d.get("name", ""))))
    conf = confidence(pose_raw, film, gate, lang=lang)
    np_pose = _vendor.normalize_pose(pose_raw)

    pose_ok = bool(np_pose and np_pose["verified"]) and (
        gate is None or gate.get("verdict") in ("location", "hybrid", "unknown"))
    pose_reason = ""
    if np_pose and not pose_ok:
        if not np_pose["verified"]:
            if np_pose["source_kind"] == "resection":
                pose_reason = L["pose_low_res"].format(pts=np_pose["points"], rms=np_pose["rms_px"])
            else:
                pose_reason = L["pose_low_sv"].format(inl=np_pose["inliers"])
        else:
            v_lbl = L["gate"].get((gate or {}).get("verdict", ""), (gate or {}).get("verdict", ""))
            pose_reason = L["pose_gate_block"].format(v=v_lbl)
        conf[L["conf_pos"]] = conf[L["conf_angle"]] = L["tier"]["unsolved"]

    f_h1, f_h2, f_body, f_small = (_vendor.font(54), _vendor.font(34), _vendor.font(26), _vendor.font(22))
    rows: list[tuple[str, str]] = []
    if pose_ok and np_pose:
        rows += [(L["k_coords"], f"{np_pose['lat']:.6f}, {np_pose['lon']:.6f}"),
                 (L["k_heading"], f"{np_pose['heading']:.0f}° / {np_pose['pitch']:+.0f}°"),
                 (L["k_fov"], f"{np_pose['hfov']:.0f}° / {np_pose['equiv_focal_mm']:.0f} mm")]
        if np_pose["source_kind"] == "resection":
            h_txt = f", eye/cam height {np_pose['height_m']} m" if np_pose.get("height_m") is not None else ""
            if lang == "zh":
                rows.append((L["k_source"], "三维控点几何反解（pose.py）"))
                rows.append((L["k_pose_note"], f"非街景车位置；{np_pose['points']} 个三维控点，重投影 RMS {np_pose['rms_px']:.1f} px，"
                                               f"95% 误差半径 ±{np_pose['radius_m']:.0f} m"
                                               + (f"，机位高程 {np_pose['height_m']} m" if np_pose.get("height_m") is not None else "")))
            else:
                rows.append((L["k_source"], "3D landmark resection (pose.py)"))
                rows.append((L["k_pose_note"], f"Solved from {np_pose['points']} control points (RMS {np_pose['rms_px']:.1f} px, "
                                               f"95% radius ±{np_pose['radius_m']:.0f} m{h_txt})"))
        else:
            eng = np_pose["engine_label"]
            if lang == "en" and eng == "百度街景":
                eng = "Baidu Panoramas"
            dt = np_pose["date"]
            if lang == "zh":
                rows.append((L["k_source"], f"{eng}{'，抓拍 ' + dt if dt else ''}"))
                if np_pose["confidence_basis"] == "dino-semantic":
                    d = np_pose.get("dino") or {}
                    pnote = (f"街景车位置；实拍机位在其 {np_pose['spread_m']:.0f} m 邻域内，DINOv2 语义几何对齐"
                             f"（sim {d.get('glob_sim', 0):.2f} / {d.get('inliers', 0)} 块，RootSIFT {np_pose['inliers']} 内点，须目视复核 3 处特征）")
                else:
                    pnote = (f"街景车位置；实拍机位在其 {np_pose['spread_m']:.0f} m 邻域内，"
                             f"对齐内点 {np_pose['inliers']}（中位 {np_pose['coarse_median']}）")
            else:
                rows.append((L["k_source"], f"{eng}{', capture ' + dt if dt else ''}"))
                if np_pose["confidence_basis"] == "dino-semantic":
                    d = np_pose.get("dino") or {}
                    pnote = (f"Street-view car position (spread {np_pose['spread_m']:.0f} m); DINOv2 semantic-patch alignment "
                             f"(sim {d.get('glob_sim', 0):.2f}, {d.get('inliers', 0)} patches, RootSIFT {np_pose['inliers']} inliers; confirm 3 features by eye)")
                else:
                    pnote = (f"Street-view car position (spread {np_pose['spread_m']:.0f} m); "
                             f"{np_pose['inliers']} RootSIFT inliers (sweep median {np_pose['coarse_median']})")
            rows.append((L["k_pose_note"], pnote))
        if abs(np_pose["roll"]) >= 1.0:
            rows.append((L["k_roll"], f"{np_pose['roll']:+.0f}°"))
    else:
        rows.append((L["k_coords_none"], pose_reason or L["no_pose"]))

    if gate:
        rows.append((L["k_access"], L["access"].get(gate.get("access", "unknown"), L["access"]["unknown"])))
    if still:
        rows.append((L["k_aspect"], f"{still['aspect']} — {still['format']['format']}"))
    if thennow:
        caps = thennow.get("captures", {})
        if thennow.get("mode") == "reference-photo" and "now" in caps:
            c = caps["now"]
            vt = _verdict_text(c.get("verdict", ""), lang)
            rows.append((L["k_ref_cmp"], f"{c.get('date', 'unknown')} ({c.get('source', 'photo')}, {vt})"))
        else:
            if "then" in caps:
                td = _vendor.fmt_date(caps["then"].get("date")) or ("未知" if lang == "zh" else "unknown")
                gap = thennow.get("metrics", {}).get("years_film_to_then")
                vt = _verdict_text(caps["then"].get("verdict", ""), lang)
                if lang == "zh":
                    gap_s = f"，距上映 {gap:+d} 年" if gap is not None else ""
                    rows.append((L["k_then"], f"街景 {td}{gap_s}（{vt}）"))
                else:
                    gap_s = f" ({gap:+d}y from release)" if gap is not None else ""
                    rows.append((L["k_then"], f"Capture {td}{gap_s} — {vt}"))
            if "now" in caps:
                nd = _vendor.fmt_date(caps["now"].get("date")) or ("未知" if lang == "zh" else "unknown")
                rows.append((L["k_now"], (f"街景 {nd}" if lang == "zh" else f"Capture {nd}")))
        if (thennow.get("metrics", {}).get("change_map_reliable")
                and thennow.get("metrics", {}).get("changed_area_fraction") is not None):
            pct = thennow["metrics"]["changed_area_fraction"] * 100
            rows.append((L["k_change"], (f"{pct:.0f}% 的画面边缘发生变化" if lang == "zh" else f"{pct:.0f}% of aligned frame edges differ")))

    if light:
        bm = light.get("by_month") or {}
        if bm:
            best = max(bm.items(), key=lambda kv: kv[1]["days"])
            az = (light["heading"] + (light["sun_rel"] or 0)) % 360
            if lang == "zh":
                rows.append((L["k_light_best"], f"{best[0]} 前后 {best[1]['window']}（太阳方位 {az:.0f}°）"))
            else:
                rows.append((L["k_light_best"], f"Around {best[0]}, {best[1]['window']} (sun azimuth {az:.0f}°)"))
        else:
            days = light.get("days") or []
            today = datetime.now().date().isoformat()
            d0 = min(days, key=lambda d: abs((date.fromisoformat(d["date"]) - date.fromisoformat(today)).days)) if days else {}
            if lang == "zh":
                mg = f"（清晨黄金时刻至 {d0['golden_morning_end']}）" if d0.get("golden_morning_end") else ""
                rows.append((L["k_light"], f"日出 {d0.get('sunrise')}{mg}，日落 {d0.get('sunset')}，"
                                           f"傍晚黄金时刻自 {d0.get('golden_evening')}（{d0.get('date', '')}）"))
            else:
                mg = f" (morning golden to {d0['golden_morning_end']})" if d0.get("golden_morning_end") else ""
                rows.append((L["k_light"], f"Sunrise {d0.get('sunrise')}{mg}, sunset {d0.get('sunset')}, "
                                           f"evening golden from {d0.get('golden_evening')} ({d0.get('date', '')})"))
    for k, v in conf.items():
        rows.append((f"{L['k_conf_prefix']}{k}", v))

    # Visual strip (resolving relative paths safely across cwds)
    imgs: list[tuple[Image.Image, str]] = []
    still_path = (_vendor.resolve_file((still.get("files") or {}).get("frame"), args.still.parent if args.still else None)
                  if still else None)
    if not still_path and np_pose:
        still_path = _vendor.resolve_file(np_pose.get("still"), args.pose.parent if args.pose else None)
    if still_path:
        imgs.append((Image.open(still_path).convert("RGB"), L["still_cap"]))

    tn_base = args.thennow.parent if args.thennow else None
    if thennow and (thennow.get("files") or {}).get("then_view"):
        t_cap = (thennow.get("captures") or {}).get("then") or {}
        if not str(t_cap.get("verdict", "")).startswith("does not show"):
            tp = _vendor.resolve_file(thennow["files"]["then_view"], tn_base)
            if tp:
                tim = Image.open(tp).convert("RGB")
                if float(np.asarray(tim.resize((64, 64))).mean()) > 5.0:
                    td = _vendor.fmt_date(t_cap.get("date")) or "?"
                    imgs.append((tim, L["then_cap"].format(date=td)))

    now_added = False
    if thennow and (thennow.get("files") or {}).get("now_view"):
        np_path = _vendor.resolve_file(thennow["files"]["now_view"], tn_base)
        if np_path:
            nc = (thennow.get("captures") or {}).get("now") or {}
            nd = _vendor.fmt_date(nc.get("date")) or "?"
            cap = L["now_ref_cap"].format(date=nd) if thennow.get("mode") == "reference-photo" else L["now_sv_cap"].format(date=nd)
            imgs.append((Image.open(np_path).convert("RGB"), cap))
            now_added = True
    if not now_added and args.pose:
        cand = args.pose.with_name(args.pose.stem + "_best_view.jpg")
        if cand.exists():
            dt = (np_pose or {}).get("date") or "?"
            cap = L["now_sv_cap"].format(date=dt) if pose_ok else L["now_unmatched_cap"]
            imgs.append((Image.open(cand).convert("RGB"), cap))

    map_img, map_label = (None, "")
    if pose_ok and np_pose:
        map_img, map_label = satellite(np_pose["lat"], np_pose["lon"], np_pose["heading"],
                                       np_pose["hfov"], args.out.parent / "card_work", lang=lang, proxy=args.proxy)

    canvas = _GrowCanvas(W)
    canvas.draw.rectangle([0, 0, W, 150], fill=(24, 28, 36))
    canvas.draw.text((MARGIN, 26), f"{f_title}" + (f"  ({f_year})" if f_year else ""), fill=(255, 255, 255), font=f_h1)
    canvas.draw.text((MARGIN, 100), (f"{L['director']}{f_dir}  ·  " if f_dir else "") + (args.scene or L["default_scene"]),
                     fill=(200, 205, 215), font=f_small)
    y = 180

    if imgs:
        n_img = min(len(imgs), 3)
        gap = 24
        slot_w = (W - 2 * MARGIN - gap * (n_img - 1)) // n_img
        max_h = 440 if n_img <= 2 else 340
        resized = []
        for im, cap in imgs[:n_img]:
            scale = min(slot_w / im.size[0], max_h / im.size[1])
            nw, nh = max(1, int(round(im.size[0] * scale))), max(1, int(round(im.size[1] * scale)))
            resized.append((im.resize((nw, nh), Image.LANCZOS), cap))
        row_h = max(im.size[1] for im, _ in resized)
        canvas.ensure(y + row_h + 60)
        for i, (im, cap) in enumerate(resized):
            x = MARGIN + i * (slot_w + gap)
            py = y + (row_h - im.size[1]) // 2
            canvas.img.paste(im, (x, py))
            cap_lines = wrap(canvas.draw, cap, f_small, slot_w)
            canvas.draw.text((x, y + row_h + 8), cap_lines[0], fill=(60, 60, 60), font=f_small)
        y += row_h + 48

    if map_img is not None:
        mw = W - 2 * MARGIN
        mh = int(mw * 0.40)
        sw, sh = map_img.size
        target_h = min(sh, int(round(sw * (mh / float(mw)))))
        top = max(0, (sh - target_h) // 2)
        m_crop = map_img.crop((0, top, sw, top + target_h)).resize((mw, mh), Image.LANCZOS)
        canvas.ensure(y + mh + 60)
        canvas.img.paste(m_crop, (MARGIN, y))
        canvas.draw.text((MARGIN, y + mh + 8), L["sat_cap"].format(src=map_label), fill=(60, 60, 60), font=f_small)
        y += mh + 48

    max_kw = max((canvas.draw.textlength(k, font=f_body) for k, _ in rows), default=300)
    label_col = max(340 if lang == "en" else 320, int(max_kw) + 32)
    canvas.ensure(y + 120)
    canvas.draw.text((MARGIN, y), L["sec_how"], fill=(24, 28, 36), font=f_h2)
    y += 52
    for k, v in rows:
        wrapped = wrap(canvas.draw, str(v), f_body, W - MARGIN - label_col - 60)
        canvas.ensure(y + 36 * len(wrapped) + 20)
        canvas.draw.text((MARGIN, y), k, fill=(90, 90, 90), font=f_body)
        for line in wrapped:
            canvas.draw.text((MARGIN + label_col, y), line, fill=(20, 20, 20), font=f_body)
            y += 36
        y += 8

    if pose_ok and np_pose:
        y += 10
        canvas.ensure(y + 80)
        canvas.draw.text((MARGIN, y), L["sec_nav"], fill=(24, 28, 36), font=f_h2)
        y += 50
        for name, url in links(np_pose["lat"], np_pose["lon"], lang=lang):
            wrapped = wrap(canvas.draw, url, f_small, W - MARGIN - label_col - 60)
            canvas.ensure(y + 30 * len(wrapped) + 16)
            canvas.draw.text((MARGIN, y), f"{name}:", fill=(90, 90, 90), font=f_body)
            for line in wrapped:
                canvas.draw.text((MARGIN + label_col, y), line, fill=(20, 60, 140), font=f_small)
                y += 30
            y += 6

    if notes:
        y += 12
        canvas.ensure(y + 80)
        canvas.draw.text((MARGIN, y), L["sec_notes"], fill=(24, 28, 36), font=f_h2)
        y += 52
        for para in notes.split("\n"):
            if not para.strip():
                y += 14
                continue
            wrapped = wrap(canvas.draw, para.strip(), f_body, W - 2 * MARGIN)
            canvas.ensure(y + 36 * len(wrapped) + 20)
            for line in wrapped:
                canvas.draw.text((MARGIN, y), line, fill=(20, 20, 20), font=f_body)
                y += 36

    y += 20
    foot_lines = wrap(canvas.draw, L["footer"], f_small, W - 2 * MARGIN)
    canvas.ensure(y + 30 * len(foot_lines) + MARGIN + 20)
    canvas.draw.line([(MARGIN, y), (W - MARGIN, y)], fill=(200, 200, 200), width=2)
    y += 14
    for line in foot_lines:
        canvas.draw.text((MARGIN, y), line, fill=(110, 110, 110), font=f_small)
        y += 30

    final = canvas.img.crop((0, 0, W, y + MARGIN))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    final.save(args.out, quality=92)
    print(f"card ({lang}): {args.out}  ({final.size[0]}x{final.size[1]})")
    for k, v in rows:
        print(f"  {k}: {v}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
