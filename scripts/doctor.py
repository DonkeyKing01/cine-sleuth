#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright"]
# ///
"""Check kino-sleuth setup without uploading stills or downloading ML models.

  uv run scripts/doctor.py                   local tools, vendored geo-sleuth, browser, writable dir, DINOv2 cache
  uv run scripts/doctor.py --network         also probe Wikipedia, Wikidata, GSV, Baidu, Esri & geo-sleuth endpoints
  uv run scripts/doctor.py --json            machine-readable diagnostics on stdout

Exit codes: 0 = no failed checks (warnings may remain); 1 = at least one failed check.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _vendor  # noqa: E402
from _browser import launch_browser  # noqa: E402  (vendored)
from _net import PROXY_HELP, curl_args, resolve_proxy  # noqa: E402  (vendored)

CINE_SERVICES = {
    "Wikipedia (en)": ("https://en.wikipedia.org/w/api.php?action=query&meta=siteinfo&format=json", _vendor.WIKI_UA),
    "Wikipedia (zh)": ("https://zh.wikipedia.org/w/api.php?action=query&meta=siteinfo&format=json", _vendor.WIKI_UA),
    "Wikidata API": ("https://www.wikidata.org/w/api.php?action=wbgetentities&ids=Q163872&props=info&format=json", _vendor.WIKI_UA),
    "Wikidata SPARQL": ("https://query.wikidata.org/sparql?format=json&query=ASK%20%7B%20wd%3AQ163872%20wdt%3AP31%20wd%3AQ11424%20%7D", _vendor.WIKI_UA),
    "Google satellite tiles": ("https://mt1.google.com/vt/lyrs=s&x=0&y=0&z=0", _vendor.UA),
    "Esri satellite fallback": ("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/0/0/0", _vendor.UA),
    "Baidu panorama sdata": ("https://mapsv0.bdimg.com/?qt=qsdata&x=0&y=0", _vendor.UA),
    "Baidu panorama tiles (pdata)": ("https://mapsv0.bdimg.com/?qt=pdata&sid=0900030012200221122002686HH&pos=0_0&z=2", _vendor.UA),
    "Baidu image search": ("https://graph.baidu.com/pcpage/index?tpl_from=pc", _vendor.UA),
    "Yandex Images": ("https://yandex.com/images/", _vendor.UA),
    "Overpass (OSM)": ("https://overpass-api.de/api/status", _vendor.WIKI_UA),
    "Hugging Face (DINOv2)": ("https://huggingface.co/", _vendor.UA),
}

GSV_META_URL = "https://maps.googleapis.com/$rpc/google.internal.maps.mapsjs.v1.MapsJsInternalService/SingleImageSearch"
GSV_META_BODY = (
    '[["apiv3",null,null,null,"US",null,null,null,null,null,[[0]]],[[null,null,35.6595,139.7005],50],'
    '[null,["en","US"],null,null,null,null,null,null,[2],null,[[[2,true,2]]]],[[1,2,3,4,8,6]]]'
)


def check(name: str, status: str, detail: str, fix: str = "") -> dict:
    return {"name": name, "status": status, "detail": detail, "fix": fix}


def probe(item: tuple[str, tuple[str, str]], proxy: str | None) -> dict:
    name, (url, ua) = item
    try:
        r = subprocess.run(
            ["curl", "-q", "-sSL", "--max-time", "12", *curl_args(proxy),
             "-A", ua, "-o", os.devnull, "-w", "%{http_code}", url],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15,
        )
        code = r.stdout.strip()
        if r.returncode:
            return check(name, "WARN", f"Connection failed (curl exit {r.returncode}).",
                         "Check network/proxy; other providers may still work.")
        if code.isdigit() and 200 <= int(code) < 400:
            return check(name, "PASS", f"HTTP {code}; reachable.")
        return check(name, "WARN", f"HTTP {code}; endpoint answered with non-2xx.",
                     "Retry later or pass --proxy; rate-limiting is normal on public APIs.")
    except (OSError, subprocess.TimeoutExpired):
        return check(name, "WARN", "Probe timed out.", "Check network access or pass --proxy.")


def probe_gsv(proxy: str | None) -> dict:
    try:
        r = subprocess.run(
            ["curl", "-q", "-sS", "--max-time", "12", *curl_args(proxy), "-X", "POST",
             "-H", "content-type: application/json+protobuf", "-H", "x-user-agent: grpc-web-javascript/0.1",
             "--data", GSV_META_BODY, GSV_META_URL],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15,
        )
        if r.returncode:
            return check("Google Street View", "WARN", f"Connection failed (curl exit {r.returncode}).",
                         "Outside mainland China, check network/proxy; inside mainland China, Baidu panoramas are used.")
        pano = json.loads(r.stdout)[1][1][1]
        if pano:
            return check("Google Street View", "PASS", f"Metadata reachable (sample pano {pano[:8]}…).")
    except Exception:  # noqa: BLE001
        pass
    return check("Google Street View", "WARN", "Unreadable or empty reply.",
                 "Endpoint may be throttled or blocked on this network; Baidu panoramas remain available in China.")


def browser_check() -> dict:
    async def _run():
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            browser, kind = await launch_browser(p)
            await browser.close()
            return kind

    try:
        kind = asyncio.run(_run())
        return check("Reverse-search browser", "PASS", f"{kind} launched successfully.")
    except Exception as e:  # noqa: BLE001
        return check("Reverse-search browser", "WARN", f"Browser launch failed: {str(e)[:140]}",
                     "Install Google Chrome or run 'uvx playwright install chromium'; local steps still work.")


def dino_cache_check() -> dict:
    hf_home = Path(os.environ.get("HF_HOME", Path.home() / ".cache" / "huggingface"))
    hub = hf_home / "hub"
    hits = list(hub.glob("models--facebook--dinov2-small*")) if hub.exists() else []
    if hits:
        return check("DINOv2 fallback weights", "PASS", f"Cached locally under {hits[0].name}.")
    return check("DINOv2 fallback weights", "INFO", "Not cached yet (~85 MB download on first fallback run).",
                 "Downloaded lazily only when RootSIFT finds <15 inliers; --matcher sift skips it entirely.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--network", action="store_true", help="also probe public endpoints")
    ap.add_argument("--json", action="store_true", help="output machine-readable JSON")
    ap.add_argument("--proxy", default=None, help=PROXY_HELP)
    args = ap.parse_args()

    results = [
        check("Python", "PASS" if sys.version_info >= (3, 10) else "FAIL", platform.python_version(),
              "Install Python 3.10+."),
        check("uv", "PASS" if shutil.which("uv") else "FAIL",
              "Available." if shutil.which("uv") else "Missing.", "Install uv from https://docs.astral.sh/uv/."),
        check("curl", "PASS" if shutil.which("curl") else "FAIL",
              "Available." if shutil.which("curl") else "Missing.", "Install curl and ensure it is on PATH."),
    ]
    # Writable working directory
    try:
        with tempfile.TemporaryFile(dir=Path.cwd()):
            pass
        results.append(check("Working directory", "PASS", "Writable (.kino-cache and outputs can be created here)."))
    except OSError as e:
        results.append(check("Working directory", "FAIL", f"Not writable: {e}", "Run from a writable directory."))

    # Vendored geo-sleuth & kino-sleuth files
    v_ok = (_vendor.VENDOR / "SKILL.md").exists() and (_vendor.VENDOR_SCRIPTS / "intake.py").exists()
    results.append(check("Vendored geo-sleuth", "PASS" if v_ok else "FAIL",
                         f"Intact at vendor/geo-sleuth/ (commit {_vendor.vendor_commit()[:10]})." if v_ok else "Missing files.",
                         "Keep the full kino-sleuth folder including vendor/geo-sleuth/."))
    req_scripts = ["still.py", "film.py", "reframe.py", "_dino.py", "site.py", "setgate.py", "thennow.py", "lightmatch.py", "card.py", "route.py"]
    missing = [s for s in req_scripts if not (Path(__file__).resolve().parent / s).exists()]
    results.append(check("kino-sleuth scripts", "PASS" if not missing else "FAIL",
                         f"All {len(req_scripts)} film-layer scripts present." if not missing else f"Missing: {', '.join(missing)}"))

    proxy = resolve_proxy(args.proxy)
    results.append(check("Connection mode", "PASS", f"Using proxy {proxy}." if proxy else "Using direct connection."))
    results.append(browser_check())
    results.append(dino_cache_check())

    if args.network:
        with ThreadPoolExecutor(8) as ex:
            net_results = list(ex.map(lambda it: probe(it, args.proxy), CINE_SERVICES.items()))
        results.extend(net_results)
        results.append(probe_gsv(args.proxy))
    else:
        results.append(check("Network probes", "SKIP", "Run with --network to check Wikipedia/Wikidata/GSV/Baidu/Esri."))

    failed = [r for r in results if r["status"] == "FAIL"]
    if args.json:
        print(json.dumps({"ok": not failed, "checks": results}, ensure_ascii=False, indent=2))
    else:
        for r in results:
            print(f"[{r['status']}] {r['name']}: {r['detail']}")
            if r["fix"] and r["status"] in ("FAIL", "WARN"):
                print(f"  Fix: {r['fix']}")
        print()
        print(f"{len(failed)} failed check(s)." if failed else "No failed checks. Review warnings before using optional features.")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
