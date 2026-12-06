#!/usr/bin/env python3
"""Route ebus-c6-iso.kicad_pcb (run with KiCad's python3.9 after gen_pcb.py).

* Plane nets (GND, +3V3, GND_ISO, +3V3_ISO): each pad gets a short stub + via to
  the inner planes (In1 = GND / GND_ISO, In2 = +3V3 / +3V3_ISO).
* Every other net: A* on a 0.1 mm grid over F.Cu and B.Cu with vias, using exact
  pad/track/via clearance checks. Isolation barrier, board edge and the area
  under the ESP module (top layer) are forbidden for tracks.
"""
import os, sys, math, heapq, time
import pcbnew
sys.path.insert(0, os.path.dirname(__file__))
import gen_pcb as G

mm, ToMM = pcbnew.FromMM, pcbnew.ToMM
GRID = 0.1
CLR = 0.15 + 0.03                    # design clearance + router margin
VIA_D, VIA_DRILL = 0.5, 0.25
VIA_COST = 30
EDGE = 0.35
WIDE = {'+3V3': 0.4, '+3V3_ISO': 0.3, 'VBUS_IN': 0.5, 'VBUS': 0.4, 'BUS+': 0.4, 'EBUS_A': 0.4, 'EBUS_B': 0.4, 'Q_COL': 0.4}
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)
F, B = 0, 1
NX, NY = int(G.W / GRID) + 1, int(G.H / GRID) + 1

def bx(v): return ToMM(v) - G.OX
def by(v): return ToMM(v) - G.OY

class Obstacles:
    def __init__(self):
        self.items = [[], []]            # per layer: (kind, geom, net)
        self.bucket = [{}, {}]
        self.cache = {}
    def add(self, li, kind, geom, net):
        idx = len(self.items[li])
        self.items[li].append((kind, geom, net))
        x0, y0, x1, y1 = self.bbox(kind, geom)
        for gx in range(int(x0) - 1, int(x1) + 2):
            for gy in range(int(y0) - 1, int(y1) + 2):
                self.bucket[li].setdefault((gx, gy), []).append(idx)
        # invalidate cache near the new item
        r = 1.2
        dead = [k for k in self.cache if k[2] == li and x0 - r <= k[0] * GRID <= x1 + r and y0 - r <= k[1] * GRID <= y1 + r]
        for k in dead:
            del self.cache[k]
    @staticmethod
    def bbox(kind, g):
        if kind == 'rect': return g
        if kind == 'seg':
            x0, y0, x1, y1, h = g; return (min(x0, x1) - h, min(y0, y1) - h, max(x0, x1) + h, max(y0, y1) + h)
        if kind == 'circ':
            x, y, r = g; return (x - r, y - r, x + r, y + r)
    @staticmethod
    def dist(kind, g, x, y):
        if kind == 'rect':
            dx = max(g[0] - x, 0, x - g[2]); dy = max(g[1] - y, 0, y - g[3]); return math.hypot(dx, dy)
        if kind == 'circ':
            return max(0.0, math.hypot(x - g[0], y - g[1]) - g[2])
        x0, y0, x1, y1, h = g
        vx, vy = x1 - x0, y1 - y0
        L = vx * vx + vy * vy
        t = 0 if L == 0 else max(0, min(1, ((x - x0) * vx + (y - y0) * vy) / L))
        return max(0.0, math.hypot(x - x0 - t * vx, y - y0 - t * vy) - h)
    def nets_near(self, ix, iy, li, rad):
        key = (ix, iy, li, rad)
        r = self.cache.get(key)
        if r is not None:
            return r
        x, y = ix * GRID, iy * GRID
        s = set()
        for idx in self.bucket[li].get((int(x), int(y)), ()):
            kind, g, net = self.items[li][idx]
            if net in s:
                continue
            if self.dist(kind, g, x, y) < rad:
                s.add(net)
        r = frozenset(s)
        self.cache[key] = r
        return r

def in_static_block(ix, iy, li, halfw):
    x, y = ix * GRID, iy * GRID
    m = EDGE + halfw
    if x < m or y < m or x > G.W - m or y > G.H - m:
        return True
    if G.BAR_X0 - halfw - 0.05 < x < G.BAR_X1 + halfw + 0.05:
        return True
    if li == F and U2BOX[0] - halfw < x < U2BOX[2] + halfw and U2BOX[1] - halfw < y < U2BOX[3] + halfw:
        return True                       # no top-layer tracks under the module
    return False

def attempt(board, order, pads_out):
    obs = Obstacles()
    pads_by_net = pads_out
    pads_by_net.clear()
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            rect = (bx(bb.GetLeft()), by(bb.GetTop()), bx(bb.GetRight()), by(bb.GetBottom()))
            net = pad.GetNetname().lstrip('/') or None
            lset = pad.GetLayerSet()
            on = [li for li, L in enumerate(LAYERS) if lset.Contains(L)]
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                on = [F, B]; net = '#NPTH'
                rect = (rect[0] - 0.1, rect[1] - 0.1, rect[2] + 0.1, rect[3] + 0.1)   # hole clearance 0.25 mm
            for li in on:
                obs.add(li, 'rect', rect, net if net else '#NC')
            if net and not net.startswith('#'):
                pads_by_net.setdefault(net, []).append((fp.GetReference(), pad.GetNumber(), rect, on, pad))

    new_tracks, new_vias = [], []
    def add_track(net, a, b2, li, w):
        new_tracks.append((net, a, b2, li, w))
        obs.add(li, 'seg', (a[0], a[1], b2[0], b2[1], w / 2), net)
    def add_via(net, x, y):
        new_vias.append((net, x, y))
        for li in (F, B):
            obs.add(li, 'circ', (x, y, VIA_D / 2), net)

    def free(ix, iy, li, net, halfw):
        if not (0 <= ix < NX and 0 <= iy < NY):
            return False
        if in_static_block(ix, iy, li, halfw):
            return False
        near = obs.nets_near(ix, iy, li, round(CLR + halfw, 3))
        return not (near - {net})

    def via_ok(ix, iy, net):
        x, y = ix * GRID, iy * GRID
        r = VIA_D / 2
        if x < EDGE + r or y < EDGE + r or x > G.W - EDGE - r or y > G.H - EDGE - r:
            return False
        if G.BAR_X0 - r - 0.05 < x < G.BAR_X1 + r + 0.05:
            return False
        if U2BODY[0] - r < x < U2BODY[2] + r and U2BODY[1] - r < y < U2BODY[3] + r:
            return False
        for li in (F, B):
            near = obs.nets_near(ix, iy, li, round(CLR + r, 3))
            if near - {net}:
                return False
            # no via inside own SMD pads
            for idx in obs.bucket[li].get((int(x), int(y)), ()):
                kind, g, n2 = obs.items[li][idx]
                if kind == 'rect' and n2 == net and obs.dist(kind, g, x, y) < r and li == F:
                    return False
        return True

    DIRS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
            (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]

    def astar(net, starts, goal_fn, halfw, heur, limit=400000):
        openq, best, came = [], {}, {}
        for s in starts:
            best[(s, -1)] = 0.0
            heapq.heappush(openq, (heur(s), 0.0, s, -1))
        n = 0
        while openq:
            f, g, s, d = heapq.heappop(openq)
            if best.get((s, d), 1e18) < g - 1e-9:
                continue
            n += 1
            if n > limit:
                return None
            if goal_fn(s):
                path = [s]; k = (s, d)
                while k in came:
                    k = came[k]; path.append(k[0])
                return path[::-1]
            ix, iy, li = s
            for di, (dx, dy, c) in enumerate(DIRS):
                ns = (ix + dx, iy + dy, li)
                if not free(ns[0], ns[1], li, net, halfw):
                    continue
                if dx and dy and not (free(ix + dx, iy, li, net, halfw) and free(ix, iy + dy, li, net, halfw)):
                    continue
                ng = g + c + (0.0 if d in (-1, di) else 0.6)
                if li == B:
                    ng += 0.15            # mild preference for the top layer
                if ng < best.get((ns, di), 1e18):
                    best[(ns, di)] = ng; came[(ns, di)] = (s, d)
                    heapq.heappush(openq, (ng + heur(ns), ng, ns, di))
            ns = (ix, iy, 1 - li)
            if via_ok(ix, iy, net) and free(ix, iy, 1 - li, net, halfw):
                ng = g + VIA_COST
                if ng < best.get((ns, -2), 1e18):
                    best[(ns, -2)] = ng; came[(ns, -2)] = (s, d)
                    heapq.heappush(openq, (ng + heur(ns), ng, ns, -2))
        return None

    def pad_cells(rect, on, shrink=0.0, pad=None):
        out = []
        x0, y0, x1, y1 = rect
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hx = max((x1 - x0) / 2 - shrink, 0.0); hy = max((y1 - y0) / 2 - shrink, 0.0)
        for ix in range(int(math.ceil((cx - hx) / GRID)), int(math.floor((cx + hx) / GRID)) + 1):
            for iy in range(int(math.ceil((cy - hy) / GRID)), int(math.floor((cy + hy) / GRID)) + 1):
                if pad is not None and not pad.HitTest(pcbnew.VECTOR2I(mm(G.OX + ix * GRID), mm(G.OY + iy * GRID))):
                    continue                      # round/oval pads: only cells really on copper
                for li in on:
                    out.append((ix, iy, li))
        if not out:
            for li in on:
                out.append((int(round(cx / GRID)), int(round(cy / GRID)), li))
        return out

    def commit(net, path, w):
        segs = []
        i = 0
        start = path[0]
        for k in range(1, len(path)):
            a, b2 = path[k - 1], path[k]
            if a[2] != b2[2]:
                if start != a:
                    segs.append((start, a))
                add_via(net, a[0] * GRID, a[1] * GRID)
                start = b2
                continue
            if k + 1 < len(path):
                c2 = path[k + 1]
                if c2[2] == b2[2] and (c2[0] - b2[0], c2[1] - b2[1]) == (b2[0] - a[0], b2[1] - a[1]):
                    continue
            segs.append((start, b2)); start = b2
        for a, b2 in segs:
            if (a[0], a[1]) != (b2[0], b2[1]):
                add_track(net, (a[0] * GRID, a[1] * GRID), (b2[0] * GRID, b2[1] * GRID), a[2], w)

    failed = []
    def route_sig(net):
        w = WIDE.get(net, 0.2); hw = w / 2
        pads = list(pads_by_net[net])
        tree_cells = set(pad_cells(pads[0][2], pads[0][3], 0.05, pads[0][4]))
        tree_pads = [pads[0]]
        todo = pads[1:]
        while todo:
            def dmin(pd):
                r = pd[2]; c = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
                return min(abs(c[0] - (q[2][0] + q[2][2]) / 2) + abs(c[1] - (q[2][1] + q[2][3]) / 2) for q in tree_pads)
            todo.sort(key=dmin)
            pd = todo.pop(0)
            goals = set(pad_cells(pd[2], pd[3], 0.05, pd[4]))
            gx = sum(c[0] for c in goals) / len(goals); gy = sum(c[1] for c in goals) / len(goals)
            heur = lambda s: math.hypot(s[0] - gx, s[1] - gy) * 1.0
            pth = astar(net, list(tree_cells), lambda s: s in goals, hw, heur)
            if pth is None and w > 0.2:
                pth = astar(net, list(tree_cells), lambda s: s in goals, 0.1, heur)
                w2 = 0.2
            else:
                w2 = w
            if pth is None:
                failed.append(('sig', net, pd[0], pd[1])); continue
            commit(net, pth, w2)
            tree_cells |= set(pth)
            for c in pth:
                tree_cells.add((c[0], c[1], 1 - c[2])) if False else None
            tree_cells |= goals
            tree_pads.append(pd)

    def route_fan(net, ref, num, k):
        r2, n2, rect, on, pad = pads_by_net[net][k]
        starts = pad_cells(rect, on, 0.05, pad)
        w = 0.3; hw = w / 2
        def goal(s, rect=rect):
            x, y = s[0] * GRID, s[1] * GRID
            if s[2] != F:
                return False
            if Obstacles.dist('rect', rect, x, y) < 0.45:
                return False
            return via_ok(s[0], s[1], net)
        pth = astar(net, starts, goal, hw, lambda s: 0.0, limit=20000)
        if pth is None:
            failed.append(('fan', net, ref, num, k)); return
        commit(net, pth, w)
        x, y = pth[-1][0] * GRID, pth[-1][1] * GRID
        add_via(net, round(x, 2), round(y, 2))
    for ref, num, rect, on, pad in pads_by_net.get('GND', []):
        if ref == 'U2' and num == '49':
            cx, cy = (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2
            add_via('GND', round(cx, 2), round(cy, 2))
    for item in order:
        if item[0] == 'sig':
            route_sig(item[1])
        else:
            route_fan(*item[1:])
    return new_tracks, new_vias, failed

def main():
    global U2BOX, U2BODY, t0
    t0 = time.time()
    board = pcbnew.LoadBoard(G.OUT)
    u2 = board.FindFootprintByReference('U2')
    p = u2.GetPosition()
    U2BOX = (bx(p.x) - 5.3, by(p.y) - 4.3, bx(p.x) + 5.3, by(p.y) + 4.3)      # inside the pad ring
    U2BODY = (bx(p.x) - 6.7, by(p.y) - 6.0, bx(p.x) + 6.7, by(p.y) + 5.7)     # whole module body (no vias)
    for t in list(board.GetTracks()):
        board.Remove(t)
    netinfo = {n.GetNetname().lstrip('/'): n for n in board.GetNetInfo().NetsByName().values() if n.GetNetname()}
    pads_by_net = {}
    attempt(board, [], pads_by_net)
    sig = [n for n in pads_by_net if n not in G.PLANES and len(pads_by_net[n]) >= 2]
    def hpwl(n):
        xs = [(r[0] + r[2]) / 2 for _, _, r, _, _ in pads_by_net[n]]; ys = [(r[1] + r[3]) / 2 for _, _, r, _, _ in pads_by_net[n]]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))
    PRIO = ['+3V3', 'USB_DP', 'USB_DM']
    sig.sort(key=lambda n: (PRIO.index(n) if n in PRIO else 99, hpwl(n)))
    fans = [('fan', net, ref, num, k) for net in ('GND', '+3V3', 'GND_ISO', '+3V3_ISO') if net in G.PLANES
            for k, (ref, num, rect, on, pad) in enumerate(pads_by_net.get(net, []))
            if not (ref == 'U2' and net == 'GND') and ref != 'J1' and len(on) != 2]
    order = fans + [('sig', n) for n in sig]
    best = None
    hist, base_order = [], list(order)
    for it in range(int(os.environ.get('ITERS', '6'))):
        tr, vi, failed = attempt(board, order, {})
        fkeys = {f[:2] if f[0] == 'sig' else f for f in failed}
        print(f'iter {it}: failed {len(failed)} {sorted(fkeys)} {time.time() - t0:.0f}s', flush=True)
        if best is None or len(failed) < len(best[2]):
            best = (tr, vi, failed)
        if not failed:
            break
        # nets that have failed before stay near the front (stops the order oscillating)
        hist = [o for o in order if o in fkeys] + [h for h in hist if h not in fkeys]
        order = hist + [o for o in base_order if o not in hist]
    new_tracks, new_vias, failed = best
    # ---- write ------------------------------------------------------------------
    for net, a, b2, li, w in new_tracks:
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(mm(G.OX + a[0]), mm(G.OY + a[1])))
        t.SetEnd(pcbnew.VECTOR2I(mm(G.OX + b2[0]), mm(G.OY + b2[1])))
        t.SetWidth(mm(w)); t.SetLayer(LAYERS[li]); t.SetNet(netinfo[net]); board.Add(t)
    new_vias = list(dict.fromkeys((n, round(x, 3), round(y, 3)) for n, x, y in new_vias))
    for net, x, y in new_vias:
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(mm(G.OX + x), mm(G.OY + y)))
        v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetNet(netinfo[net]); board.Add(v)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(G.OUT, board)
    print(f'tracks {len(new_tracks)}, vias {len(new_vias)}, failed {failed}, {time.time() - t0:.1f}s')

if __name__ == '__main__':
    main()
