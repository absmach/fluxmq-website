#!/usr/bin/env python3
"""Illustrations for the FluxMQ website (inline SVG + HTML overlay chips).

Every illustration shares one visual language with the homepage hero:
rotated 3D tiles, a soft blue glow over a fading grid, thin wires and
small "packet" capsules travelling along them. Colours come from CSS
classes (`bx-*` in dist/styles.css) so each drawing follows the light/dark
theme, or stays dark inside a `.bx-dark` container.

Usage:  python3 scripts/illustrations.py <name>
Names:  cap-hero, cap-share, cap-storage, cap-cluster, sec-hero, sec-boundary, sec-atom,
        about-hero, about-merge
Paste the output into the page; overlay chips are positioned in % of the
illustration box, so the box must keep the SVG's aspect ratio.
"""

from __future__ import annotations

import math
import sys


# --------------------------------------------------------------------------- helpers
def pct(v: float, total: float) -> str:
    return f"{v / total * 100:.2f}%"


def defs(pid: str, w: int, h: int, fade_r: str = "60%") -> str:
    return f"""<defs>
  <pattern id="{pid}-grid" width="24" height="24" patternUnits="userSpaceOnUse"><path class="bx-grid" d="M24 0H0V24" fill="none"/></pattern>
  <radialGradient id="{pid}-fade" cx="50%" cy="50%" r="{fade_r}"><stop offset="0" stop-color="#fff"/><stop offset=".55" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
  <mask id="{pid}-mask"><rect width="{w}" height="{h}" fill="url(#{pid}-fade)"/></mask>
  <radialGradient id="{pid}-glow"><stop offset="0" class="bx-glow-a"/><stop offset="1" class="bx-glow-b"/></radialGradient>
  <linearGradient id="{pid}-tile" x1="0" y1="0" x2="1" y2="1"><stop offset=".2" class="bx-tile-a"/><stop offset="1" class="bx-tile-b"/></linearGradient>
  <linearGradient id="{pid}-plate" x1="0" y1="0" x2="1" y2="1"><stop offset="0" class="bx-plate-a"/><stop offset="1" class="bx-plate-b"/></linearGradient>
  <linearGradient id="{pid}-plate-hi" x1="0" y1="0" x2="1" y2="1"><stop offset="0" class="bx-plate-hi-a"/><stop offset="1" class="bx-plate-hi-b"/></linearGradient>
  <filter id="{pid}-shadow" x="-50%" y="-50%" width="200%" height="200%"><feDropShadow dx="0" dy="12" stdDeviation="12" class="bx-shadow"/></filter>
</defs>
<rect width="{w}" height="{h}" fill="url(#{pid}-grid)" mask="url(#{pid}-mask)"/>"""


def tile(pid: str, cx: float, cy: float, size: float, inner: str, extra: str = "") -> str:
    h = size / 2
    rx = size * 0.2
    return (f'<g transform="translate({cx} {cy})"{extra}>'
            f'<rect class="bx-tile-back" x="{-h}" y="{-h}" width="{size}" height="{size}" rx="{rx:.1f}" transform="translate({size * 0.08:.1f} {size * 0.1:.1f}) rotate(-9)"/>'
            f'<g transform="rotate(-9)"><rect class="bx-tile-front" x="{-h}" y="{-h}" width="{size}" height="{size}" rx="{rx:.1f}" fill="url(#{pid}-tile)" filter="url(#{pid}-shadow)"/>{inner}</g></g>')


def symbol(size: float) -> str:
    s = size
    return (f'<image class="logo-light" href="/assets/fluxmq-symbol.svg" x="{-s / 2}" y="{-s / 2}" width="{s}" height="{s}"/>'
            f'<image class="logo-dark" href="/assets/fluxmq-symbol-dark.svg" x="{-s / 2}" y="{-s / 2}" width="{s}" height="{s}"/>')


def packet(path: str, dur: float, begin: float = 0, reverse: bool = False, cls: str = "bx-packet", extra_anim: str = "") -> str:
    kp = ' keyPoints="1;0" keyTimes="0;1" calcMode="linear"' if reverse else ""
    # Before a delayed begin the rect would sit at the SVG origin: keep it hidden until then.
    hide = ' visibility="hidden"' if begin > 0 else ""
    show = f'<set attributeName="visibility" to="visible" begin="{begin}s"/>' if begin > 0 else ""
    return (f'<rect class="{cls}" x="-6.5" y="-2.5" width="13" height="5" rx="2.5"{hide}>'
            f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" rotate="auto" path="{path}"{kp}/>{show}{extra_anim}</rect>')


def chip(text: str, x: str, y: str, cls: str = "", anchor: str = "center") -> str:
    return f'<span class="bx-chip {cls}" data-anchor="{anchor}" style="left:{x};top:{y}">{text}</span>'


def label(text: str, x: str, y: str) -> str:
    return f'<span class="bx-node mono" style="left:{x};top:{y}">{text}</span>'


def svg_open(w: int, h: int, extra_cls: str = "") -> str:
    return f'<svg class="bx-svg motion-svg {extra_cls}" viewBox="0 0 {w} {h}" aria-hidden="true">'


# --------------------------------------------------------------------- capabilities
def cap_hero() -> str:
    """Many connections converging on one binary."""
    W, H = 560, 440
    cx, cy = 300, 220
    out = [svg_open(W, H), defs("ch", W, H, "62%")]
    out.append(f'<circle cx="{cx}" cy="{cy}" r="190" fill="url(#ch-glow)"/>')
    rings = [(120, 9, 0.0), (176, 13, 0.35), (232, 17, 0.1)]
    devices = []
    for r, n, off in rings:
        for i in range(n):
            a = (i + off) / n * 2 * math.pi
            devices.append((cx + r * math.cos(a), cy + r * math.sin(a) * 0.82, r))
    out.append('<g class="bx-spokes">' + "".join(
        f'<path d="M{x:.1f},{y:.1f} L{cx},{cy}"/>' for x, y, _ in devices) + "</g>")
    out.append('<g class="bx-devices">')
    for i, (x, y, r) in enumerate(devices):
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3.2 if r > 150 else 3.8}">'
                   f'<animate attributeName="opacity" values=".35;1;.35" dur="{2.6 + (i % 5) * 0.5:.1f}s" begin="{(i % 7) * 0.31:.2f}s" repeatCount="indefinite"/></circle>')
    out.append("</g>")
    out.append('<g class="bx-packets">')
    for i, (x, y, _) in enumerate(devices[::3]):
        out.append(packet(f"M{x:.1f},{y:.1f} L{cx},{cy}", 2.4 + (i % 4) * 0.35, (i * 0.37) % 2.4))
    out.append("</g>")
    out.append(tile("ch", cx, cy, 122, symbol(54)))
    out.append("</svg>")
    html = ["\n".join(out)]
    html.append(chip("MQTT · AMQP · CoAP · HTTP · WebSocket", "50%", "6%"))
    html.append(chip("<b>1</b> static Go binary", pct(cx, W), pct(cy + 96, H), "bx-chip-strong"))
    return "\n".join(html)


def cap_share() -> str:
    """$share group: each message goes to exactly one worker, in turn."""
    W, H = 600, 340
    pub = (300, 78)
    workers = [(140, 248), (300, 248), (460, 248)]
    dur = 4.8
    out = [svg_open(W, H), defs("cs", W, H)]
    out.append(f'<circle cx="300" cy="180" r="170" fill="url(#cs-glow)"/>')
    paths = [f"M{pub[0]},{pub[1]} C{pub[0]},{pub[1] + 90} {x},{y - 110} {x},{y}" for x, y in workers]
    out.append('<g class="bx-wire">' + "".join(f'<path d="{d}"/>' for d in paths) + "</g>")
    out.append('<g class="bx-packets">')
    for i, d in enumerate(paths):
        start, end = i * 1.6, i * 1.6 + 1.1
        k0, k1 = start / dur, end / dur
        out.append(f'<rect class="bx-packet" x="-6.5" y="-2.5" width="13" height="5" rx="2.5" opacity="0">'
                   f'<animateMotion dur="{dur}s" repeatCount="indefinite" rotate="auto" calcMode="linear" path="{d}" keyPoints="0;0;1;1" keyTimes="0;{k0:.3f};{k1:.3f};1"/>'
                   f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="0;0;1;1;0;0" keyTimes="0;{k0:.3f};{k0 + 0.01:.3f};{k1 - 0.01:.3f};{k1:.3f};1"/></rect>')
    out.append("</g>")
    for i, (x, y) in enumerate(workers):
        k1 = (i * 1.6 + 1.1) / dur
        out.append(f'<circle class="bx-ring-on" cx="{x}" cy="{y}" r="40" opacity="0">'
                   f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="0;0;.9;0;0" keyTimes="0;{k1 - 0.005:.3f};{k1:.3f};{k1 + 0.12:.3f};1"/>'
                   f'<animate attributeName="r" dur="{dur}s" repeatCount="indefinite" values="38;38;38;56;56" keyTimes="0;{k1 - 0.005:.3f};{k1:.3f};{k1 + 0.12:.3f};1"/></circle>')
    sensor = ('<g class="bx-glyph"><circle cx="0" cy="4" r="4"/><path d="M-9,-3 A12,12 0 0 1 9,-3"/><path d="M-15,-9 A20,20 0 0 1 15,-9"/></g>')
    worker = ('<g class="bx-glyph"><rect x="-12" y="-12" width="24" height="24" rx="5"/><path d="M-5,0 H5 M0,-5 V5"/></g>')
    out.append(tile("cs", *pub, 64, sensor))
    for x, y in workers:
        out.append(tile("cs", x, y, 58, worker))
    out.append("</svg>")
    html = ["\n".join(out)]
    html.append(chip("PUBLISH sensors/zone-1/temp", pct(pub[0] + 54, W), pct(pub[1], H), "bx-ring-label", "left"))
    html.append(chip("$share/workers/sensors/#", "50%", pct(166, H), "bx-ring-label bx-chip-accent"))
    for i, (x, y) in enumerate(workers):
        html.append(label(f"worker-{i + 1}", pct(x, W), pct(y + 52, H)))
    return "\n".join(html)


def iso_plate(pid: str, cx: float, cy: float, w: float, h: float, t: float, hi: bool = False) -> str:
    top = f"{cx},{cy - h} {cx + w},{cy} {cx},{cy + h} {cx - w},{cy}"
    left = f"{cx - w},{cy} {cx},{cy + h} {cx},{cy + h + t} {cx - w},{cy + t}"
    right = f"{cx + w},{cy} {cx},{cy + h} {cx},{cy + h + t} {cx + w},{cy + t}"
    fill = f"url(#{pid}-plate-hi)" if hi else f"url(#{pid}-plate)"
    return (f'<polygon class="bx-plate-side" points="{left}"/><polygon class="bx-plate-side bx-plate-side-r" points="{right}"/>'
            f'<polygon class="bx-plate-top{" is-hi" if hi else ""}" points="{top}" fill="{fill}"/>')


def on_plate(cx: float, cy: float, w: float, h: float, inner: str) -> str:
    # maps a 100x100 square onto the rhombus top face (top vertex = origin)
    a, b, c, d = w / 100, h / 100, -w / 100, h / 100
    return f'<g transform="matrix({a:.3f} {b:.3f} {c:.3f} {d:.3f} {cx} {cy - h})">{inner}</g>'


def cap_storage() -> str:
    """Three isometric layers: broker state, queue logs, consensus."""
    W, H = 520, 470
    cx = 260
    w, h, t = 186, 93, 12
    ys = [112, 236, 360]
    out = [svg_open(W, H), defs("cg", W, H, "70%")]
    out.append(f'<circle cx="{cx}" cy="240" r="210" fill="url(#cg-glow)"/>')
    # spine between layers
    out.append(f'<g class="bx-wire">' + "".join(
        f'<path d="M{cx},{ys[i] + h + t} V{ys[i + 1] - h}" stroke-dasharray="3 5"/>' for i in range(2)) + "</g>")
    for i in range(2):
        out.append(packet(f"M{cx},{ys[i] + h + t} V{ys[i + 1] - h}", 1.6, i * 0.8))
    # layer 3 (bottom) first so upper plates overlap it
    for idx in (2, 1, 0):
        y = ys[idx]
        out.append(iso_plate("cg", cx, y, w, h, t, hi=(idx == 1)))
        if idx == 0:  # key-value rows
            rows = "".join(
                f'<rect class="bx-plate-ink" x="{18 + j * 4}" y="{22 + j * 20}" width="{w_}" height="9" rx="4.5"/>'
                for j, w_ in enumerate((52, 64, 40)))
            rows += '<rect class="bx-plate-ink is-on" x="26" y="62" width="40" height="9" rx="4.5"><animate attributeName="opacity" values=".25;1;.25" dur="2.4s" repeatCount="indefinite"/></rect>'
            out.append(on_plate(cx, y, w, h, rows))
        elif idx == 1:  # append-only log segments
            cells = "".join(f'<rect class="bx-plate-cell" x="{12 + k * 15}" y="{40}" width="12" height="20" rx="3"/>' for k in range(5))
            cells += ('<rect class="bx-plate-cell is-on" x="87" y="40" width="12" height="20" rx="3" opacity="0">'
                      '<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;.3;.45;.85;1" dur="3s" repeatCount="indefinite"/></rect>')
            out.append(on_plate(cx, y, w, h, cells))
        else:  # consensus: three nodes, one leader
            nodes = [(30, 30), (70, 30), (50, 72)]
            ink = "".join(f'<path class="bx-plate-link" d="M{a[0]},{a[1]} L{b[0]},{b[1]}"/>' for a, b in
                          ((nodes[0], nodes[1]), (nodes[1], nodes[2]), (nodes[2], nodes[0])))
            ink += "".join(f'<circle class="bx-plate-node{" is-on" if k == 0 else ""}" cx="{x}" cy="{y_}" r="8"/>' for k, (x, y_) in enumerate(nodes))
            out.append(on_plate(cx, y, w, h, ink))
    out.append("</svg>")
    html = ["\n".join(out)]
    names = ["Broker state", "Queue logs", "Consensus"]
    for name, y in zip(names, ys):
        html.append(chip(name, pct(cx + w - 8, W), pct(y - h + 34, H), "bx-ring-label", "left"))
    return "\n".join(html)


def cap_cluster() -> str:
    """Three nodes; every 6 s the leader fails and the next node takes over."""
    W, H = 1100, 400
    xs, y, size = [250, 550, 850], 205, 116
    dur = 18.0
    out = [svg_open(W, H), defs("cc", W, H, "65%")]
    mesh = [f"M{xs[0]},{y} Q400,{y - 70} {xs[1]},{y}", f"M{xs[1]},{y} Q700,{y - 70} {xs[2]},{y}",
            f"M{xs[0]},{y} Q550,{y + 190} {xs[2]},{y}"]
    out.append('<g class="bx-wire">' + "".join(f'<path d="{d}"/>' for d in mesh) + "</g>")
    out.append('<g class="bx-packets">' + "".join(
        packet(d, 2.8, b, rev) for d, b, rev in
        ((mesh[0], 0, False), (mesh[1], 0.7, False), (mesh[2], 1.3, True), (mesh[0], 1.6, True), (mesh[1], 2.2, True), (mesh[2], 0.2, False))) + "</g>")
    # leader halo + chip travel 0 -> 1 -> 2 -> 0
    def kt(*ts):
        return ";".join(f"{t_ / dur:.4f}" for t_ in ts)
    halo_vals = f"{xs[0]} {y};{xs[0]} {y};{xs[1]} {y};{xs[1]} {y};{xs[2]} {y};{xs[2]} {y};{xs[0]} {y};{xs[0]} {y}"
    halo_kt = kt(0, 4.2, 4.9, 10.2, 10.9, 16.2, 16.9, 18)
    out.append(f'<g><circle r="150" fill="url(#cc-glow)"/>'
               f'<g class="bx-leader-tag" transform="translate(0 {-size / 2 - 34})"><rect x="-46" y="-15" width="92" height="30" rx="7"/>'
               f'<circle class="bx-ok" cx="-28" cy="0" r="4"/><text x="6" y="5" text-anchor="middle">Leader</text></g>'
               f'<animateTransform attributeName="transform" type="translate" dur="{dur}s" repeatCount="indefinite" calcMode="spline" '
               f'keySplines="{";".join(["0 0 1 1", ".6 0 .2 1"] * 3 + ["0 0 1 1"])}" values="{halo_vals}" keyTimes="{halo_kt}"/></g>')
    for i, x in enumerate(xs):
        down_at = 3.5 + i * 6
        k = [0, down_at, down_at + 0.3, down_at + 2.0, down_at + 2.4, dur]
        op = f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="1;1;.35;.35;1;1" keyTimes="{kt(*k)}"/>'
        out.append(f'<g>{op}' + tile("cc", x, y, size, symbol(50)) + "</g>")
        out.append(f'<g class="bx-down-tag" transform="translate({x} {y - size / 2 - 34})" opacity="0">'
                   f'<rect x="-40" y="-15" width="80" height="30" rx="7"/><text x="0" y="5" text-anchor="middle">Down</text>'
                   f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="0;0;1;1;0;0" keyTimes="{kt(*k)}"/></g>')
        out.append(f'<text class="bx-svg-label" x="{x}" y="{y + size / 2 + 40}" text-anchor="middle">fluxmq-{i}</text>')
    out.append("</svg>")
    return "\n".join(out)


# ------------------------------------------------------------------------- security
def shot(path: str, dur: float, t0: float, t1: float, cls: str = "bx-packet") -> str:
    """A packet that travels `path` once per cycle, between t0 and t1 seconds."""
    k0, k1 = t0 / dur, t1 / dur
    return (f'<rect class="{cls}" x="-6.5" y="-2.5" width="13" height="5" rx="2.5" opacity="0">'
            f'<animateMotion dur="{dur}s" repeatCount="indefinite" rotate="auto" calcMode="linear" path="{path}" '
            f'keyPoints="0;0;1;1" keyTimes="0;{k0:.4f};{k1:.4f};1"/>'
            f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="0;0;1;1;0;0" '
            f'keyTimes="0;{k0:.4f};{k0 + 0.008:.4f};{k1 - 0.004:.4f};{k1:.4f};1"/></rect>')


def flash(shape: str, dur: float, t: float, cls: str = "bx-ring-on", hold: float = 0.1) -> str:
    """`shape` is an element name + attributes, e.g. 'ellipse cx=.. rx=..'; it blinks at t."""
    k = t / dur
    return (f'<{shape} class="{cls}" opacity="0"><animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" '
            f'values="0;0;1;0;0" keyTimes="0;{max(k - 0.006, 0):.4f};{k:.4f};{min(k + hold, 0.999):.4f};1"/></{shape.split()[0]}>')


def gate(x: float, y: float, ry: float = 66, rx: float = 18) -> str:
    return (f'<ellipse class="bx-gate-back" cx="{x + 8}" cy="{y + 3}" rx="{rx}" ry="{ry}"/>'
            f'<ellipse class="bx-gate" cx="{x}" cy="{y}" rx="{rx}" ry="{ry}"/>')


def deny_text(x: float, y: float, dur: float, t: float, anchor: str = "end") -> str:
    k = t / dur
    return (f'<text class="bx-deny" x="{x}" y="{y}" text-anchor="{anchor}" opacity="0">✕ denied'
            f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="0;0;1;1;0;0" '
            f'keyTimes="0;{k:.4f};{k + 0.01:.4f};{k + 0.16:.4f};{k + 0.2:.4f};1"/></text>')


def sec_hero() -> str:
    """Three gates in a row; traffic crosses TLS, auth and rate limits before it routes."""
    W, H = 600, 440
    lane, mx = 240, 140
    gates = [(230, "TLS · mTLS"), (330, "Auth · ACLs"), (430, "Rate limits")]
    tx, size = 528, 108
    dur, v = 6.4, 205.0
    out = [svg_open(W, H), defs("sh", W, H, "64%")]
    out.append(f'<ellipse cx="380" cy="{lane}" rx="260" ry="200" fill="url(#sh-glow)"/>')
    srcs = [(34, 104), (30, 172), (36, lane), (30, 308), (34, 376)]
    out.append('<g class="bx-spokes">' + "".join(f'<path d="M{x},{y} L{mx},{lane}"/>' for x, y in srcs) + "</g>")
    out.append(f'<g class="bx-wire"><path d="M{mx},{lane} H{tx}"/></g>')
    for gx, _ in gates:
        out.append(gate(gx, lane))
    out.append('<g class="bx-devices">' + "".join(
        f'<circle cx="{x}" cy="{y}" r="4.2"><animate attributeName="opacity" values=".4;1;.4" dur="{2.4 + i * 0.4:.1f}s" repeatCount="indefinite"/></circle>'
        for i, (x, y) in enumerate(srcs)) + "</g>")
    end = tx - size / 2 - 6

    def run(src, t0, stop_x=None, cls="bx-packet"):
        sx, sy = src
        leg1 = math.hypot(mx - sx, lane - sy)
        x_end = stop_x if stop_x is not None else end
        total = leg1 + (x_end - mx)
        t1 = t0 + total / v
        at = lambda gx: t0 + (leg1 + gx - mx) / v  # noqa: E731
        return shot(f"M{sx},{sy} L{mx},{lane} H{x_end}", dur, t0, t1, cls), t1, at

    p1, e1, at1 = run(srcs[0], 0.0)
    p2, e2, _ = run(srcs[4], 2.3, stop_x=gates[1][0] - 22, cls="bx-packet bx-packet-deny")
    p3, e3, at3 = run(srcs[2], 3.9)
    for gx, _ in gates:
        for at in (at1, at3):
            out.append(flash(f'ellipse cx="{gx}" cy="{lane}" rx="18" ry="66"', dur, at(gx)))
    out.append(flash(f'ellipse cx="{gates[1][0]}" cy="{lane}" rx="18" ry="66"', dur, e2, "bx-ring-deny", 0.14))
    out.append(deny_text(gates[1][0], lane - 78, dur, e2, "middle"))
    out += [p1, p2, p3]
    for e in (e1, e3):
        k = e / dur
        out.append(f'<circle class="bx-ring-on" cx="{tx}" cy="{lane}" r="60" opacity="0">'
                   f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" values="0;0;.9;0;0" keyTimes="0;{k - 0.005:.4f};{k:.4f};{k + 0.12:.4f};1"/>'
                   f'<animate attributeName="r" dur="{dur}s" repeatCount="indefinite" values="58;58;58;82;82" keyTimes="0;{k - 0.005:.4f};{k:.4f};{k + 0.12:.4f};1"/></circle>')
    out.append(tile("sh", tx, lane, size, symbol(48)))
    out.append("</svg>")
    html = ["\n".join(out)]
    for i, (gx, text) in enumerate(gates):  # alternate above/below so the labels never collide
        gy = lane - 66 - 24 if i % 2 == 0 else lane + 66 + 24
        html.append(chip(text, pct(gx, W), pct(gy, H), "bx-ring-label"))
    html.append(chip("Identity-stamped", pct(tx, W), pct(lane + size / 2 + 40, H), "bx-chip-accent bx-wide-only"))
    return "\n".join(html)


def sec_boundary() -> str:
    """Untrusted devices and first-party services reach the broker through separate gates."""
    W, H = 1100, 420
    cy = 214
    tx, size = 550, 118
    gl, gr = 418, 682
    dur, v = 7.0, 230.0
    out = [svg_open(W, H), defs("sb", W, H, "70%")]
    out.append(f'<ellipse cx="{tx}" cy="{cy}" rx="300" ry="190" fill="url(#sb-glow)"/>')
    out.append('<rect class="bx-zone" x="36" y="54" width="300" height="320" rx="26"/>')
    out.append('<rect class="bx-zone bx-zone-trusted" x="764" y="54" width="300" height="320" rx="26"/>')
    devs = [(96, 128), (176, 104), (262, 136), (120, 214), (214, 196), (276, 262), (104, 300), (196, 314)]
    svcs = [(912, 132), (912, 214), (912, 296)]
    out.append('<g class="bx-spokes">' + "".join(f'<path d="M{x},{y} L{gl},{cy}"/>' for x, y in devs)
               + "".join(f'<path d="M{x},{y} L{gr},{cy}"/>' for x, y in svcs) + "</g>")
    out.append(f'<g class="bx-wire"><path d="M{gl},{cy} H{gr}"/></g>')
    out.append(gate(gl, cy, 70))
    out.append(gate(gr, cy, 70))
    out.append('<g class="bx-devices">' + "".join(
        f'<circle cx="{x}" cy="{y}" r="4.6"><animate attributeName="opacity" values=".4;1;.4" dur="{2.2 + i * 0.35:.2f}s" repeatCount="indefinite"/></circle>'
        for i, (x, y) in enumerate(devs)) + "</g>")
    stop_l, stop_r = tx - size / 2 - 6, tx + size / 2 + 6

    def run(src, gx, stop, t0, cls="bx-packet"):
        sx, sy = src
        leg1 = math.hypot(gx - sx, cy - sy)
        t_gate = t0 + leg1 / v
        t1 = t_gate + abs(stop - gx) / v
        return shot(f"M{sx},{sy} L{gx},{cy} H{stop}", dur, t0, t1, cls), t_gate, t1

    packets, arrivals = [], []
    for src, t0 in ((devs[1], 0.0), (devs[4], 2.6), (devs[6], 4.4)):
        pk, tg, t1 = run(src, gl, stop_l, t0)
        packets.append(pk)
        arrivals.append(t1)
        out.append(flash(f'ellipse cx="{gl}" cy="{cy}" rx="18" ry="70"', dur, tg))
    for src, t0 in ((svcs[0], 1.2), (svcs[2], 3.8), (svcs[1], 5.6)):
        pk, tg, t1 = run(src, gr, stop_r, t0)
        packets.append(pk)
        arrivals.append(t1)
        out.append(flash(f'ellipse cx="{gr}" cy="{cy}" rx="18" ry="70"', dur, tg))
    # a device trying its luck: rejected at the untrusted gate
    dx, dy = devs[3]
    t0, stop = 1.5, gl - 22
    t1 = t0 + math.hypot(stop - dx, cy - dy) / v
    packets.append(shot(f"M{dx},{dy} L{stop},{cy}", dur, t0, t1, "bx-packet bx-packet-deny"))
    out.append(flash(f'ellipse cx="{gl}" cy="{cy}" rx="18" ry="70"', dur, t1, "bx-ring-deny", 0.14))
    out.append(deny_text(gl - 28, cy - 84, dur, t1))
    out += packets
    for i, (x, y) in enumerate(svcs):
        out.append(tile("sb", x, y, 54, '<g class="bx-glyph"><rect x="-11" y="-9" width="22" height="7" rx="2"/><rect x="-11" y="2" width="22" height="7" rx="2"/></g>'))
    out.append(tile("sb", tx, cy, size, symbol(52)))
    out.append("</svg>")
    html = ["\n".join(out)]
    html.append(chip("<b>Untrusted</b><span class=\"bx-wide-only\"> · remote clients &amp; devices</span>", pct(36, W), pct(54, H), "bx-zone-label", "left"))
    html.append(chip("<b>Trusted</b><span class=\"bx-wide-only\"> · first-party services</span>", pct(764, W), pct(54, H), "bx-zone-label", "left"))
    html.append(chip("auth.external + hooks", pct(gl, W), pct(cy + 70 + 28, H), "bx-ring-label"))
    html.append(chip("SPIFFE mTLS · local principals", pct(gr, W), pct(cy + 70 + 28, H), "bx-ring-label bx-chip-accent"))
    return "\n".join(html)


def sec_atom() -> str:
    """FluxMQ asks Atom; Atom answers. Request on top, decision below."""
    W, H = 560, 280
    a, b, y = (140, 128), (420, 128), 128
    dur = 4.0
    out = [svg_open(W, H), defs("sa", W, H, "70%")]
    out.append(f'<ellipse cx="280" cy="{y}" rx="250" ry="140" fill="url(#sa-glow)"/>')
    up = f"M{a[0] + 52},{y - 14} C230,{y - 70} 330,{y - 70} {b[0] - 52},{y - 14}"
    down = f"M{b[0] - 52},{y + 14} C330,{y + 70} 230,{y + 70} {a[0] + 52},{y + 14}"
    out.append(f'<g class="bx-wire"><path d="{up}"/><path d="{down}"/></g>')
    out.append(shot(up, dur, 0.0, 1.3))
    out.append(shot(down, dur, 2.0, 3.3))
    out.append(flash(f'circle cx="{b[0]}" cy="{y}" r="56"', dur, 1.3))
    out.append(flash(f'circle cx="{a[0]}" cy="{y}" r="56"', dur, 3.3))
    atom = ('<g class="bx-glyph"><path d="M-20,0 A20,8 0 1 0 20,0 A20,8 0 1 0 -20,0"/>'
            '<path d="M-20,0 A20,8 0 1 0 20,0 A20,8 0 1 0 -20,0" transform="rotate(60)"/>'
            '<path d="M-20,0 A20,8 0 1 0 20,0 A20,8 0 1 0 -20,0" transform="rotate(-60)"/>'
            '<circle cx="0" cy="0" r="3.6"/></g>')
    out.append(tile("sa", *a, 92, symbol(42)))
    out.append(tile("sa", *b, 92, atom))
    out.append("</svg>")
    html = ["\n".join(out)]
    html.append(chip("auth.external · gRPC", "50%", pct(y - 58, H), "bx-ring-label bx-chip-accent"))
    html.append(chip("allow · deny", "50%", pct(y + 60, H), "bx-ring-label"))
    html.append(label("FluxMQ", pct(a[0], W), pct(y + 82, H)))
    html.append(label("Atom IAM &amp; PKI", pct(b[0], W), pct(y + 82, H)))
    return "\n".join(html)


# ---------------------------------------------------------------------------- about
GLYPH_SENSOR = '<g class="bx-glyph"><circle cx="0" cy="4" r="4"/><path d="M-9,-3 A12,12 0 0 1 9,-3"/><path d="M-15,-9 A20,20 0 0 1 15,-9"/></g>'
GLYPH_SERVER = '<g class="bx-glyph"><rect x="-12" y="-10" width="24" height="8" rx="2"/><rect x="-12" y="2" width="24" height="8" rx="2"/></g>'
GLYPH_CHART = '<g class="bx-glyph"><rect x="-13" y="-11" width="26" height="22" rx="4"/><path d="M-8,5 L-3,-1 L2,3 L8,-5"/></g>'
GLYPH_APP = '<g class="bx-glyph"><rect x="-9" y="-13" width="18" height="26" rx="4"/><path d="M-3,8 H3"/></g>'


def _toward(a, b, d):
    """Point `d` units from a towards b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy)
    return (a[0] + dx / n * d, a[1] + dy / n * d)


def about_hero() -> str:
    """Devices, services, dashboards and apps all meet in one broker."""
    W, H = 600, 440
    c, size = (300, 220), 112
    groups = [((104, 104), GLYPH_SENSOR, "Devices<span class=\"bx-wide-only\"> · MQTT, CoAP</span>", -60),
              ((496, 104), GLYPH_CHART, "Dashboards<span class=\"bx-wide-only\"> · WebSocket</span>", -60),
              ((104, 336), GLYPH_SERVER, "Services<span class=\"bx-wide-only\"> · AMQP</span>", 60),
              ((496, 336), GLYPH_APP, "Apps<span class=\"bx-wide-only\"> · HTTP</span>", 60)]
    dur, v = 6.0, 230.0
    out = [svg_open(W, H), defs("ah", W, H, "64%")]
    out.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="200" fill="url(#ah-glow)"/>')
    out.append('<g class="bx-wire">' + "".join(
        f'<path d="M{p[0]},{p[1]} L{c[0]},{c[1]}"/>' for p, *_ in groups) + "</g>")
    routes = [(0, 1, 0.0), (3, 2, 1.5), (0, 2, 3.0), (2, 1, 4.4)]
    for a_i, b_i, t0 in routes:
        a, b = groups[a_i][0], groups[b_i][0]
        s0, s1 = _toward(a, c, 40), _toward(b, c, 40)
        leg = math.hypot(c[0] - s0[0], c[1] - s0[1])
        t_mid, t1 = t0 + leg / v, t0 + 2 * leg / v
        out.append(shot(f"M{s0[0]:.1f},{s0[1]:.1f} L{c[0]},{c[1]} L{s1[0]:.1f},{s1[1]:.1f}", dur, t0, t1))
        out.append(flash(f'circle cx="{c[0]}" cy="{c[1]}" r="66"', dur, t_mid))
        out.append(flash(f'circle cx="{b[0]}" cy="{b[1]}" r="42"', dur, t1))
    for p, glyph, *_ in groups:
        out.append(tile("ah", *p, 64, glyph))
    out.append(tile("ah", *c, size, symbol(50)))
    out.append("</svg>")
    html = ["\n".join(out)]
    for p, _, text, dy in groups:
        html.append(chip(text, pct(p[0], W), pct(p[1] + dy, H), "bx-ring-label"))
    return "\n".join(html)


def about_merge() -> str:
    """Before: three systems held together by bridges. After: one broker."""
    W, H = 520, 470
    out = [svg_open(W, H), defs("am", W, H, "75%")]
    out.append('<rect class="bx-zone" x="24" y="34" width="472" height="186" rx="24"/>')
    xs, y, size = [116, 260, 404], 130, 58
    bridges = [f"M{xs[0] + 34},{y - 6} C{xs[0] + 70},{y - 52} {xs[1] - 70},{y + 40} {xs[1] - 34},{y - 6}",
               f"M{xs[1] + 34},{y - 6} C{xs[1] + 70},{y - 52} {xs[2] - 70},{y + 40} {xs[2] - 34},{y - 6}"]
    out.append('<g class="bx-wire bx-glue">' + "".join(f'<path d="{d}"/>' for d in bridges) + "</g>")
    out.append('<g class="bx-muted">')
    for d, b in zip(bridges, (0, 1.1)):
        out.append(packet(d, 2.6, b))
    for x, g in zip(xs, (GLYPH_SENSOR, GLYPH_SERVER, GLYPH_APP)):
        out.append(tile("am", x, y, size, g))
    out.append("</g>")
    # arrow down
    out.append('<g class="bx-wire bx-arrow"><path d="M260,236 V286"/><path d="M250,276 L260,288 L270,276"/></g>')
    # after: one broker, protocol streams flowing in
    c, big = (260, 372), 100
    out.append(f'<circle cx="{c[0]}" cy="{c[1]}" r="150" fill="url(#am-glow)"/>')
    srcs = [(64, 330), (64, 414), (456, 330), (456, 414)]
    out.append('<g class="bx-spokes">' + "".join(f'<path d="M{x},{yy} L{c[0]},{c[1]}"/>' for x, yy in srcs) + "</g>")
    out.append('<g class="bx-devices">' + "".join(f'<circle cx="{x}" cy="{yy}" r="4"/>' for x, yy in srcs) + "</g>")
    out.append('<g class="bx-packets">' + "".join(
        packet(f"M{x},{yy} L{_toward(c, (x, yy), 62)[0]:.1f},{_toward(c, (x, yy), 62)[1]:.1f}", 1.9, i * 0.45)
        for i, (x, yy) in enumerate(srcs)) + "</g>")
    out.append(tile("am", *c, big, symbol(46)))
    out.append("</svg>")
    html = ["\n".join(out)]
    html.append(chip("<b>Before</b><span class=\"bx-wide-only\"> · 3 systems + glue code</span>", pct(24, W), pct(34, H), "bx-zone-label", "left"))
    for x, name in zip(xs, ("MQTT broker", "AMQP queue", "Adapters")):
        html.append(label(name, pct(x, W), pct(y + 52, H)))
    html.append(chip("<b>After</b> · one Go binary", pct(c[0], W), pct(c[1] + big / 2 + 24, H), "bx-chip-accent"))
    return "\n".join(html)



GENERATORS = {
    "cap-hero": cap_hero,
    "cap-share": cap_share,
    "cap-storage": cap_storage,
    "cap-cluster": cap_cluster,
    "sec-hero": sec_hero,
    "sec-boundary": sec_boundary,
    "sec-atom": sec_atom,
    "about-hero": about_hero,
    "about-merge": about_merge,
}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in GENERATORS:
        sys.exit(f"usage: {sys.argv[0]} {{{','.join(GENERATORS)}}}")
    print(GENERATORS[sys.argv[1]]())
