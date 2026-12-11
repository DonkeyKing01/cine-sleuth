#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy"]
# ///
"""Bootstrap for the vendored geo-sleuth scripts plus the small helpers the film layer shares.

Importing this module puts vendor/geo-sleuth/scripts on sys.path, so the film-layer scripts can
`import gsv`, `import geo`, `import sun` … directly. Nothing under vendor/ is modified.
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
VENDOR = SKILL_DIR / "vendor" / "geo-sleuth"
VENDOR_SCRIPTS = VENDOR / "scripts"
if str(VENDOR_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(VENDOR_SCRIPTS))

from _net import PROXY_HELP, curl_args, fetch_bytes, resolve_proxy  # noqa: E402

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
WIKI_UA = "kino-sleuth/1.2 (https://github.com/DonkeyKing01/kino-sleuth; film-location-research)"


def neg_coords(argv: list[str]) -> list[str]:
    """Prefix negative coordinate pairs (e.g. -33.86,151.21) with a space so argparse treats them as values."""
    return [" " + a if re.match(r"^-\d[\d.]*(,-?[\d.]+)+$", a) else a for a in argv]


def is_mainland_china(lat: float, lon: float) -> bool:
    """True for mainland China (Baidu Panoramas / GCJ-02); False for Hong Kong, Macau, Taiwan and overseas."""
    import geo
    if geo._out_of_china(lat, lon):
        return False
    # Exclude Hong Kong, Macau, and Taiwan (all have full Google Street View & WGS84 mapping).
    if 22.14 <= lat <= 22.56 and 113.82 <= lon <= 114.45:
        return False  # Hong Kong
    if 22.10 <= lat <= 22.22 and 113.52 <= lon <= 113.60:
        return False  # Macau
    if 21.85 <= lat <= 25.35 and 119.30 <= lon <= 122.10:
        return False  # Taiwan
    return True


def parse_latlon(s: str) -> tuple[float, float]:
    """Parse 'lat,lon' with range validation."""
    parts = [x.strip() for x in s.split(",")]
    if len(parts) != 2:
        raise ValueError(f"expected lat,lon; got {s!r}")
    lat, lon = float(parts[0]), float(parts[1])
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        raise ValueError(f"coordinates out of range: {lat},{lon}")
    return lat, lon


def fmt_date(d: str | None) -> str:
    """Format capture dates consistently: YYYYMMDD -> YYYY-MM-DD, leaving YYYY-MM untouched."""
    s = str(d or "").strip()
    if re.fullmatch(r"\d{8}", s):
        return f"{s[:4]}-{s[4:6]}-{s[6:8]}"
    if re.fullmatch(r"\d{6}", s):
        return f"{s[:4]}-{s[4:6]}"
    return s


def cache_dir(name: str) -> Path:
    """Cache root: .kino-cache/<name> in the working directory (KINO_CACHE overrides the root)."""
    p = Path(os.environ.get("KINO_CACHE") or os.environ.get("CINE_CACHE") or ".kino-cache") / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def font(size: int):
    """CJK-capable font, same lookup order as the vendored renderer (GEO_FONT overrides)."""
    from baidu_pano import _font
    return _font(size)


def http_json(url: str, proxy: str | None = None, timeout: int = 30, headers: dict | None = None,
              retries: int = 2, backoff: float = 2.5) -> dict:
    """GET a JSON document with curl (same proxy handling as the vendored clients).

    Public endpoints rate-limit and stall; each attempt gets its own timeout and the call is retried
    with a growing pause, so one slow reply does not end a lookup.
    """
    h = {"User-Agent": UA, "Accept": "application/json", **(headers or {})}
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return json.loads(fetch_bytes(url, proxy, timeout, h).decode("utf-8", "replace"))
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < retries:
                time.sleep(backoff * (attempt + 1))
    raise RuntimeError(f"request failed after {retries + 1} attempts: {url[:120]} ({last})")


def http_text(url: str, proxy: str | None = None, timeout: int = 30, headers: dict | None = None) -> str:
    h = {"User-Agent": UA, **(headers or {})}
    return fetch_bytes(url, proxy, timeout, h).decode("utf-8", "replace")


def http_file(url: str, out: Path, proxy: str | None = None, timeout: int = 60, headers: dict | None = None) -> Path:
    """Download to a file; raises RuntimeError when curl fails."""
    cmd = ["curl", "-q", "-fsSL", "--max-time", str(timeout), *curl_args(proxy),
           "-A", UA, "-o", str(out)]
    for k, v in (headers or {}).items():
        cmd += ["-H", f"{k}: {v}"]
    r = subprocess.run(cmd + [url], capture_output=True)
    if r.returncode:
        raise RuntimeError(f"download failed (curl exit {r.returncode}): {url[:120]}")
    return out


def run_vendor(script: str, *args: str, check: bool = True, timeout: int = 900) -> subprocess.CompletedProcess:
    """Run a vendored geo-sleuth script the documented way: uv run vendor/geo-sleuth/scripts/<script> …"""
    path = VENDOR_SCRIPTS / script
    if not path.exists():
        raise FileNotFoundError(f"vendored script missing: {path}")
    cmd = ["uv", "run", str(path), *[str(a) for a in args]]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                          check=check, encoding="utf-8", errors="replace")


def vendor_commit() -> str:
    f = VENDOR / "UPSTREAM_COMMIT"
    return f.read_text(encoding="utf-8").splitlines()[0].strip() if f.exists() else "unknown"



def resolve_file(path_str: str | None, base_dir: Path | None = None) -> Path | None:
    """Resolve a path recorded in JSON whether run from the original cwd or from another directory."""
    if not path_str:
        return None
    p = Path(path_str)
    if p.exists():
        return p
    if base_dir is not None:
        cand = base_dir / p.name
        if cand.exists():
            return cand
        cand2 = base_dir / p
        if cand2.exists():
            return cand2
    return None


def normalize_pose(raw: dict | None) -> dict | None:
    """Unify reframe.py align.json, vendored pose.py solve JSON, and site.py site.json into one view.

    Returns None when raw is None or holds no coordinate. Preserves clear provenance via source_kind
    and precision_level ('camera' vs 'site'):
      - 'street-view': from reframe.py (car position proxy, inliers / semantic_locked)
      - 'resection':   from vendor/geo-sleuth/scripts/pose.py (3D control-point resection, radius_m, rms_px)
      - 'site':        from site.py pin (confirmed filming venue when pixel-level pose cannot lock)
    """
    if not raw or not isinstance(raw, dict):
        return None
    if raw.get("source_kind") == "site" and raw.get("lat") is not None and raw.get("lon") is not None:
        lat, lon = float(raw["lat"]), float(raw["lon"])
        hd = float(raw["heading"]) % 360.0 if raw.get("heading") is not None else None
        hfov = float(raw.get("hfov") or 65.0)
        rad = float(raw.get("radius_m") if raw.get("radius_m") is not None else 80.0)
        ok_ll = (-90.0 <= lat <= 90.0) and (-180.0 <= lon <= 180.0)
        return {
            "source_kind": "site",
            "precision_level": "site",
            "verified": bool(raw.get("verified", True) and ok_ll),
            "lat": lat,
            "lon": lon,
            "heading": hd,
            "heading_approx": bool(raw.get("heading_approx", hd is not None)),
            "pitch": None,
            "hfov": hfov,
            "equiv_focal_mm": None,
            "roll": 0.0,
            "zoom": 1.0,
            "radius_m": rad,
            "spread_m": rad,
            "inliers": 0,
            "semantic_locked": False,
            "confidence_basis": "site-confirmed",
            "place_name": str(raw.get("place_name") or ""),
            "address": str(raw.get("address") or ""),
            "evidence_source": str(raw.get("evidence_source") or ""),
            "why_site_only": str(raw.get("why_site_only") or ""),
            "engine": "site.py",
            "engine_label": str(raw.get("evidence_source") or "Confirmed filming site"),
            "date": "",
            "still": None,
            "raw": raw,
        }
    if "best" in raw and isinstance(raw["best"], dict):
        b = raw["best"]
        inl = int(b.get("inliers", 0))
        sem = bool(b.get("semantic_locked"))
        mg = raw.get("margin") or {}
        spread = float(raw.get("position_spread_m") or 0.0)
        has_ll = b.get("lat") is not None and b.get("lon") is not None
        hfov = float(b.get("hfov") or 50.0)
        return {
            "source_kind": "street-view",
            "precision_level": "camera",
            "verified": bool(has_ll and (inl >= 15 or sem)),
            "lat": float(b["lat"]) if has_ll else 0.0,
            "lon": float(b["lon"]) if has_ll else 0.0,
            "heading": float(b.get("heading") or 0.0),
            "pitch": float(b.get("pitch") or 0.0),
            "hfov": hfov,
            "equiv_focal_mm": float(b.get("equiv_focal_mm") or (18.0 / math.tan(math.radians(hfov) / 2.0))),
            "roll": float(b.get("roll") or 0.0),
            "zoom": float(b.get("zoom") or 1.0),
            "inliers": inl,
            "semantic_locked": sem,
            "confidence_basis": b.get("confidence_basis") or ("sift" if inl >= 15 else "dino-semantic" if sem else "unconfirmed"),
            "dino": b.get("dino"),
            "spread_m": spread,
            "best_over_median": mg.get("best_over_median"),
            "coarse_median": mg.get("coarse_median_inliers"),
            "engine": raw.get("engine", "gsv"),
            "engine_label": raw.get("engine_label", "Google Street View"),
            "date": fmt_date(b.get("date")),
            "still": raw.get("still"),
            "raw": raw,
        }
    if "camera_ll" in raw and isinstance(raw["camera_ll"], list) and len(raw["camera_ll"]) == 2:
        lat, lon = float(raw["camera_ll"][0]), float(raw["camera_ll"][1])
        hfov = float(raw.get("hfov") or 50.0)
        rms = float(raw.get("rms_px") if raw.get("rms_px") is not None else 999.0)
        pts = int(raw.get("points") or 0)
        dof = int(raw.get("dof") or 0)
        rad = float(raw.get("radius_m") if raw.get("radius_m") is not None else 0.0)
        return {
            "source_kind": "resection",
            "precision_level": "camera",
            "verified": bool(pts >= 4 and rms <= 25.0 and dof >= 1),
            "lat": lat,
            "lon": lon,
            "heading": float(raw.get("heading") or 0.0),
            "pitch": float(raw.get("pitch") or 0.0),
            "hfov": hfov,
            "equiv_focal_mm": round(18.0 / math.tan(math.radians(hfov) / 2.0), 1),
            "roll": float(raw.get("roll") or 0.0),
            "zoom": 1.0,
            "height_m": raw.get("height"),
            "rms_px": rms,
            "points": pts,
            "dof": dof,
            "radius_m": rad,
            "spread_m": rad,
            "inliers": pts,
            "semantic_locked": False,
            "confidence_basis": "resection",
            "engine": "pose.py",
            "engine_label": "3D landmark resection (pose.py)",
            "date": "",
            "still": None,
            "raw": raw,
        }
    return None


__all__ = ["SKILL_DIR", "VENDOR", "VENDOR_SCRIPTS", "PROXY_HELP", "UA", "WIKI_UA", "cache_dir", "curl_args",
           "urllib", "fetch_bytes", "fmt_date", "font", "http_file", "http_json", "http_text", "is_mainland_china", "neg_coords",
           "normalize_pose", "parse_latlon", "resolve_file", "resolve_proxy", "run_vendor", "vendor_commit"]
