#!/usr/bin/env python3
"""Generate a wired schematic (ebus-c6-iso-wired.kicad_sch).

Same parts and nets as gen_sch.py (that file stays the master netlist), but:
  * power nets use power symbols (GND, +3V3, VBUS, GND_ISO, +3V3_ISO)
  * every other net is drawn as wires, laid out by a small grid router
The result is checked against the label version by tools/compare_nets.py.
"""
import os, sys, heapq, math
sys.path.insert(0, os.path.dirname(__file__))
_src = open(os.path.join(os.path.dirname(__file__), 'gen_sch.py')).read()
exec(_src[:_src.index('# ---------------------------------------------------------------- emit ---')])

OUT = os.path.join(os.path.dirname(__file__), '..', 'kicad', 'ebus-c6-iso-wired.kicad_sch')
G = 1.27
ROOT = str(uuid.uuid5(uuid.NAMESPACE_URL, 'ebus-c6-iso-wired-root'))
def eff(hide=False, justify=None):
    e = [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]]]
    if justify: e.append([Sym('justify')] + [Sym(j) for j in justify])
    if hide: e.append([Sym('hide'), Sym('yes')])
    return e
def prop(k, v, x, y, hide=False):
    return [Sym('property'), k, v, [Sym('at'), x, y, 0], eff(hide)]

# ------------------------------------------------------------- placement ---
# (ref, unit) -> (x, y, rotation, mirror_y)
PLACE = {
    ('J2', 1): (38.1, 101.6, 0, False),
    ('F1', 1): (66.04, 86.36, 90, False),
    ('R10', 1): (63.5, 140.97, 0, False),
    ('R11', 1): (73.66, 140.97, 0, False),
    ('D10', 1): (96.52, 104.14, 0, False),
    ('U3', 1): (83.82, 63.5, 0, False),
    ('C1', 1): (104.14, 63.5, 0, False),
    ('C2', 1): (114.3, 63.5, 0, False),
    ('C3', 1): (124.46, 63.5, 0, False),
    ('C4', 1): (134.62, 63.5, 0, False),
    ('U2', 1): (139.7, 139.7, 0, True),
    ('R12', 1): (170.18, 106.68, 0, False),
    ('C5', 1): (177.8, 125.73, 0, False),
    ('SW2', 1): (187.96, 125.73, 270, False),
    ('R13', 1): (170.18, 154.94, 0, False),
    ('SW1', 1): (180.34, 166.37, 270, False),
    ('R14', 1): (162.56, 142.24, 0, False),
    ('U5', 1): (127.0, 220.98, 0, False),
    ('C14', 1): (104.14, 220.98, 0, False),
    ('D11', 1): (157.48, 220.98, 0, False),
    ('C15', 1): (175.26, 220.98, 0, False),
    ('R15', 1): (185.42, 210.82, 0, False),
    ('D12', 1): (185.42, 233.68, 270, False),
    ('R18', 1): (200.66, 210.82, 0, False),
    ('D13', 1): (200.66, 233.68, 90, False),
    ('U4', 1): (215.9, 129.54, 0, False),
    ('C13', 1): (193.04, 81.28, 0, False),
    ('C6', 1): (200.66, 81.28, 0, False),
    ('C7', 1): (208.28, 81.28, 0, False),
    ('C8', 1): (231.14, 81.28, 0, False),
    ('C9', 1): (241.3, 81.28, 0, False),
    ('R16', 1): (241.3, 125.73, 0, False),
    ('R17', 1): (241.3, 143.51, 0, False),
    ('U1', 1): (289.56, 121.92, 0, False),
    ('R1', 1): (264.16, 99.06, 0, False),
    ('R2', 1): (264.16, 134.62, 0, False),
    ('C10', 1): (271.78, 134.62, 0, False),
    ('D6', 1): (256.54, 116.84, 90, False),
    ('R6', 1): (289.56, 109.22, 270, False),
    ('R5', 1): (304.8, 109.22, 0, False),
    ('R3', 1): (276.86, 157.48, 0, False),
    ('R4', 1): (276.86, 175.26, 0, False),
    ('C11', 1): (266.7, 175.26, 0, False),
    ('U1', 2): (289.56, 157.48, 0, False),
    ('R7', 1): (304.8, 146.05, 0, False),
    ('R8', 1): (312.42, 170.18, 0, False),
    ('Q1', 1): (322.58, 157.48, 0, False),
    ('Z1', 1): (325.12, 140.97, 270, False),
    ('U1', 3): (345.44, 193.04, 0, False),
    ('C12', 1): (355.6, 193.04, 0, False),
    ('J1', 1): (398.78, 81.28, 0, False),
    ('D1', 1): (379.73, 87.63, 90, False),
    ('D2', 1): (355.6, 71.12, 0, False),
    ('D3', 1): (355.6, 81.28, 0, False),
    ('D4', 1): (355.6, 93.98, 180, False),
    ('D5', 1): (355.6, 104.14, 180, False),
}
POWER_SYM = {'GND': ('power:GND', 270), 'GND_ISO': ('power:GNDA', 270), '+3V3': ('power:+3V3', 90),
             '+3V3_ISO': ('power:+3.3VA', 90), 'VBUS': ('power:VBUS', 90)}
FLAGGED = [('VBUS', 50.8, 182.88), ('GND', 63.5, 182.88), ('+3V3_ISO', 76.2, 182.88), ('GND_ISO', 88.9, 182.88)]
# longer stubs where power pins sit 2.54 mm apart
STUB = {('U4', '9'): 12.7, ('U4', '1'): 5.08, ('U4', '12'): 5.08, ('U4', '20'): 12.7,
        ('U4', '2'): 2.54, ('U4', '11'): 7.62, ('J2', 'SH'): 2.54}

# --------------------------------------------------------------- geometry ---
def xf(px, py, x, y, rot, mir):
    """library point -> sheet point (KiCad: mirror, then rotate CCW, y down)"""
    if mir: px = -px
    sx, sy = px, -py
    a = math.radians(rot)
    c, s = round(math.cos(a)), round(math.sin(a))
    return (round(x + sx * c + sy * s, 2), round(y - sx * s + sy * c, 2))
def xang(ang, rot, mir):
    if mir: ang = (180 - ang) % 360
    return (ang + rot) % 360
DIRV = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}   # sheet direction of an angle

def unit_graphics(lib_id, unit):
    s = libsym(lib_id)
    pts, pins = [], []
    for u in find(s, 'symbol'):
        uidx = int(u[1].rsplit('_', 2)[-2])
        if uidx not in (0, unit):
            continue
        for g in u[2:]:
            if not isinstance(g, list): continue
            if g[0] == 'rectangle':
                pts += [(float(first(g, 'start')[1]), float(first(g, 'start')[2])),
                        (float(first(g, 'end')[1]), float(first(g, 'end')[2]))]
            elif g[0] == 'polyline':
                pts += [(float(p[1]), float(p[2])) for p in find(first(g, 'pts'), 'xy')]
            elif g[0] == 'circle':
                cx, cy = float(first(g, 'center')[1]), float(first(g, 'center')[2]); r = float(first(g, 'radius')[1])
                pts += [(cx - r, cy - r), (cx + r, cy + r)]
            elif g[0] == 'arc':
                for k in ('start', 'mid', 'end'):
                    pts.append((float(first(g, k)[1]), float(first(g, k)[2])))
            elif g[0] == 'pin':
                at = first(g, 'at'); ln = float(first(g, 'length')[1])
                pins.append((first(g, 'number')[1], float(at[1]), float(at[2]), int(float(at[3])), ln))
    return pts, pins

def snap(v): return round(round(v / G) * G, 2)
def cell(p): return (int(round(p[0] / G)), int(round(p[1] / G)))
def pt(c): return (round(c[0] * G, 2), round(c[1] * G, 2))

# ------------------------------------------------------------- build data ---
parts = {}
for ref, lib, val, fp, unit, x, y, pins in P:
    parts[(ref, unit)] = (lib, val, fp, pins)

BLOCK = set()              # cells nobody may route through
OWNER = {}                 # cell -> net name that owns it (pin ends, stubs)
PINLINE = {}               # cell -> net (pin body cells; only crossing forbidden)
pin_targets = {}           # net -> list of pin-end cells
PEND = []                  # (pin-end cell, outward direction)
power_items = []           # (net, x, y, outdir)
ncs = []
placed = []

for (ref, unit), (lib, val, fp, pins) in parts.items():
    x, y, rot, mir = PLACE[(ref, unit)]
    gpts, gpins = unit_graphics(lib, unit)
    sp = [xf(px, py, x, y, rot, mir) for px, py in gpts]
    if sp:
        x0, x1 = min(p[0] for p in sp), max(p[0] for p in sp)
        y0, y1 = min(p[1] for p in sp), max(p[1] for p in sp)
        for cx in range(cell((x0, 0))[0], cell((x1, 0))[0] + 1):
            for cy in range(cell((0, y0))[1], cell((0, y1))[1] + 1):
                BLOCK.add((cx, cy))
    placed.append((ref, unit, lib, val, fp, x, y, rot, mir, [g[0] for g in gpins]))
    seen_pt = {}
    for num, px, py, ang, ln in gpins:
        if num not in pins and lib == 'Comparator:LMV393':
            continue
        net = pins[num]
        e = xf(px, py, x, y, rot, mir)
        ec = cell(e)
        inward = xang(ang, rot, mir)
        dv = DIRV[inward]
        for k in range(1, int(round(ln / G)) + 1):
            c = (ec[0] + dv[0] * k, ec[1] + dv[1] * k)
            if c not in BLOCK:
                PINLINE[c] = net
        if net is None:
            if e not in seen_pt:
                ncs.append(e); BLOCK.add(ec)
            seen_pt[e] = None
            continue
        if e in seen_pt:
            continue
        seen_pt[e] = net
        out = (inward + 180) % 360
        if net in POWER_SYM:
            power_items.append((net, e, out, STUB.get((ref, num), 2.54), ref))
        else:
            OWNER[ec] = net
            PEND.append((ec, out))
            pin_targets.setdefault(net, [])
            if ec not in pin_targets[net]:
                pin_targets[net].append(ec)

# keep the cells just outside every pin end free (symbol graphics such as LED arrows can reach past a pin end)
for ec, out in PEND:
    dv = DIRV[out]
    for k in (1, 2):
        BLOCK.discard((ec[0] + dv[0] * k, ec[1] + dv[1] * k))

# power symbols: stub + symbol, all cells blocked
wires = []
psyms = []
for net, e, out, stub, ref in power_items:
    dv = DIRV[out]
    end = (round(e[0] + dv[0] * stub, 2), round(e[1] + dv[1] * stub, 2))
    wires.append((e, end))
    ec = cell(e)
    for k in range(0, int(round(stub / G)) + 3):
        BLOCK.add((ec[0] + dv[0] * k, ec[1] + dv[1] * k))
        for side in (-1, 1):
            BLOCK.add((ec[0] + dv[0] * k + dv[1] * side, ec[1] + dv[1] * k + dv[0] * side))
    psyms.append((net, end, out))
for net, x, y in FLAGGED:
    psyms.append(('PWR_FLAG', (x, y), 90))
    wires.append(((x, y), (x, y + 5.08)))
    psyms.append((net, (x, y + 5.08), 270 if POWER_SYM[net][1] == 270 else 270))
    for k in range(-3, 8):
        for dx in (-1, 0, 1):
            BLOCK.add((cell((x, y))[0] + dx, cell((x, y))[1] + k))

# ------------------------------------------------------------------ router ---
H, V = 1, 2
used = {}                  # cell -> {net: dirs bitmask}
corner = set()             # cells where a wire bends or ends (no crossing allowed)

def passable(c, net, d):
    if c in BLOCK and OWNER.get(c) != net:
        return False
    o = OWNER.get(c)
    if o is not None and o != net:
        return False
    pl = PINLINE.get(c)
    if pl is not None and pl != net:
        return False
    for n2, m in used.get(c, {}).items():
        if n2 == net:
            continue
        if c in corner:
            return False
        mydir = H if d[1] == 0 else V
        if m & mydir:
            return False
    return True

def route(net, sources, target):
    """A* from a set of tree cells to one target cell; returns cell path."""
    tx, ty = target
    openq, best = [], {}
    for s in sources:
        for d in DIRV.values():
            st = (s, d)
            best[st] = 0
            heapq.heappush(openq, (abs(s[0] - tx) + abs(s[1] - ty), 0, s, d, None))
    came = {}
    while openq:
        f, g, c, d, prev = heapq.heappop(openq)
        if (c, d) in came:
            continue
        came[(c, d)] = prev
        if c == target:
            path, k = [], (c, d)
            while k is not None:
                path.append(k[0]); k = came[k]
            return path[::-1]
        for nd in DIRV.values():
            if nd == (-d[0], -d[1]):
                continue
            n = (c[0] + nd[0], c[1] + nd[1])
            if not (10 <= n[0] <= 320 and 10 <= n[1] <= 225):
                continue
            if n != target and not passable(n, net, nd):
                continue
            if n == target and OWNER.get(n) not in (None, net):
                continue
            cost = 1 + (6 if nd != d else 0)
            if any(n2 != net for n2 in used.get(n, {})):
                cost += 4
            if n in PINLINE or n in BLOCK:
                cost += 2
            ng = g + cost
            if best.get((n, nd), 1e9) <= ng:
                continue
            best[(n, nd)] = ng
            heapq.heappush(openq, (ng + abs(n[0] - tx) + abs(n[1] - ty), ng, n, nd, (c, d)))
    return None

def commit(net, path):
    segs = []
    for i, c in enumerate(path):
        m = used.setdefault(c, {}).get(net, 0)
        if i > 0:
            m |= H if path[i - 1][1] == c[1] else V
        if i < len(path) - 1:
            m |= H if path[i + 1][1] == c[1] else V
        used[c][net] = m
        if i in (0, len(path) - 1):
            corner.add(c)
        elif (path[i - 1][0] - c[0], path[i - 1][1] - c[1]) != (c[0] - path[i + 1][0], c[1] - path[i + 1][1]):
            corner.add(c)
    # merge collinear runs into wire segments
    start = path[0]
    for i in range(1, len(path)):
        if i == len(path) - 1 or (path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1]) != \
                (path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]):
            segs.append((pt(start), pt(path[i])))
            start = path[i]
    return segs

failed = []
junction_cands = {}
order = sorted(pin_targets, key=lambda n: len(pin_targets[n]))
for net in order:
    tgts = list(pin_targets[net])
    tree = {tgts[0]}
    todo = tgts[1:]
    while todo:
        todo.sort(key=lambda t: min(abs(t[0] - s[0]) + abs(t[1] - s[1]) for s in tree))
        t = todo.pop(0)
        p = route(net, tree, t)
        if p is None:
            failed.append((net, pt(t)))
            continue
        if len(p) > 1:
            wires.extend(commit(net, p))
            j = p[0]
            junction_cands[j] = net
            corner.add(j)
        tree |= set(p)

# junctions where 3+ wire ends / T-joints meet
ends = {}
for a, b in wires:
    for q in (a, b):
        ends[q] = ends.get(q, 0) + 1
junctions = []
for c, net in junction_cands.items():
    q = pt(c)
    deg = 0
    for a, b in wires:
        if q in (a, b):
            deg += 1
        elif a[0] == b[0] == q[0] and min(a[1], b[1]) < q[1] < max(a[1], b[1]):
            deg += 2
        elif a[1] == b[1] == q[1] and min(a[0], b[0]) < q[0] < max(a[0], b[0]):
            deg += 2
    is_pin = c in OWNER
    if deg + (1 if is_pin else 0) >= 3:
        junctions.append(q)

# ------------------------------------------------------------------- emit ---
items = []
used_libs = set()
def instance(lib, ref, x, y, rot, mir, unit, val, fp, pinnums, hide_ref=False, vpos=None):
    used_libs.add(lib)
    s = [Sym('symbol'), [Sym('lib_id'), lib], [Sym('at'), x, y, rot]]
    if mir: s.append([Sym('mirror'), Sym('y')])
    s += [[Sym('unit'), unit], [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')],
          [Sym('on_board'), Sym('yes')], [Sym('dnp'), Sym('no')], [Sym('uuid'), uid()]]
    rx, ry = (x + 2.54, y - 3.81) if not hide_ref else (x, y)
    vx, vy = vpos or (x + 2.54, y + 3.81)
    s += [prop('Reference', ref, rx, ry, hide_ref), prop('Value', val, vx, vy),
          prop('Footprint', fp, x, y, True), prop('Datasheet', '', x, y, True)]
    for n in pinnums:
        s.append([Sym('pin'), n, [Sym('uuid'), uid()]])
    s.append([Sym('instances'), [Sym('project'), PROJECT, [Sym('path'), '/' + ROOT,
              [Sym('reference'), ref], [Sym('unit'), unit]]]])
    items.append(s)

for ref, unit, lib, val, fp, x, y, rot, mir, pinnums in placed:
    instance(lib, ref, x, y, rot, mir, unit, val, fp, pinnums)

pwr_n = 0
for net, (x, y), out in psyms:
    pwr_n += 1
    if net == 'PWR_FLAG':
        lib, base, val, ref = 'power:PWR_FLAG', 90, 'PWR_FLAG', f'#FLG{pwr_n:02d}'
    else:
        lib, base = POWER_SYM[net]; val, ref = net, f'#PWR{pwr_n:03d}'
    rot = (out - base) % 360
    dv = DIRV[out]
    vpos = (round(x + dv[0] * 5.08, 2), round(y + dv[1] * 5.08, 2))
    instance(lib, ref, x, y, rot, False, 1, val, '', ['1'], hide_ref=True, vpos=vpos)

for a, b in wires:
    if a == b: continue
    items.append([Sym('wire'), [Sym('pts'), [Sym('xy'), a[0], a[1]], [Sym('xy'), b[0], b[1]]],
                  [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('default')]], [Sym('uuid'), uid()]])
for q in junctions:
    items.append([Sym('junction'), [Sym('at'), q[0], q[1]], [Sym('diameter'), 0],
                  [Sym('color'), 0, 0, 0, 0], [Sym('uuid'), uid()]])
for q in ncs:
    items.append([Sym('no_connect'), [Sym('at'), q[0], q[1]], [Sym('uuid'), uid()]])
for t, x, y in [('USB-SIDE (GND)', 25.4, 40.64), ('ISOLATION BARRIER (U4)', 196.85, 40.64),
                ('EBUS-SIDE (GND_ISO = BUS-)', 246.38, 40.64),
                ('eBUS-C6-ISO v0.4 - github.com/dkcsn/ebus-c6-iso', 25.4, 279.4)]:
    items.append([Sym('text'), t, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), x, y, 0],
                  [Sym('effects'), [Sym('font'), [Sym('size'), 2.54, 2.54]], [Sym('justify'), Sym('left')]],
                  [Sym('uuid'), uid()]])
items.append([Sym('polyline'), [Sym('pts'), [Sym('xy'), 215.9, 45.72], [Sym('xy'), 215.9, 266.7]],
              [Sym('stroke'), [Sym('width'), 0.5], [Sym('type'), Sym('dash')]], [Sym('uuid'), uid()]])

libsyms = []
for lib_id in sorted(used_libs):
    s = libsym(lib_id)
    libsyms.append([Sym('symbol'), lib_id] + s[2:])
doc = [Sym('kicad_sch'), [Sym('version'), 20250114], [Sym('generator'), 'eeschema'],
       [Sym('generator_version'), '9.0'], [Sym('uuid'), ROOT], [Sym('paper'), 'A3'],
       [Sym('title_block'), [Sym('title'), 'eBUS-C6-ISO - isolated eBUS adapter, ESP32-C6'],
        [Sym('date'), '2026-12-06'], [Sym('rev'), '0.4'], [Sym('company'), 'Christian Søgaard'],
        [Sym('comment'), 1, 'github.com/dkcsn/ebus-c6-iso - MIT License']],
       [Sym('lib_symbols')] + libsyms] + items + \
      [[Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]], [Sym('embedded_fonts'), Sym('no')]]
open(OUT, 'w').write(dump(doc) + '\n')
print(f'wrote {OUT}: {len(wires)} wires, {len(junctions)} junctions, {len(psyms)} power symbols')
if failed:
    print('UNROUTED:', failed)
