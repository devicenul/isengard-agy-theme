#!/usr/bin/env python3
"""
Deterministic stdlib-only generator for the Isengard (isengard-agy-theme) Antigravity theme plugin.

Outputs:
  - themes/isengard-light.json
  - themes/isengard-dark.json
  - assets/isengard-light-home.svg
  - assets/isengard-light-chat.svg
  - assets/isengard-dark-home.svg
  - assets/isengard-dark-chat.svg
"""
import base64
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_LIGHT = ROOT / "tools" / "source" / "isengard-light-base.jpg"
SRC_DARK = ROOT / "tools" / "source" / "isengard-dark-base.jpg"
THEMES_DIR = ROOT / "themes"
ASSETS_DIR = ROOT / "assets"
SVG_BUDGET_BYTES = 400 * 1024

THEME_LIGHT = {
    "id": "isengard-light",
    "label": "Isengard",
    "mode": "light",
    "seeds": {
        "background": "#ecece6",
        "foreground": "#1c2024",
        "primary": "#2a5c3d",
        "primaryForeground": "#f7f9f7",
        "codeForeground": "#6b4914",
        "sidebar": "#d5d5cc",
        "card": "#f8f8f5",
        "homeGlow": "#4c7a5c24",
        "border": "#2e353b3d",
        "cardBorder": "#2e353b4d",
        "link": "#1b5678",
        "success": "#24613c",
        "warning": "#875008",
        "error": "#a62e26",
        "sidebarStrong": "#c8c8be",
        "cardStrong": "#efefea",
        "borderStrong": "#22282e61",
        "cardBorderStrong": "#22282e73",
    },
    "syntax": {
        "comment": "#5b6369",
        "punctuation": "#52595e",
        "property": "#1b5678",
        "deleted": "#a62e26",
        "inserted": "#24613c",
        "tag": "#2a5c3d",
        "constant": "#824b0a",
        "number": "#875008",
        "string": "#26613e",
        "attrName": "#6b4914",
        "builtin": "#185e6e",
        "operator": "#694d2c",
        "variable": "#1c2024",
        "attrValue": "#26613e",
        "keyword": "#643c80",
        "function": "#1b5678",
        "className": "#6b4914",
        "regex": "#993456",
    },
    "wallpapers": {
        "home": {
            "src": "assets/isengard-light-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/isengard-light-chat.svg",
            "rendering": "auto",
            "opacity": 0.44,
        },
    },
}

THEME_DARK = {
    "id": "isengard-dark",
    "label": "Isengard",
    "mode": "dark",
    "seeds": {
        "background": "#0b0c10",
        "foreground": "#e4e7ee",
        "primary": "#f26a21",
        "primaryForeground": "#0f0704",
        "codeForeground": "#f2cb80",
        "sidebar": "#101218",
        "card": "#151820",
        "homeGlow": "#f26a2128",
        "border": "#a4b0c41f",
        "cardBorder": "#a4b0c429",
        "link": "#86bce6",
        "success": "#74c994",
        "warning": "#f2b852",
        "error": "#f26d6b",
        "sidebarStrong": "#08090d",
        "cardStrong": "#1b1f2a",
        "borderStrong": "#b4c2d845",
        "cardBorderStrong": "#c2d0e654",
    },
    "syntax": {
        "comment": "#7f8899",
        "punctuation": "#9ba3b2",
        "property": "#86bce6",
        "deleted": "#f26d6b",
        "inserted": "#74c994",
        "tag": "#f27a38",
        "constant": "#f2b852",
        "number": "#f59e56",
        "string": "#8fd1a2",
        "attrName": "#ebd086",
        "builtin": "#76c4d4",
        "operator": "#d49c6e",
        "variable": "#e4e7ee",
        "attrValue": "#8fd1a2",
        "keyword": "#c49eeb",
        "function": "#f5914a",
        "className": "#f2cb80",
        "regex": "#e386a2",
    },
    "wallpapers": {
        "home": {
            "src": "assets/isengard-dark-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/isengard-dark-chat.svg",
            "rendering": "auto",
            "opacity": 0.74,
        },
    },
}


def rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def check_wcag(theme: dict) -> bool:
    seeds = theme["seeds"]
    syntax = theme["syntax"]
    checks = [
        ("foreground / background", seeds["foreground"], seeds["background"], 4.5),
        ("foreground / card", seeds["foreground"], seeds["card"], 4.5),
        ("primaryForeground / primary", seeds["primaryForeground"], seeds["primary"], 4.5),
        ("codeForeground / background", seeds["codeForeground"], seeds["background"], 3.0),
        ("codeForeground / card", seeds["codeForeground"], seeds["card"], 3.0),
        ("link / background", seeds["link"], seeds["background"], 3.0),
        ("link / card", seeds["link"], seeds["card"], 3.0),
        ("success / background", seeds["success"], seeds["background"], 3.0),
        ("success / card", seeds["success"], seeds["card"], 3.0),
        ("warning / background", seeds["warning"], seeds["background"], 3.0),
        ("warning / card", seeds["warning"], seeds["card"], 3.0),
        ("error / background", seeds["error"], seeds["background"], 3.0),
        ("error / card", seeds["error"], seeds["card"], 3.0),
    ]
    for token, fg in syntax.items():
        for bg_key in ("background", "card", "cardStrong"):
            checks.append((f"syntax.{token} / {bg_key}", fg, seeds[bg_key], 4.5))
    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        status = "PASS" if ratio >= req else "LOW"
        if status == "LOW":
            ok = False
        print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    return ok


def build_war_pits(is_home: bool) -> str:
    """Asynchronously glowing 3-layer molten forge pits + under-lit smoke bounce + flares + heat shimmer + sparks (Dark mode)."""
    pits = [
        # (cx, cy, rx, ry, dur, delay, cls, throat_dur, throat_delay, bounce_dur, bounce_delay, smoke_durs)
        (405, 646, 132, 58, 5.3, -0.6, "pit-a", 3.7, -0.41, 4.7, -1.3, (17.3, 23.9)),
        (445, 502, 94, 38, 6.7, -3.4, "pit-b", 4.3, -1.53, 6.1, -2.9, (19.7, 27.1)),
        (935, 646, 134, 60, 5.9, -2.1, "pit-c", 4.9, -2.17, 5.3, -3.7, (21.1, 29.3)),
        (855, 505, 90, 36, 7.3, -4.9, "pit-a", 5.3, -3.11, 6.7, -4.3, (18.7, 31.1)),
    ]
    glows = []
    throats = []
    bounces = []
    smokes = []
    for idx, (cx, cy, rx, ry, dur, delay, cls, tdur, tdel, bdur, bdel, sdurs) in enumerate(pits):
        # Layer (b): wider molten-orange rim wash (#ff6a18, medium 5.3s-7.3s pulse)
        glows.append(
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx * 1.10:.1f}" ry="{ry * 1.08:.1f}" fill="url(#forgeRimWash)"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#forgeGlow)"/>'
            f"</g>"
        )
        # Layer (a): hot white-amber inner throat core (#fff0b8, calm 3.7s-5.3s pulse, gradient-softened without blur filter)
        throats.append(
            f'<ellipse cx="{cx}" cy="{cy + 4}" rx="{rx * 0.50:.1f}" ry="{ry * 0.42:.1f}" fill="url(#forgeThroat)" '
            f'class="pit-throat" style="animation-duration:{tdur:.1f}s;animation-delay:{tdel:.2f}s"/>'
        )
        # Layer (c): upward under-lit smoke bounce illuminating the underside of rising plumes
        bounces.append(
            f'<ellipse cx="{cx}" cy="{cy - ry * 0.85:.1f}" rx="{rx * 0.68:.1f}" ry="{ry * 0.88:.1f}" '
            f'fill="url(#smokeUnderlit)" class="smoke-bounce" style="animation-duration:{bdur:.1f}s;animation-delay:{bdel:.1f}s"/>'
        )
        puff_count = 2 if is_home else 1
        for p in range(puff_count):
            sdur = sdurs[p]
            sdel = -(idx * 4.7 + p * 9.3 + 1.4)
            scls = "foundry-smoke-a" if (idx + p) % 2 == 0 else "foundry-smoke-b"
            prx = rx * 0.58
            pry = ry * 0.78
            smokes.append(
                f'<g transform="translate({cx},{cy - 18})">'
                f'<g class="{scls}" style="animation-duration:{sdur:.1f}s;animation-delay:{sdel:.1f}s">'
                f'<g filter="url(#smokeNoise)">'
                f'<ellipse cx="0" cy="0" rx="{prx:.1f}" ry="{pry:.1f}" fill="url(#smokeGrad)"/>'
                f'<ellipse cx="{prx * 0.34:.1f}" cy="{-pry * 0.24:.1f}" rx="{prx * 0.72:.1f}" ry="{pry * 0.70:.1f}" fill="url(#smokeGrad)" opacity="0.82"/>'
                f"</g></g></g>"
            )
    embers = [
        (382, 635, 1.4, 9.7, -1.2, "ember-a"),
        (410, 646, 1.2, 11.3, -4.6, "ember-b"),
        (434, 638, 1.3, 13.1, -8.3, "ember-a"),
        (448, 498, 1.1, 10.7, -2.9, "ember-a"),
        (912, 638, 1.4, 10.1, -3.4, "ember-b"),
        (940, 648, 1.3, 12.7, -6.2, "ember-a"),
        (964, 636, 1.2, 13.7, -9.8, "ember-b"),
        (858, 502, 1.1, 10.9, -1.7, "ember-b"),
    ]
    selected_embers = embers if is_home else embers[::2]
    sparks = [
        f'<g transform="translate({x},{y})">'
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<circle cx="0" cy="0" r="{r * 2.4:.1f}" fill="#ff9638" opacity="0.30"/>'
        f'<circle cx="0" cy="0" r="{r:.1f}" fill="#ffc46b"/>'
        f"</g></g>"
        for x, y, r, dur, delay, cls in selected_embers
    ]

    # Rare bellows / slag-pour flares (47s & 67s), Orthanc lower-flank rim-reflection, flare spark bursts & heat-shimmer
    calm_cls = "" if is_home else ' class="calm-hide"'
    pit_flares_xml = f"""
        <g id="forge-pit-flares"{calm_cls}>
          <!-- Rare 47s slag-pour flare on front-left pit + 67s bellows surge on front-right pit (clipped to pit openings) -->
          <ellipse cx="405" cy="632" rx="120" ry="50" fill="url(#forgeThroat)" class="pit-flare-1"/>
          <ellipse cx="935" cy="632" rx="124" ry="52" fill="url(#forgeThroat)" class="pit-flare-2"/>
        </g>"""
    outer_flares_xml = f"""
      <g id="forge-flares"{calm_cls}>
        <!-- Warm orange rim-reflection on Orthanc lower flanks synced to the 47s & 67s surges -->
        <path d="M 606 545 L 618 420 L 636 424 L 628 548 Z" fill="url(#orthancRimFlareL)" class="orthanc-flare-1"/>
        <path d="M 742 545 L 728 420 L 710 424 L 718 548 Z" fill="url(#orthancRimFlareR)" class="orthanc-flare-2"/>
        <!-- Quick burst of extra sparks synced to the 47s & 67s flares -->
        <g>
          <circle cx="394" cy="634" r="1.7" fill="#ffe29a" class="flare-spark-1a"/>
          <circle cx="416" cy="638" r="1.4" fill="#ffb85c" class="flare-spark-1b"/>
          <circle cx="406" cy="628" r="1.2" fill="#fff0b8" class="flare-spark-1c"/>
          <circle cx="924" cy="634" r="1.7" fill="#ffe29a" class="flare-spark-2a"/>
          <circle cx="948" cy="636" r="1.3" fill="#ffb85c" class="flare-spark-2b"/>
        </g>
      </g>
      <g id="heat-shimmer"{calm_cls}>
        <!-- Calm vertical heat haze above the brightest front pit rims -->
        <ellipse cx="405" cy="596" rx="82" ry="14" fill="url(#heatShimmerGrad)" class="shimmer-a"/>
        <ellipse cx="405" cy="580" rx="68" ry="12" fill="url(#heatShimmerGrad)" class="shimmer-b"/>
        <ellipse cx="935" cy="596" rx="84" ry="14" fill="url(#heatShimmerGrad)" class="shimmer-b"/>
        <ellipse cx="935" cy="580" rx="70" ry="12" fill="url(#heatShimmerGrad)" class="shimmer-a"/>
      </g>"""

    smoke_op = "0.82" if is_home else "0.50"
    bounce_op = "0.64" if is_home else "0.34"
    throat_op = "0.86" if is_home else "0.40"
    return (
        f'<g id="forge-smoke" opacity="{smoke_op}">' + "\n      ".join(smokes) + "</g>\n"
        '    <g id="forge-light" style="mix-blend-mode:screen">\n'
        f'      <g id="forge-smoke-bounce" opacity="{bounce_op}">' + "\n        ".join(bounces) + "</g>\n"
        '      <g id="forge-pits-clipped" mask="url(#warPitsMask)">\n'
        '        <g id="forge-glows">' + "\n          ".join(glows) + "</g>\n"
        f'        <g id="forge-throats" opacity="{throat_op}">' + "\n          ".join(throats) + "</g>"
        + pit_flares_xml
        + "\n      </g>\n"
        '      <g id="forge-sparks">' + "\n        ".join(sparks) + "</g>"
        + outer_flares_xml
        + "\n    </g>"
    )


def build_crebain(is_home: bool) -> str:
    """Tiny dark flock of crebain crows circling Orthanc's four-horned pinnacle (Dark mode)."""
    birds = [
        # (x, y, sc, orbit_dur, orbit_delay, cls, wing_dur, wing_delay)
        (670, 96, 1.00, 29.0, -3.5, "crebain-a", 0.49, -0.11),
        (670, 104, 0.85, 31.0, -11.2, "crebain-b", 0.53, -0.27),
        (670, 88, 0.78, 37.0, -19.4, "crebain-a", 0.59, -0.41),
        (670, 112, 0.90, 41.0, -26.8, "crebain-b", 0.64, -0.19),
    ]
    selected = birds if is_home else birds[:2]
    return "\n      ".join(
        f'<g transform="translate({x},{y}) scale({sc:.2f})">'
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<path d="M -5 1 Q -2.5 -2 0 0 Q 2.5 -2 5 1" fill="none" stroke="#11141c" stroke-width="1.3" stroke-linecap="round" '
        f'class="wing-beat" style="animation-duration:{wdur:.2f}s;animation-delay:{wdel:.2f}s"/>'
        f"</g></g>"
        for x, y, sc, dur, delay, cls, wdur, wdel in selected
    )


def build_orc_torches(is_home: bool) -> str:
    """Differentiated orc patrols (scout pair, standard 5-orc patrol, rare Uruk-hai column) with step-bob & ground light pools."""
    def _orc_dots(coords, sc=1.0):
        out = []
        for i, (ox, oy) in enumerate(coords):
            bdel = -((i * 0.23) % 0.75)
            out.append(
                f'<g transform="translate({ox:.1f},{oy:.1f})">'
                f'<g class="torch-bob" style="animation-duration:{0.72 + (i % 3) * 0.04:.2f}s;animation-delay:{bdel:.2f}s">'
                f'<ellipse cx="0" cy="{2.0 * sc:.1f}" rx="{1.3 * sc:.2f}" ry="{2.1 * sc:.2f}" fill="#0a0c12" opacity="0.88"/>'
                f"</g></g>"
            )
        return "".join(out)

    def _torch(tx, ty, halo_r, core_r, core_fill, fcls, fdur, fdel, bdur, bdel):
        return (
            f'<g transform="translate({tx:.1f},{ty:.1f})">'
            f'<g class="torch-bob" style="animation-duration:{bdur:.2f}s;animation-delay:{bdel:.2f}s">'
            f'<circle cx="0" cy="0" r="{halo_r}" fill="url(#torchHalo)" class="{fcls}" style="animation-duration:{fdur:.2f}s;animation-delay:{fdel:.2f}s"/>'
            f'<circle cx="0" cy="0" r="{core_r}" fill="{core_fill}" class="{fcls}" style="animation-duration:{fdur:.2f}s;animation-delay:{fdel:.2f}s"/>'
            f"</g></g>"
        )

    # Patrol 1: Standard 5-orc patrol (2 torches) along the central muddy causeway
    p1_orcs = _orc_dots([(0, 1.5), (-5.5, 3.2), (-10.5, 1.8), (-15.5, 4.2), (-20.0, 2.6)], sc=0.95)
    p1_pool = '<ellipse cx="0" cy="5.5" rx="18" ry="6.2" fill="url(#torchGroundPool)" class="torch-flicker" style="animation-duration:1.93s;animation-delay:-0.35s"/>'
    p1_torches = (
        _torch(0, 0, 10, 1.8, "#ffd482", "torch-flicker", 1.93, -0.35, 0.71, -0.14)
        + _torch(-13, 3.5, 8, 1.4, "#ffb85c", "torch-flicker-2", 2.57, -1.25, 0.79, -0.43)
    )

    # Patrol 2: 2-3 orc scout pair (single torch) moving quickly along the right ring road
    p2_orcs = _orc_dots([(0, 1.5), (7.5, 3.8), (13.5, 1.2)], sc=0.88)
    p2_pool = '<ellipse cx="0" cy="5.0" rx="15" ry="5.2" fill="url(#torchGroundPool)" class="torch-flicker-2" style="animation-duration:2.41s;animation-delay:-0.88s"/>'
    p2_torches = _torch(0, 0, 9.2, 1.65, "#ffd482", "torch-flicker-2", 2.41, -0.88, 0.68, -0.29)

    # Patrol 3: Larger 12-Uruk-hai warband column (6 staggered torches + backlit ground pools) marching along the clear right outer ring road
    p3_orcs = _orc_dots(
        [(0, 1.4), (-7, 3.2), (-14, 1.4), (-21, 3.2), (-28, 1.6), (-35, 3.4),
         (-42, 1.6), (-49, 3.4), (-56, 1.8), (-63, 3.6), (-70, 1.8), (-77, 3.6)],
        sc=0.88,
    )
    p3_pool = (
        '<ellipse cx="-14" cy="4.4" rx="24" ry="6.0" fill="url(#torchGroundPool)" class="torch-flicker" style="animation-duration:2.29s;animation-delay:-0.55s"/>'
        '<ellipse cx="-52" cy="5.0" rx="26" ry="6.2" fill="url(#torchGroundPool)" class="torch-flicker-2" style="animation-duration:2.63s;animation-delay:-1.31s"/>'
    )
    p3_torches = (
        _torch(0, 0, 9.0, 1.55, "#ffd482", "torch-flicker", 2.29, -0.55, 0.74, -0.19)
        + _torch(-14, 2.2, 8.2, 1.40, "#ffc268", "torch-flicker-2", 2.83, -1.75, 0.82, -0.51)
        + _torch(-28, 0.4, 8.4, 1.45, "#ffc870", "torch-flicker", 2.11, -0.97, 0.77, -0.34)
        + _torch(-42, 2.6, 7.8, 1.35, "#ffb65c", "torch-flicker-2", 2.57, -0.41, 0.79, -0.22)
        + _torch(-56, 0.8, 7.6, 1.30, "#ffbe64", "torch-flicker", 2.41, -1.48, 0.75, -0.46)
        + _torch(-70, 2.8, 7.2, 1.20, "#ffaa50", "torch-flicker-2", 2.71, -0.83, 0.81, -0.62)
    )
    p3_calm_suffix = "" if is_home else " calm-hide"
    patrol_3 = f"""
      <!-- Patrol 3: Larger 12-Uruk-hai warband column (6 torches) marching down the clear right outer ring road -->
      <g class="torch-patrol-3{p3_calm_suffix}">
        <g transform="rotate(24)">
          <g style="mix-blend-mode:screen">{p3_pool}</g>
          {p3_orcs}
          <g style="mix-blend-mode:screen">{p3_torches}</g>
        </g>
      </g>"""

    group_op = "" if is_home else ' opacity="0.62"'
    return f"""
    <g id="isengard-torches"{group_op}>
      <!-- Patrol 1: Standard 5-orc patrol (2 torches) along the central muddy causeway -->
      <g class="torch-patrol-1">
        {p1_orcs}
        <g style="mix-blend-mode:screen">
          {p1_pool}
          {p1_torches}
        </g>
      </g>
      <!-- Patrol 2: 3-orc scout pair (single torch) along the right ring road -->
      <g class="torch-patrol-2">
        {p2_orcs}
        <g style="mix-blend-mode:screen">
          {p2_pool}
          {p2_torches}
        </g>
      </g>{patrol_3}
    </g>"""


def build_moths(is_home: bool) -> str:
    """Delicate pale moths fluttering gently through the pre-war Isengard gardens (Light mode)."""
    moths = [
        # (x, y, dur, delay, cls, flap_dur, flap_delay)
        (360, 560, 15.7, -2.3, "moth-a", 0.29, -0.07),
        (510, 610, 19.1, -7.2, "moth-b", 0.33, -0.19),
        (840, 585, 16.9, -11.4, "moth-a", 0.37, -0.28),
        (980, 625, 21.1, -4.8, "moth-b", 0.41, -0.13),
    ]
    selected = moths if is_home else moths[::2]
    return "\n      ".join(
        f'<g transform="translate({x},{y})">'
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<g class="moth-flap" style="animation-duration:{fdur:.2f}s;animation-delay:{fdel:.2f}s">'
        f'<ellipse cx="-1.8" cy="0" rx="2.0" ry="1.1" fill="#f7f5eb" opacity="0.92" transform="rotate(-16 -1.8 0)"/>'
        f'<ellipse cx="1.8" cy="0" rx="2.0" ry="1.1" fill="#f7f5eb" opacity="0.92" transform="rotate(16 1.8 0)"/>'
        f"</g></g></g>"
        for x, y, dur, delay, cls, fdur, fdel in selected
    )


def build_orchard_pollen(is_home: bool) -> str:
    """Sunlit golden pollen motes drifting lazily through the pre-war Isengard orchards (Light mode)."""
    motes = [
        (240, 540, 1.5, 17.3, -2.4, "pollen-a"),
        (315, 595, 1.3, 21.1, -9.1, "pollen-b"),
        (430, 520, 1.4, 19.7, -5.6, "pollen-a"),
        (560, 635, 1.25, 23.3, -14.2, "pollen-b"),
        (785, 535, 1.4, 18.7, -3.8, "pollen-a"),
        (890, 605, 1.5, 22.7, -11.5, "pollen-b"),
        (1015, 555, 1.3, 20.3, -7.9, "pollen-a"),
        (1110, 615, 1.4, 24.1, -16.4, "pollen-b"),
    ]
    selected = motes if is_home else motes[::2]
    return "\n      ".join(
        f'<g transform="translate({x},{y})">'
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<circle cx="0" cy="0" r="{r * 2.5:.1f}" fill="#fff6d6" opacity="0.26"/>'
        f'<circle cx="0" cy="0" r="{r:.2f}" fill="#fff8de"/>'
        f"</g></g>"
        for x, y, r, dur, delay, cls in selected
    )


def build_day_birds() -> str:
    """Graceful swept-wing mountain hawks/eagles + a distant high flock soaring behind Orthanc (Light mode)."""
    # Swept-wing soaring bird silhouette (tapered body + curved tapered wings, no stick-figure 'M')
    hawk_path = (
        "M -9.5 1.4 C -6.2 -1.8 -3.0 -2.1 -0.6 -0.4 "
        "L 0 -1.2 L 0.6 -0.4 C 3.0 -2.1 6.2 -1.8 9.5 1.4 "
        "C 6.0 -0.2 3.2 -0.3 0.9 1.0 L 0 2.0 L -0.9 1.0 "
        "C -3.2 -0.3 -6.0 -0.2 -9.5 1.4 Z"
    )
    # 3 high soaring hawks/eagles (long calm glides, rare gentle wingbeats)
    soarers = [
        (0, 114, 1.02, 47.0, -11.0, "glide-bird-1", 7.3, -1.4, "#3b4652"),
        (0, 150, 0.84, 59.0, -31.0, "glide-bird-2", 8.7, -3.9, "#485461"),
        (0, 88, 0.72, 67.0, -45.0, "glide-bird-3", 9.3, -5.2, "#546170"),
    ]
    out = [
        f'<g transform="translate({x},{y}) scale({sc:.2f})">'
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<path d="{hawk_path}" fill="{col}" class="day-wing" '
        f'style="animation-duration:{wdur:.2f}s;animation-delay:{wdel:.2f}s"/>'
        f"</g></g>"
        for x, y, sc, dur, delay, cls, wdur, wdel, col in soarers
    ]
    # Distant high flock of 4 tiny birds wheeling together across the upper mountain gap
    flock_offsets = [(0, 0, 0.46, 6.1, -0.4), (-16, 6, 0.42, 6.9, -2.1), (-28, -4, 0.38, 7.3, -3.7), (-42, 4, 0.40, 6.5, -1.6)]
    flock_xml = "\n        ".join(
        f'<g transform="translate({dx},{dy}) scale({sc:.2f})">'
        f'<path d="{hawk_path}" fill="#53606e" class="day-wing" '
        f'style="animation-duration:{wdur:.2f}s;animation-delay:{wdel:.2f}s"/>'
        f"</g>"
        for dx, dy, sc, wdur, wdel in flock_offsets
    )
    out.append(
        f'<g transform="translate(0,174)">'
        f'<g class="glide-flock" style="animation-duration:73.0s;animation-delay:-18.0s">\n        {flock_xml}\n      </g></g>'
    )
    return "\n      ".join(out)


def build_day_orchard_petals(is_home: bool) -> str:
    """Delicate pale blossom petals drifting from the flowering pre-war Isengard fruit trees."""
    op = "0.86" if is_home else "0.52"
    # (x, y, rx, ry, col, dur, delay, cls)
    petals = [
        (195, 535, 2.6, 1.3, "#fff6eb", 14.3, -1.8, "petal-a"),
        (330, 585, 2.2, 1.1, "#f7e6df", 17.1, -6.4, "petal-b"),
        (445, 515, 2.4, 1.2, "#fffaf0", 15.7, -11.2, "petal-a"),
        (540, 608, 2.1, 1.0, "#f5e2da", 18.9, -4.3, "petal-b"),
        (780, 528, 2.5, 1.2, "#fff6eb", 16.3, -8.7, "petal-a"),
        (885, 576, 2.3, 1.1, "#f8e8e0", 19.7, -13.1, "petal-b"),
        (1005, 540, 2.4, 1.2, "#fffaf0", 15.1, -3.2, "petal-a"),
        (1125, 592, 2.2, 1.1, "#f6e5dc", 17.9, -9.8, "petal-b"),
        (268, 636, 2.3, 1.1, "#fff6eb", 16.7, -12.4, "petal-a"),
        (955, 628, 2.4, 1.2, "#fff8ed", 18.3, -5.9, "petal-b"),
    ]
    if not is_home:
        petals = petals[:6]
    inner = "\n      ".join(
        f'<g transform="translate({x},{y})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="{col}" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for x, y, rx, ry, col, dur, delay, cls in petals
    )
    return f'<g id="orchard-petals" opacity="{op}">\n      {inner}\n    </g>'


def build_day_garden_breeze(is_home: bool) -> str:
    """Soft sunlit breeze waves rippling across the pre-war Isengard lawns and orchard canopies."""
    op = "0.86" if is_home else "0.48"
    waves = [
        (260, 595, 190, 24, -5, 16.7, -2.3, "breeze-a"),
        (520, 645, 210, 26, -2, 19.9, -8.8, "breeze-b"),
        (860, 610, 195, 24, 3, 17.9, -5.4, "breeze-a"),
        (1090, 648, 185, 22, 5, 21.3, -12.6, "breeze-b"),
    ]
    inner = "\n      ".join(
        f'<g transform="translate({cx},{cy}) rotate({rot})">'
        f'<ellipse cx="0" cy="0" rx="{rx}" ry="{ry}" fill="url(#gardenBreezeGrad)" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        f"</g>"
        for cx, cy, rx, ry, rot, dur, delay, cls in waves
    )
    return f'<g id="garden-breeze" opacity="{op}" style="mix-blend-mode:soft-light">\n      {inner}\n    </g>'


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    is_home = surface == "home"
    y_shift = -46 if is_home else 0

    base_bg = "#0b0c10" if is_dark else "#ecece6"
    img_filter = "" if is_dark else ' filter="url(#dayRichness)"'

    surface_grad = (
        f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="45%" stop-color="{base_bg}" stop-opacity="0.72"/>
      <stop offset="70%" stop-color="{base_bg}" stop-opacity="0.98"/>
      <stop offset="75%" stop-color="{base_bg}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>"""
        if is_home
        else f"""    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.14 if is_dark else 0.04}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.24 if is_dark else 0.10}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.54 if is_dark else 0.22}"/>
    </radialGradient>"""
    )

    extra_fade = (
        '<rect x="0" y="545" width="1344" height="211" fill="url(#homeBottomFade)"/>'
        if is_home
        else '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'
    )

    if is_dark:
        pit_a_hi = (0.68, 0.98, 0.74, 0.94) if is_home else (0.36, 0.52, 0.40, 0.50)
        pit_b_hi = (0.88, 0.62, 1.00, 0.72) if is_home else (0.46, 0.34, 0.52, 0.38)
        pit_c_hi = (0.74, 0.60, 0.96, 0.70) if is_home else (0.38, 0.32, 0.50, 0.36)
        pit_rm = 0.86 if is_home else 0.46
        crebain_op = "0.88" if is_home else "0.58"

        calm_cls = "" if is_home else ' class="calm-hide"'
        lightning_def = """    <radialGradient id="lightningGlow" cx="50%" cy="42%" r="55%">
      <stop offset="0%" stop-color="#dcecff" stop-opacity="0.92"/>
      <stop offset="45%" stop-color="#8eb8e8" stop-opacity="0.46"/>
      <stop offset="100%" stop-color="#3a5275" stop-opacity="0"/>
    </radialGradient>"""
        lightning_fx = f"""
    <!-- 2a. Storm-Sheet Lightning Behind Orthanc -->
    <g id="storm-lightning" mask="url(#behindOrthancMask)" style="mix-blend-mode:screen"{calm_cls}>
      <ellipse cx="420" cy="145" rx="310" ry="125" fill="url(#lightningGlow)" class="storm-flash-1"/>
      <ellipse cx="940" cy="130" rx="290" ry="118" fill="url(#lightningGlow)" class="storm-flash-2"/>
    </g>"""
        lightning_css = """    @keyframes stormFlash1 {
      0%, 78%, 100% { opacity: 0; }
      81% { opacity: 0.28; }
      83% { opacity: 0.07; }
      85.5% { opacity: 0.24; }
      90% { opacity: 0; }
    }
    @keyframes stormFlash2 {
      0%, 80%, 100% { opacity: 0; }
      83% { opacity: 0.25; }
      85% { opacity: 0.06; }
      87.5% { opacity: 0.30; }
      92% { opacity: 0; }
    }
    .storm-flash-1 { animation: stormFlash1 53s ease-out infinite -11.93s; }
    .storm-flash-2 { animation: stormFlash2 79s ease-out infinite -9.12s; }"""
        patrol_3_css = """    @keyframes torchPatrol3 {
      0% { transform: translate(965px, 480px); opacity: 0; }
      10% { opacity: 0.94; }
      88% { opacity: 0.94; }
      100% { transform: translate(1225px, 608px); opacity: 0; }
    }
    .torch-patrol-3 { animation: torchPatrol3 71s linear infinite -29s; }"""
        flare_def = """    <radialGradient id="orthancRimFlareL" cx="15%" cy="88%" r="82%">
      <stop offset="0%" stop-color="#ff8c2e" stop-opacity="0.62"/>
      <stop offset="44%" stop-color="#ff5e14" stop-opacity="0.26"/>
      <stop offset="78%" stop-color="#b82406" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#b82406" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orthancRimFlareR" cx="85%" cy="88%" r="82%">
      <stop offset="0%" stop-color="#ff8c2e" stop-opacity="0.62"/>
      <stop offset="44%" stop-color="#ff5e14" stop-opacity="0.26"/>
      <stop offset="78%" stop-color="#b82406" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#b82406" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="heatShimmerGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffb86c" stop-opacity="0.28"/>
      <stop offset="58%" stop-color="#ff6a18" stop-opacity="0.11"/>
      <stop offset="100%" stop-color="#ff4808" stop-opacity="0"/>
    </radialGradient>"""
        flare_css = """    @keyframes pitFlare1 {
      0%, 74%, 100% { opacity: 0; transform: scale(0.94); }
      80% { opacity: 0.54; transform: scale(1.04); }
      85% { opacity: 0.74; transform: scale(1.08); }
      93% { opacity: 0.22; transform: scale(1.01); }
    }
    @keyframes pitFlare2 {
      0%, 76%, 100% { opacity: 0; transform: scale(0.94); }
      82% { opacity: 0.50; transform: scale(1.03); }
      87% { opacity: 0.70; transform: scale(1.07); }
      94% { opacity: 0.18; transform: scale(1.00); }
    }
    @keyframes orthancRimFlare1 {
      0%, 74%, 100% { opacity: 0; }
      80% { opacity: 0.34; }
      85% { opacity: 0.52; }
      93% { opacity: 0.16; }
    }
    @keyframes orthancRimFlare2 {
      0%, 76%, 100% { opacity: 0; }
      82% { opacity: 0.30; }
      87% { opacity: 0.48; }
      94% { opacity: 0.14; }
    }
    @keyframes flareSparkBurstA {
      0%, 76%, 100% { transform: translate(0px, 0px) scale(0.4); opacity: 0; }
      82% { transform: translate(-10px, -28px) scale(1.0); opacity: 0.95; }
      89% { transform: translate(-22px, -74px) scale(0.65); opacity: 0.58; }
      96% { transform: translate(-30px, -112px) scale(0.25); opacity: 0; }
    }
    @keyframes flareSparkBurstB {
      0%, 76%, 100% { transform: translate(0px, 0px) scale(0.4); opacity: 0; }
      83% { transform: translate(12px, -32px) scale(0.95); opacity: 0.90; }
      90% { transform: translate(20px, -78px) scale(0.55); opacity: 0.48; }
      97% { transform: translate(28px, -118px) scale(0.22); opacity: 0; }
    }
    @keyframes flareSparkBurstC {
      0%, 77%, 100% { transform: translate(0px, 0px) scale(0.4); opacity: 0; }
      83.5% { transform: translate(-4px, -38px) scale(1.05); opacity: 0.96; }
      90.5% { transform: translate(8px, -88px) scale(0.58); opacity: 0.52; }
      97% { transform: translate(14px, -126px) scale(0.20); opacity: 0; }
    }
    @keyframes heatShimmer {
      0%, 100% { transform: translateY(3px) scaleY(0.94); opacity: 0.10; }
      42% { transform: translateY(-2px) scaleY(1.06); opacity: 0.28; }
      76% { transform: translateY(-3px) scaleY(0.98); opacity: 0.16; }
    }
    .pit-flare-1 { transform-box: fill-box; transform-origin: center; animation: pitFlare1 47s ease-in-out infinite -21.95s; }
    .pit-flare-2 { transform-box: fill-box; transform-origin: center; animation: pitFlare2 67s ease-in-out infinite -14.29s; }
    .orthanc-flare-1 { animation: orthancRimFlare1 47s ease-in-out infinite -21.95s; }
    .orthanc-flare-2 { animation: orthancRimFlare2 67s ease-in-out infinite -14.29s; }
    .flare-spark-1a { transform-box: fill-box; transform-origin: center; animation: flareSparkBurstA 47s ease-out infinite -21.95s; }
    .flare-spark-1b { transform-box: fill-box; transform-origin: center; animation: flareSparkBurstB 47s ease-out infinite -21.95s; }
    .flare-spark-1c { transform-box: fill-box; transform-origin: center; animation: flareSparkBurstC 47s ease-out infinite -21.95s; }
    .flare-spark-2a { transform-box: fill-box; transform-origin: center; animation: flareSparkBurstA 67s ease-out infinite -14.29s; }
    .flare-spark-2b { transform-box: fill-box; transform-origin: center; animation: flareSparkBurstB 67s ease-out infinite -14.29s; }
    .shimmer-a { transform-box: fill-box; transform-origin: center; animation: heatShimmer 6.1s ease-in-out infinite -1.3s; }
    .shimmer-b { transform-box: fill-box; transform-origin: center; animation: heatShimmer 7.9s ease-in-out infinite -3.7s; }"""
        patrol_3_rm = "\n      .torch-patrol-3 { transform: translate(1110px, 550px); opacity: 0.86; }"
        flare_rm = "\n      .pit-flare-1, .pit-flare-2, .orthanc-flare-1, .orthanc-flare-2, .flare-spark-1a, .flare-spark-1b, .flare-spark-1c, .flare-spark-2a, .flare-spark-2b, .shimmer-a, .shimmer-b { opacity: 0; }"
        lightning_rm = "\n      .storm-flash-1, .storm-flash-2 { opacity: 0; }"
        ember_b_kf = (
            """
    @keyframes emberRiseB {
      0% { transform: translate(0px, 0px) scale(0.6); opacity: 0; }
      20% { opacity: 0.88; }
      46% { transform: translate(16px, -58px) scale(0.50); }
      78% { transform: translate(-6px, -112px) scale(0.34); opacity: 0.40; }
      100% { transform: translate(20px, -155px) scale(0.25); opacity: 0; }
    }"""
            if is_home
            else ""
        )
        ember_b_cls = (
            "\n    .ember-b { transform-box: fill-box; transform-origin: center; animation: emberRiseB 11.3s ease-out infinite; }"
            if is_home
            else ""
        )
        ember_rm_sel = ".ember-a, .ember-b" if is_home else ".ember-a"

        mode_defs = f"""    <filter id="pitMaskFeather" x="-10%" y="-10%" width="120%" height="120%">
      <feGaussianBlur stdDeviation="5.5"/>
    </filter>
    <filter id="smokeNoise" x="-30%" y="-30%" width="160%" height="160%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.016 0.030" numOctaves="2" seed="11" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                2.0 0 0 0 -0.35" result="smokeAlpha"/>
      <feComposite in="SourceGraphic" in2="smokeAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="3.0"/>
    </filter>

    <!-- Sky Mask Cutting Out Orthanc's Obsidian Spire so Clouds & Lightning Stay Behind the Tower -->
    <mask id="behindOrthancMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="360">
      <rect x="0" y="0" width="1344" height="360" fill="#ffffff"/>
      <path d="M 605 360 L 626 160 L 634 48 L 652 98 L 672 44 L 690 98 L 708 48 L 716 160 L 738 360 Z" fill="#000000"/>
    </mask>

    <!-- Soft-Feathered War-Pit Opening Mask so Molten Glows & Surges Stay Inside the Excavations -->
    <mask id="warPitsMask" maskUnits="userSpaceOnUse" x="0" y="440" width="1344" height="316">
      <rect x="0" y="440" width="1344" height="316" fill="#000000"/>
      <g filter="url(#pitMaskFeather)" fill="#ffffff">
        <!-- Front-left pit -->
        <path d="M 300 638 Q 320 590 408 588 Q 496 592 516 638 Q 496 686 406 692 Q 320 684 300 638 Z"/>
        <!-- Back-left pit -->
        <path d="M 360 502 Q 380 468 446 466 Q 510 468 530 502 Q 510 534 446 536 Q 380 534 360 502 Z"/>
        <!-- Front-right pit -->
        <path d="M 824 642 Q 846 594 935 592 Q 1022 596 1044 642 Q 1022 690 935 694 Q 846 686 824 642 Z"/>
        <!-- Back-right pit -->
        <path d="M 774 505 Q 794 472 855 470 Q 916 472 936 505 Q 916 536 855 538 Q 794 536 774 505 Z"/>
      </g>
    </mask>

    <radialGradient id="darkCloudGrad" cx="50%" cy="46%" r="50%">
      <stop offset="0%" stop-color="#0b0e16" stop-opacity="0.62"/>
      <stop offset="56%" stop-color="#1e2838" stop-opacity="0.38"/>
      <stop offset="82%" stop-color="#38475c" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#38475c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="smokeGrad" cx="50%" cy="56%" r="50%">
      <stop offset="0%" stop-color="#7c5b46" stop-opacity="0.64"/>
      <stop offset="46%" stop-color="#524846" stop-opacity="0.38"/>
      <stop offset="78%" stop-color="#36363c" stop-opacity="0.15"/>
      <stop offset="100%" stop-color="#181a22" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="forgeRimWash" cx="50%" cy="54%" r="50%">
      <stop offset="0%" stop-color="#ff6a18" stop-opacity="0.54"/>
      <stop offset="48%" stop-color="#d93808" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#4a0800" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="forgeGlow" cx="50%" cy="56%" r="50%">
      <stop offset="0%" stop-color="#ffaa3b" stop-opacity="0.90"/>
      <stop offset="35%" stop-color="#ff6a18" stop-opacity="0.64"/>
      <stop offset="72%" stop-color="#9e1602" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#3a0400" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="forgeThroat" cx="50%" cy="52%" r="50%">
      <stop offset="0%" stop-color="#fff0b8" stop-opacity="0.92"/>
      <stop offset="28%" stop-color="#ffca66" stop-opacity="0.64"/>
      <stop offset="58%" stop-color="#ff7a1c" stop-opacity="0.24"/>
      <stop offset="84%" stop-color="#b82806" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#7a1400" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="smokeUnderlit" cx="50%" cy="78%" r="54%">
      <stop offset="0%" stop-color="#ff7e28" stop-opacity="0.46"/>
      <stop offset="46%" stop-color="#d9420e" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#4a0c02" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="torchHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffe094" stop-opacity="0.92"/>
      <stop offset="38%" stop-color="#ff7a1c" stop-opacity="0.44"/>
      <stop offset="100%" stop-color="#b82406" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="torchGroundPool" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ff9a3d" stop-opacity="0.42"/>
      <stop offset="52%" stop-color="#d9480c" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#5c1204" stop-opacity="0"/>
    </radialGradient>
{flare_def}
{lightning_def}
{surface_grad}"""

        mode_style = f"""    @keyframes cloudFloat {{
      0% {{ transform: translateX(-340px); opacity: 0; }}
      10% {{ opacity: 0.88; }}
      88% {{ opacity: 0.88; }}
      100% {{ transform: translateX(1420px); opacity: 0; }}
    }}
    @keyframes pitA {{
      0%, 100% {{ opacity: {pit_a_hi[0]:.2f}; }}
      24% {{ opacity: {pit_a_hi[1]:.2f}; }}
      52% {{ opacity: {pit_a_hi[2]:.2f}; }}
      78% {{ opacity: {pit_a_hi[3]:.2f}; }}
    }}
    @keyframes pitB {{
      0%, 100% {{ opacity: {pit_b_hi[0]:.2f}; }}
      20% {{ opacity: {pit_b_hi[1]:.2f}; }}
      48% {{ opacity: {pit_b_hi[2]:.2f}; }}
      74% {{ opacity: {pit_b_hi[3]:.2f}; }}
    }}
    @keyframes pitC {{
      0%, 100% {{ opacity: {pit_c_hi[0]:.2f}; }}
      30% {{ opacity: {pit_c_hi[1]:.2f}; }}
      62% {{ opacity: {pit_c_hi[2]:.2f}; }}
      84% {{ opacity: {pit_c_hi[3]:.2f}; }}
    }}
    @keyframes foundrySmokeA {{
      0% {{ transform: translate(0px, 0px) scale(0.62); opacity: 0; }}
      18% {{ opacity: 0.78; }}
      44% {{ transform: translate(-8px, -88px) scale(1.32); opacity: 0.62; }}
      76% {{ transform: translate(22px, -176px) scale(2.02); opacity: 0.34; }}
      100% {{ transform: translate(40px, -252px) scale(2.55); opacity: 0; }}
    }}
    @keyframes foundrySmokeB {{
      0% {{ transform: translate(0px, 0px) scale(0.66); opacity: 0; }}
      20% {{ opacity: 0.72; }}
      48% {{ transform: translate(18px, -96px) scale(1.38); opacity: 0.56; }}
      78% {{ transform: translate(8px, -182px) scale(2.06); opacity: 0.30; }}
      100% {{ transform: translate(34px, -244px) scale(2.48); opacity: 0; }}
    }}
    @keyframes emberRiseA {{
      0% {{ transform: translate(0px, 0px) scale(0.7); opacity: 0; }}
      18% {{ opacity: 0.94; }}
      44% {{ transform: translate(-16px, -64px) scale(0.56); }}
      76% {{ transform: translate(6px, -124px) scale(0.38); opacity: 0.48; }}
      100% {{ transform: translate(-22px, -170px) scale(0.25); opacity: 0; }}
    }}{ember_b_kf}
    @keyframes crebainA {{
      0% {{ transform: translate(-112px, 12px) scale(0.84); opacity: 0; }}
      16% {{ transform: translate(-56px, -4px) scale(0.96); opacity: 0.92; }}
      48% {{ transform: translate(114px, -16px) scale(1.12); opacity: 0.94; }}
      76% {{ transform: translate(18px, 6px) scale(0.82); opacity: 0.84; }}
      100% {{ transform: translate(-112px, 12px) scale(0.80); opacity: 0; }}
    }}
    @keyframes crebainB {{
      0% {{ transform: translate(118px, -8px) scale(0.82); opacity: 0; }}
      18% {{ transform: translate(48px, 6px) scale(0.98); opacity: 0.88; }}
      52% {{ transform: translate(-106px, 14px) scale(1.10); opacity: 0.90; }}
      80% {{ transform: translate(-12px, -10px) scale(0.80); opacity: 0.78; }}
      100% {{ transform: translate(118px, -8px) scale(0.82); opacity: 0; }}
    }}
    @keyframes wingBeat {{
      0%, 100% {{ transform: scaleY(1); }}
      26% {{ transform: scaleY(0.32); }}
      52% {{ transform: scaleY(0.96); }}
      74%, 88% {{ transform: scaleY(0.86); }}
    }}
    @keyframes pitThroat {{
      0%, 100% {{ opacity: 0.80; transform: scale(0.98); }}
      34% {{ opacity: 0.96; transform: scale(1.03); }}
      62% {{ opacity: 0.84; transform: scale(0.99); }}
      82% {{ opacity: 0.94; transform: scale(1.02); }}
    }}
    @keyframes smokeBounce {{
      0%, 100% {{ opacity: 0.48; transform: translateY(2px) scale(0.96); }}
      44% {{ opacity: 0.92; transform: translateY(-4px) scale(1.06); }}
      76% {{ opacity: 0.60; transform: translateY(-1px) scale(1.00); }}
    }}
    @keyframes torchBob {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-1.1px); }}
    }}
    @keyframes torchFlicker {{
      0%, 100% {{ opacity: 0.68; transform: scale(0.92); }}
      35% {{ opacity: 1; transform: scale(1.1); }}
      68% {{ opacity: 0.76; transform: scale(0.96); }}
    }}
    @keyframes torchPatrol1 {{
      0% {{ transform: translate(598px, 682px); opacity: 0; }}
      10% {{ opacity: 0.94; }}
      52% {{ transform: translate(626px, 578px); opacity: 0.94; }}
      88% {{ opacity: 0.9; }}
      100% {{ transform: translate(532px, 544px); opacity: 0; }}
    }}
    @keyframes torchPatrol2 {{
      0% {{ transform: translate(738px, 556px); opacity: 0; }}
      12% {{ opacity: 0.92; }}
      55% {{ transform: translate(750px, 612px); opacity: 0.92; }}
      88% {{ opacity: 0.88; }}
      100% {{ transform: translate(734px, 686px); opacity: 0; }}
    }}
    .cloud-1 {{ animation: cloudFloat 149s linear infinite -29s; }}
    .cloud-2 {{ animation: cloudFloat 179s linear infinite -97s; }}
    .pit-a {{ animation: pitA 5.3s ease-in-out infinite; }}
    .pit-b {{ animation: pitB 6.7s ease-in-out infinite; }}
    .pit-c {{ animation: pitC 5.9s ease-in-out infinite; }}
    .pit-throat {{ transform-box: fill-box; transform-origin: center; animation: pitThroat 4.3s ease-in-out infinite; }}
    .smoke-bounce {{ transform-box: fill-box; transform-origin: center; animation: smokeBounce 5.3s ease-in-out infinite; }}
    .foundry-smoke-a {{ animation: foundrySmokeA 21.1s ease-out infinite; }}
    .foundry-smoke-b {{ animation: foundrySmokeB 27.1s ease-out infinite; }}
    .ember-a {{ transform-box: fill-box; transform-origin: center; animation: emberRiseA 10.1s ease-out infinite; }}{ember_b_cls}
    .crebain-a {{ animation: crebainA 29s ease-in-out infinite; }}
    .crebain-b {{ animation: crebainB 31s ease-in-out infinite; }}
    .wing-beat {{ transform-box: fill-box; transform-origin: center; animation: wingBeat 0.53s ease-in-out infinite; }}
    .torch-bob {{ animation: torchBob 0.73s ease-in-out infinite; }}
    .torch-flicker {{ transform-box: fill-box; transform-origin: center; animation: torchFlicker 2.11s ease-in-out infinite; }}
    .torch-flicker-2 {{ transform-box: fill-box; transform-origin: center; animation: torchFlicker 2.69s ease-in-out infinite -0.9s; }}
    .torch-patrol-1 {{ animation: torchPatrol1 37s linear infinite -11s; }}
    .torch-patrol-2 {{ animation: torchPatrol2 31s linear infinite -17s; }}
{patrol_3_css}
{flare_css}
{lightning_css}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .pit-a, .pit-b, .pit-c {{ opacity: {pit_rm:.2f}; }}
      .pit-throat {{ opacity: 0.72; transform: scale(1); }}
      .smoke-bounce {{ opacity: 0.54; transform: none; }}
      .cloud-1 {{ transform: translateX(180px); opacity: 0.78; }}
      .cloud-2 {{ transform: translateX(760px); opacity: 0.65; }}
      .foundry-smoke-a, .foundry-smoke-b {{ transform: translate(16px, -96px) scale(1.45); opacity: 0.42; }}
      .crebain-a {{ transform: translate(-42px, -6px) scale(0.95); opacity: 0.85; }}
      .crebain-b {{ transform: translate(54px, 4px) scale(0.92); opacity: 0.80; }}
      .torch-patrol-1 {{ transform: translate(612px, 622px); opacity: 0.88; }}
      .torch-patrol-2 {{ transform: translate(748px, 604px); opacity: 0.84; }}{patrol_3_rm}{flare_rm}{lightning_rm}
      {ember_rm_sel} {{ opacity: 0; }}
    }}"""

        mode_fx = f"""{lightning_fx}
    <!-- 2. Brooding Storm Clouds Drifting Behind Orthanc (gradient-softened multi-lobe, zero filter cost) -->
    <g id="storm-clouds" mask="url(#behindOrthancMask)">
      <g class="cloud-1">
        <ellipse cx="140" cy="94" rx="185" ry="30" fill="url(#darkCloudGrad)"/>
        <ellipse cx="260" cy="80" rx="150" ry="26" fill="url(#darkCloudGrad)" opacity="0.86"/>
        <ellipse cx="360" cy="96" rx="130" ry="22" fill="url(#darkCloudGrad)" opacity="0.72"/>
      </g>
      <g class="cloud-2">
        <ellipse cx="135" cy="138" rx="165" ry="24" fill="url(#darkCloudGrad)" opacity="0.80"/>
        <ellipse cx="245" cy="128" rx="125" ry="20" fill="url(#darkCloudGrad)" opacity="0.68"/>
      </g>
    </g>

    <!-- 3. Tiny Crebain Flocks Circling Orthanc's Four-Horned Pinnacle -->
    <g id="crebain-flock" opacity="{crebain_op}">
      {build_crebain(is_home)}
    </g>

    <!-- 4. Saruman's Excavated War-Pits: Foundry Smoke, Molten Glow and Rising Sparks -->
    {build_war_pits(is_home)}

    <!-- 5. Tiny Moving Orc Torch Patrols Around the Ring Road and War-Pits -->
    {build_orc_torches(is_home)}"""
    else:
        calm_birds_cls = "" if is_home else ' class="calm-hide"'
        birds_fx = f"""
    <!-- 2b. High Soaring Mountain Birds & Distant Flock (masked behind Orthanc) -->
    <g id="day-birds" mask="url(#behindOrthancMask)" opacity="0.76"{calm_birds_cls}>
      {build_day_birds()}
    </g>"""
        birds_css = """    @keyframes glideBird1 {
      0% { transform: translate(-40px, 8px); opacity: 0; }
      10% { opacity: 0.86; }
      52% { transform: translate(680px, -18px); opacity: 0.90; }
      90% { opacity: 0.80; }
      100% { transform: translate(1390px, -4px); opacity: 0; }
    }
    @keyframes glideBird2 {
      0% { transform: translate(1390px, -10px); opacity: 0; }
      12% { opacity: 0.80; }
      54% { transform: translate(640px, 12px); opacity: 0.84; }
      88% { opacity: 0.74; }
      100% { transform: translate(-40px, -2px); opacity: 0; }
    }
    @keyframes glideBird3 {
      0% { transform: translate(-40px, -4px); opacity: 0; }
      12% { opacity: 0.70; }
      50% { transform: translate(710px, 10px); opacity: 0.76; }
      88% { opacity: 0.66; }
      100% { transform: translate(1390px, -10px); opacity: 0; }
    }
    @keyframes glideFlock {
      0% { transform: translate(-70px, 10px); opacity: 0; }
      12% { opacity: 0.72; }
      54% { transform: translate(690px, -14px); opacity: 0.78; }
      88% { opacity: 0.66; }
      100% { transform: translate(1410px, 2px); opacity: 0; }
    }
    @keyframes dayWing {
      0%, 72%, 100% { transform: scaleY(1); }
      79% { transform: scaleY(0.42); }
      86% { transform: scaleY(0.96); }
      93% { transform: scaleY(0.62); }
    }
    .glide-bird-1 { animation: glideBird1 47s linear infinite -11s; }
    .glide-bird-2 { animation: glideBird2 59s linear infinite -31s; }
    .glide-bird-3 { animation: glideBird3 67s linear infinite -45s; }
    .glide-flock { animation: glideFlock 73s linear infinite -18s; }
    .day-wing { transform-box: fill-box; transform-origin: center; animation: dayWing 7.9s ease-in-out infinite; }"""
        birds_rm = """
      .glide-bird-1 { transform: translate(420px, -8px); opacity: 0.75; }
      .glide-bird-2 { transform: translate(860px, 6px); opacity: 0.70; }
      .glide-bird-3 { transform: translate(580px, 4px); opacity: 0.62; }
      .glide-flock { transform: translate(310px, -4px); opacity: 0.60; }"""
        moth_b_kf = (
            """
    @keyframes mothB {
      0%, 100% { transform: translate(0px, 0px) rotate(8deg); }
      30% { transform: translate(-24px, -12px) rotate(-12deg); }
      65% { transform: translate(-12px, -20px) rotate(10deg); }
    }"""
            if is_home
            else ""
        )
        pollen_b_kf = (
            """
    @keyframes pollenDriftB {
      0% { transform: translate(0px, 0px) scale(0.70); opacity: 0; }
      20% { opacity: 0.60; }
      54% { transform: translate(-16px, -18px) scale(1.08); opacity: 0.68; }
      84% { transform: translate(-6px, -34px) scale(0.82); opacity: 0.30; }
      100% { transform: translate(-22px, -48px) scale(0.62); opacity: 0; }
    }"""
            if is_home
            else ""
        )
        moth_b_cls = "\n    .moth-b { animation: mothB 19.1s ease-in-out infinite; }" if is_home else ""
        pollen_b_cls = (
            "\n    .pollen-b { transform-box: fill-box; transform-origin: center; animation: pollenDriftB 22.7s ease-in-out infinite; }"
            if is_home
            else ""
        )
        pollen_rm_sel = ".pollen-a, .pollen-b" if is_home else ".pollen-a"

        mode_defs = f"""    <filter id="dayCloud" x="-25%" y="-45%" width="150%" height="190%" color-interpolation-filters="sRGB">
      <feTurbulence type="fractalNoise" baseFrequency="0.006 0.018" numOctaves="2" seed="17" result="rawNoise"/>
      <feColorMatrix in="rawNoise" type="matrix"
        values="0 0 0 0 0
                0 0 0 0 0
                0 0 0 0 0
                2.2 0 0 0 -0.55" result="cloudAlpha"/>
      <feComposite in="SourceGraphic" in2="cloudAlpha" operator="in" result="textured"/>
      <feGaussianBlur in="textured" stdDeviation="4.0"/>
    </filter>
    <filter id="dayRichness" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.20" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="0.86" intercept="-0.02"/>
        <feFuncG type="linear" slope="0.87" intercept="-0.02"/>
        <feFuncB type="linear" slope="0.86" intercept="-0.02"/>
      </feComponentTransfer>
    </filter>

    <!-- Sky Mask Cutting Out Orthanc's Obsidian Spire so Clouds Drift Behind the Tower -->
    <mask id="behindOrthancMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="360">
      <rect x="0" y="0" width="1344" height="360" fill="#ffffff"/>
      <path d="M 605 360 L 626 160 L 634 48 L 652 98 L 672 44 L 690 98 L 708 48 L 716 160 L 738 360 Z" fill="#000000"/>
    </mask>

    <radialGradient id="dayCloudGrad" cx="50%" cy="46%" r="50%">
      <stop offset="0%" stop-color="#fff4e6" stop-opacity="0.56"/>
      <stop offset="56%" stop-color="#f3e6d6" stop-opacity="0.30"/>
      <stop offset="86%" stop-color="#e8dccb" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#e8dccb" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="daySunbeamCross" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#fff3d2" stop-opacity="0"/>
      <stop offset="32%" stop-color="#fff1c8" stop-opacity="0.16"/>
      <stop offset="52%" stop-color="#fff6db" stop-opacity="0.22"/>
      <stop offset="72%" stop-color="#ffeab8" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#ffe2a4" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="daySunbeamVert" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.12"/>
      <stop offset="28%" stop-color="#ffffff" stop-opacity="0.95"/>
      <stop offset="76%" stop-color="#ffffff" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </linearGradient>
    <mask id="daySunbeamMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1344" height="756">
      <rect x="0" y="0" width="1344" height="660" fill="url(#daySunbeamVert)"/>
    </mask>
    <radialGradient id="valleyMistGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff7ea" stop-opacity="0.28"/>
      <stop offset="56%" stop-color="#e8e2d6" stop-opacity="0.13"/>
      <stop offset="100%" stop-color="#d8d2c6" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="gardenBreezeGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff5cc" stop-opacity="0.44"/>
      <stop offset="56%" stop-color="#e8dc9c" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#c8be7c" stop-opacity="0"/>
    </radialGradient>
{surface_grad}"""

        mode_style = f"""    @keyframes cloudFloat {{
      0% {{ transform: translateX(-340px); opacity: 0; }}
      10% {{ opacity: 0.62; }}
      88% {{ opacity: 0.62; }}
      100% {{ transform: translateX(1420px); opacity: 0; }}
    }}
    @keyframes mothA {{
      0%, 100% {{ transform: translate(0px, 0px) rotate(-6deg); }}
      25% {{ transform: translate(22px, -14px) rotate(12deg); }}
      55% {{ transform: translate(40px, -4px) rotate(-10deg); }}
      80% {{ transform: translate(16px, -18px) rotate(8deg); }}
    }}{moth_b_kf}
    @keyframes mothFlap {{
      0%, 100% {{ transform: scaleX(1); }}
      50% {{ transform: scaleX(0.3); }}
    }}
    @keyframes pollenDriftA {{
      0% {{ transform: translate(0px, 0px) scale(0.75); opacity: 0; }}
      18% {{ opacity: 0.65; }}
      52% {{ transform: translate(18px, -16px) scale(1.05); opacity: 0.72; }}
      82% {{ transform: translate(8px, -32px) scale(0.85); opacity: 0.34; }}
      100% {{ transform: translate(24px, -46px) scale(0.65); opacity: 0; }}
    }}{pollen_b_kf}
    .cloud-1 {{ animation: cloudFloat 149s linear infinite -29s; }}
    .cloud-2 {{ animation: cloudFloat 179s linear infinite -97s; }}
    .moth-a {{ animation: mothA 16.9s ease-in-out infinite; }}{moth_b_cls}
    .moth-flap {{ transform-box: fill-box; transform-origin: center; animation: mothFlap 0.33s ease-in-out infinite; }}
    @keyframes dayBeamA {{
      0%, 100% {{ opacity: 0.42; }}
      48% {{ opacity: 0.92; }}
    }}
    @keyframes dayBeamB {{
      0%, 100% {{ opacity: 0.50; }}
      54% {{ opacity: 0.95; }}
    }}
    @keyframes valleyMistDrift {{
      0%, 100% {{ transform: translateX(-34px); opacity: 0.48; }}
      50% {{ transform: translateX(42px); opacity: 0.88; }}
    }}
    @keyframes petalFallA {{
      0% {{ transform: translate(0px, 0px) rotate(-12deg) scale(0.8); opacity: 0; }}
      16% {{ opacity: 0.86; }}
      52% {{ transform: translate(42px, 16px) rotate(32deg) scale(1.0); opacity: 0.78; }}
      84% {{ transform: translate(78px, 34px) rotate(-18deg) scale(0.88); opacity: 0.42; }}
      100% {{ transform: translate(102px, 46px) rotate(14deg) scale(0.7); opacity: 0; }}
    }}
    @keyframes petalFallB {{
      0% {{ transform: translate(0px, 0px) rotate(15deg) scale(0.75); opacity: 0; }}
      18% {{ opacity: 0.82; }}
      54% {{ transform: translate(36px, 22px) rotate(-26deg) scale(0.98); opacity: 0.74; }}
      86% {{ transform: translate(68px, 40px) rotate(22deg) scale(0.84); opacity: 0.36; }}
      100% {{ transform: translate(92px, 54px) rotate(-10deg) scale(0.68); opacity: 0; }}
    }}
    @keyframes breezeWaveA {{
      0% {{ transform: translateX(-95px) scaleX(0.92); opacity: 0; }}
      24% {{ opacity: 0.88; }}
      74% {{ opacity: 0.74; }}
      100% {{ transform: translateX(130px) scaleX(1.08); opacity: 0; }}
    }}
    @keyframes breezeWaveB {{
      0% {{ transform: translateX(-85px) scaleX(0.94); opacity: 0; }}
      28% {{ opacity: 0.82; }}
      72% {{ opacity: 0.70; }}
      100% {{ transform: translateX(120px) scaleX(1.06); opacity: 0; }}
    }}
    .day-beam-a {{ animation: dayBeamA 19.3s ease-in-out infinite; }}
    .day-beam-b {{ animation: dayBeamB 27.1s ease-in-out infinite -9.4s; }}
    .valley-mist-a {{ animation: valleyMistDrift 43s ease-in-out infinite -7s; }}
    .valley-mist-b {{ animation: valleyMistDrift 53s ease-in-out infinite -26s; }}
    .petal-a {{ transform-box: fill-box; transform-origin: center; animation: petalFallA 15.7s ease-in-out infinite; }}
    .petal-b {{ transform-box: fill-box; transform-origin: center; animation: petalFallB 18.3s ease-in-out infinite; }}
    .breeze-a {{ transform-box: fill-box; transform-origin: center; animation: breezeWaveA 16.7s ease-in-out infinite; }}
    .breeze-b {{ transform-box: fill-box; transform-origin: center; animation: breezeWaveB 19.9s ease-in-out infinite; }}
    .pollen-a {{ transform-box: fill-box; transform-origin: center; animation: pollenDriftA 19.7s ease-in-out infinite; }}{pollen_b_cls}
{birds_css}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .cloud-1 {{ transform: translateX(180px); opacity: 0.50; }}
      .cloud-2 {{ transform: translateX(780px); opacity: 0.44; }}
      .day-beam-a, .day-beam-b {{ opacity: 0.56; }}
      .valley-mist-a, .valley-mist-b {{ opacity: 0.52; transform: none; }}
      .petal-a, .petal-b, .breeze-a, .breeze-b {{ opacity: 0; }}
      {pollen_rm_sel} {{ opacity: 0.45; }}{birds_rm}
    }}"""

        day_cloud_op = "0.45" if is_home else "0.38"
        mode_fx = f"""
    <!-- 2. Wispy Warm-Tinted Mountain Clouds Drifting Behind Orthanc (filter on static inner groups) -->
    <g id="day-clouds" mask="url(#behindOrthancMask)" opacity="{day_cloud_op}">
      <g class="cloud-1">
        <g filter="url(#dayCloud)">
          <ellipse cx="90" cy="96" rx="95" ry="15" fill="url(#dayCloudGrad)"/>
          <ellipse cx="165" cy="84" rx="135" ry="20" fill="url(#dayCloudGrad)"/>
          <ellipse cx="235" cy="76" rx="108" ry="18" fill="url(#dayCloudGrad)"/>
          <ellipse cx="295" cy="92" rx="115" ry="14" fill="url(#dayCloudGrad)"/>
          <ellipse cx="190" cy="100" rx="125" ry="12" fill="url(#dayCloudGrad)"/>
        </g>
      </g>
      <g class="cloud-2">
        <g filter="url(#dayCloud)">
          <ellipse cx="82" cy="150" rx="84" ry="12" fill="url(#dayCloudGrad)"/>
          <ellipse cx="150" cy="140" rx="122" ry="17" fill="url(#dayCloudGrad)"/>
          <ellipse cx="218" cy="134" rx="96" ry="15" fill="url(#dayCloudGrad)"/>
          <ellipse cx="272" cy="148" rx="92" ry="11" fill="url(#dayCloudGrad)"/>
          <ellipse cx="165" cy="154" rx="105" ry="11" fill="url(#dayCloudGrad)"/>
        </g>
      </g>
    </g>{birds_fx}

    <!-- 2c. Gentle Mountain Valley Mist Behind the Ring of Isengard (masked behind Orthanc) -->
    <g id="valley-mist" mask="url(#behindOrthancMask)" opacity="{"0.88" if is_home else "0.52"}" style="mix-blend-mode:screen">
      <ellipse cx="385" cy="316" rx="195" ry="26" fill="url(#valleyMistGrad)" class="valley-mist-a"/>
      <ellipse cx="945" cy="322" rx="185" ry="24" fill="url(#valleyMistGrad)" class="valley-mist-b"/>
    </g>

    <!-- 2d. Feathered Golden Afternoon Sunbeams Slanting Across the Valley -->
    <g id="day-sunbeams" mask="url(#daySunbeamMask)" opacity="{"0.84" if is_home else "0.48"}" style="mix-blend-mode:screen">
      <g transform="translate(210,-20) rotate(-26)">
        <rect x="0" y="0" width="210" height="720" fill="url(#daySunbeamCross)" class="day-beam-a"/>
      </g>
      <g transform="translate(470,-30) rotate(-24)">
        <rect x="0" y="0" width="240" height="740" fill="url(#daySunbeamCross)" class="day-beam-b"/>
      </g>
      <g transform="translate(820,-20) rotate(-22)">
        <rect x="0" y="0" width="190" height="680" fill="url(#daySunbeamCross)" class="day-beam-a" style="animation-delay:-6.2s"/>
      </g>
    </g>

    <!-- 2e. Sunlit Breeze Waves Across the Pre-War Gardens -->
    {build_day_garden_breeze(is_home)}

    <!-- 3. Sunlit Orchard Pollen Motes & Drifting Blossom Petals -->
    <g id="orchard-pollen">
      {build_orchard_pollen(is_home)}
    </g>
    {build_day_orchard_petals(is_home)}

    <!-- 4. Pale Garden Moths Fluttering Through the Pre-War Orchards -->
    <g id="garden-moths">
      {build_moths(is_home)}
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
{mode_defs}
  </defs>

  <style>
{mode_style}
  </style>

  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Isengard Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>
    {mode_fx}
  </g>

  {extra_fade}
</svg>
"""


def main() -> int:
    for src in (SRC_LIGHT, SRC_DARK):
        if not src.is_file():
            print(f"ERROR: Missing source matte painting: {src}", file=sys.stderr)
            return 1

    for theme in (THEME_LIGHT, THEME_DARK):
        if not check_wcag(theme):
            print(f"ERROR: WCAG contrast check failed for {theme['id']}!", file=sys.stderr)
            return 1

    THEMES_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in (THEME_LIGHT, THEME_DARK):
        theme_path = THEMES_DIR / f"{theme['id']}.json"
        theme_json = json.dumps(theme, indent=2) + "\n"
        theme_path.write_text(theme_json, encoding="utf-8")
        assert len(theme_json.encode("utf-8")) <= 64 * 1024
        print(f"Wrote {theme_path.relative_to(ROOT)} ({len(theme_json.encode('utf-8')):,} bytes)")

    b64_light = base64.b64encode(SRC_LIGHT.read_bytes()).decode("ascii")
    b64_dark = base64.b64encode(SRC_DARK.read_bytes()).decode("ascii")
    for b64_img, variant, surface, fname in [
        (b64_light, "light", "home", "isengard-light-home.svg"),
        (b64_light, "light", "chat", "isengard-light-chat.svg"),
        (b64_dark, "dark", "home", "isengard-dark-home.svg"),
        (b64_dark, "dark", "chat", "isengard-dark-chat.svg"),
    ]:
        svg = render_svg(b64_img, variant, surface)
        out_path = ASSETS_DIR / fname
        out_path.write_text(svg, encoding="utf-8")
        sz = out_path.stat().st_size
        assert sz <= SVG_BUDGET_BYTES, f"{fname} exceeds {SVG_BUDGET_BYTES} bytes: {sz}"
        assert "<!DOCTYPE" not in svg and "<script" not in svg.lower()
        assert "prefers-reduced-motion" in svg
        root = ET.fromstring(svg)
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        print(f"Wrote {out_path.relative_to(ROOT)} ({sz:,} bytes / {sz / 1024:.1f} KiB) - XML OK")

    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
