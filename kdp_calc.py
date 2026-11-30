#!/usr/bin/env python3
"""KDP paperback calculator: minimum margins, spine width, full cover size, spine-text rule.
Numbers from KDP Help (checked 2026-11-30): "Set trim size, bleed, and margins" and "Create a paperback cover".
Usage:  python3 kdp_calc.py --trim 6x9 --pages 120 [--paper white|cream|color|premium] [--bleed]
Standard library only. MIT licence."""
import argparse

GUTTER = [(24, 150, 0.375), (151, 300, 0.5), (301, 500, 0.625), (501, 700, 0.75), (701, 828, 0.875)]
SPINE_PER_PAGE = {"white": 0.002252, "cream": 0.0025, "color": 0.002252, "premium": 0.002347}
BLEED = 0.125
# Page-count limits per paper (KDP Help "Trim size, bleed, and margins", 5x8 row read 2026-11-30): regular trims.
LIMITS_REGULAR = {"white": (24, 828), "cream": (24, 776), "color": (72, 600), "premium": (24, 828)}
# Large trims, per trim size (KDP Help table, checked 30 November 2026). Values: white, cream, standard colour, premium colour.
LARGE_BY_TRIM = {}
for t in [(6.14, 9.21), (6.69, 9.61), (7.0, 10.0), (7.44, 9.69), (7.5, 9.25), (8.0, 10.0)]:
    LARGE_BY_TRIM[t] = {"white": (24, 828), "cream": (24, 776), "color": (72, 600), "premium": (24, 828)}
for t in [(8.25, 6.0), (8.25, 8.25)]:
    LARGE_BY_TRIM[t] = {"white": (24, 800), "cream": (24, 750), "color": (72, 600), "premium": (24, 800)}
for t in [(8.5, 8.5), (8.5, 11.0)]:
    LARGE_BY_TRIM[t] = {"white": (24, 590), "cream": (24, 550), "color": (72, 600), "premium": (24, 590)}
LARGE_BY_TRIM[(8.27, 11.69)] = {"white": (24, 780), "cream": (24, 730), "color": None, "premium": (24, 780)}
LIMITS_LARGE_UNKNOWN = {"white": (24, 590), "cream": (24, 550), "color": (72, 600), "premium": (24, 590)}   # cautious fallback

def is_large(trim_w, trim_h): return trim_w > 6.12 or trim_h > 9.0

def page_limits(trim_w, trim_h, paper="white"):
    if not is_large(trim_w, trim_h): return LIMITS_REGULAR[paper]
    lim = LARGE_BY_TRIM.get((round(trim_w, 2), round(trim_h, 2)), LIMITS_LARGE_UNKNOWN)[paper]
    if lim is None: raise ValueError(f"{paper} paper is not available for {trim_w} x {trim_h} in")
    return lim

def known_trim(trim_w, trim_h): return not is_large(trim_w, trim_h) or (round(trim_w, 2), round(trim_h, 2)) in LARGE_BY_TRIM

def parse_trim_checked(t):
    w, h = parse_trim(t)
    if not (4.0 <= w <= 8.5 and 6.0 <= h <= 11.69): raise ValueError(f"trim {t} is outside KDP's paperback sizes (4–8.5 in wide, 6–11.69 in tall)")
    return w, h

def gutter(pages):
    for lo, hi, g in GUTTER:
        if lo <= pages <= hi: return g
    raise ValueError("KDP paperbacks need 24–828 pages (your page count: %d)" % pages)

def margins(pages, bleed=False):
    """minimum margins in inches: inside (gutter), outside, top, bottom"""
    o = 0.375 if bleed else 0.25
    return {"inside": gutter(pages), "outside": o, "top": o, "bottom": o}

def spine(pages, paper="white"):
    return pages * SPINE_PER_PAGE[paper]

def cover(trim_w, trim_h, pages, paper="white"):
    """full cover (back + spine + front) incl. 0.125 in bleed on all outside edges, in inches"""
    s = spine(pages, paper)
    return {"width": BLEED + trim_w + s + trim_w + BLEED, "height": BLEED + trim_h + BLEED, "spine": s}

def spine_text_ok(pages):
    # KDP Help says "at least 79 pages" on one page and "more than 79 pages" on another: 80+ is safe on both
    return pages >= 80

def interior_page(trim_w, trim_h, bleed=False):
    return (trim_w + (BLEED if bleed else 0), trim_h + (2 * BLEED if bleed else 0))

def parse_trim(t):
    w, h = t.lower().replace(" ", "").split("x"); return float(w), float(h)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--trim", default="6x9"); ap.add_argument("--pages", type=int, required=True)
    ap.add_argument("--paper", default="white", choices=SPINE_PER_PAGE); ap.add_argument("--bleed", action="store_true")
    a = ap.parse_args()
    try:
        w, h = parse_trim_checked(a.trim); lo, hi = page_limits(w, h, a.paper)
    except ValueError as e:
        raise SystemExit(f"--trim {a.trim!r}: {e if 'outside' in str(e) or 'available' in str(e) else 'use e.g. 6x9 or 8.5x11'}")
    if not lo <= a.pages <= hi:
        raise SystemExit(f"{a.pages} pages is outside the KDP range for {a.trim} in on {a.paper} paper ({lo}–{hi}"
                         f"{'' if known_trim(w, h) else ', unusual trim: check KDP'}).")
    m = margins(a.pages, a.bleed); c = cover(w, h, a.pages, a.paper); pw, ph = interior_page(w, h, a.bleed)
    mm = lambda x: x * 25.4
    print(f"Trim {w} x {h} in, {a.pages} pages, {a.paper} paper, bleed: {'yes' if a.bleed else 'no'}")
    print(f"Interior PDF page size: {pw:.3f} x {ph:.3f} in ({mm(pw):.1f} x {mm(ph):.1f} mm)")
    print(f"Minimum margins: inside {m['inside']} in, outside/top/bottom {m['outside']} in")
    print(f"Spine width: {c['spine']:.4f} in ({mm(c['spine']):.2f} mm)")
    print(f"Full cover: {c['width']:.4f} x {c['height']:.4f} in  =  {round(c['width'] * 300)} x {round(c['height'] * 300)} px at 300 dpi")
    if not known_trim(w, h): print(f"Note: unusual large trim – page limits assumed {lo}–{hi}; confirm in your KDP setup.")
    print(f"Spine text: {'allowed (keep 0.0625 in from each spine edge)' if spine_text_ok(a.pages) else 'NOT allowed under 80 pages – leave the spine plain'}")
