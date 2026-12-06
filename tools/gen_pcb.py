#!/usr/bin/env python3
"""Build ebus-c6-iso.kicad_pcb with KiCad's pcbnew Python (run with KiCad's python3.9).

Step 1: board outline, 4-layer stackup, design rules, footprints placed with nets
from ebus-c6-iso.net, isolation keepout, plane zones. Step 2 (route_pcb.py) routes.
"""
import os, sys
import pcbnew
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, first

HERE = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.join(HERE, '..', 'kicad')
FPLIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/'
OUT = os.path.join(KDIR, 'ebus-c6-iso.kicad_pcb')
mm = pcbnew.FromMM
OX, OY = 100.0, 100.0              # board origin on the sheet
W, H = 76.0, 34.0                  # board size
BAR_X0, BAR_X1 = 37.6, 42.4        # isolation keepout (U4 at x=40)
def P(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

# ref -> (x, y, rotation)  (board coordinates, mm; y down)
PLACE = {
    'U2': (8.2, 5.6, 0),        # ESP32-C6-MINI-1, antenna over top edge
    'J2': (3.1, 24.0, 270),     # USB-C, mouth at left edge
    'F1': (10.0, 18.0, 90),
    'D10': (11.2, 23.6, 0),
    'R10': (10.4, 27.4, 0),
    'R11': (10.4, 29.4, 0),
    'C1': (11.0, 32.0, 0),
    'U3': (18.0, 28.6, 0),      # AMS1117
    'C2': (24.0, 28.6, 90),
    'C3': (2.6, 12.8, 0),
    'C4': (2.8, 15.0, 0),
    'R12': (6.6, 12.8, 0),
    'C5': (6.6, 15.0, 0),
    'R13': (13.4, 12.8, 0),
    'R14': (13.4, 14.8, 0),
    'U5': (19.4, 11.8, 0),      # 74AHCT1G125 level shifter for the RGB LED
    'C14': (22.3, 11.8, 90),
    'D11': (19.0, 15.0, 0),     # WS2812B-2020 RGB status LED (under the lid window)
    'C15': (19.0, 17.4, 0),
    'R15': (25.2, 12.8, 0),
    'D12': (25.2, 15.0, 0),     # RX activity LED
    'R18': (28.4, 12.8, 0),
    'D13': (28.4, 15.0, 0),     # TX activity LED
    'SW1': (30.6, 23.6, 0),
    'SW2': (30.6, 30.4, 0),
    'C13': (31.6, 10.6, 90),
    'C6': (31.6, 14.6, 90),
    'C7': (31.6, 18.4, 90),
    'U4': (40.0, 14.0, 0),      # ADuM5211 across the barrier
    'R16': (45.4, 8.0, 90),
    'R17': (47.2, 8.0, 90),
    'C8': (46.4, 20.8, 90),
    'C9': (48.4, 20.8, 90),
    'C12': (49.2, 14.0, 90),
    'U1': (54.0, 14.0, 0),      # LMV393
    'R6': (54.0, 9.6, 0),
    'D6': (54.0, 5.8, 0),
    'R1': (59.4, 6.4, 90),
    'R2': (48.6, 5.0, 0),
    'C10': (48.6, 3.0, 0),
    'R5': (59.4, 12.0, 90),
    'R3': (51.4, 20.0, 90),
    'R4': (53.2, 20.0, 90),
    'C11': (53.2, 23.6, 90),
    'R7': (56.6, 21.6, 90),
    'R8': (56.6, 25.8, 90),
    'Q1': (60.0, 25.8, 0),
    'Z1': (60.0, 30.6, 0),
    'D1': (69.0, 16.0, 0),
    'D2': (69.5, 20.6, 0),
    'D3': (69.5, 23.2, 0),
    'D4': (69.5, 25.8, 180),
    'D5': (69.5, 28.4, 180),
    'J1': (70.6, 9.0, 90),      # eBUS screw terminal at right edge
}

COPPER = int(os.environ.get('COPPER', '2'))      # 2 = billig 2-lags version, 4 = med indre planer
PLANES = {'GND': 'L', 'GND_ISO': 'R'} if COPPER == 2 else {'GND': 'L', '+3V3': 'L', 'GND_ISO': 'R', '+3V3_ISO': 'R'}

NETNAMES = {}
def NET(short): return NETNAMES.get(short, short)

def load_netlist():
    t = parse(open(os.path.join(KDIR, 'ebus-c6-iso.net')).read())[0]
    comps = {}
    for c in find(first(t, 'components'), 'comp'):
        comps[first(c, 'ref')[1]] = (first(c, 'value')[1], first(c, 'footprint')[1], first(c, 'tstamps')[1])
    nets = {}
    for n in find(first(t, 'nets'), 'net'):
        name = first(n, 'name')[1]
        for x in find(n, 'node'):
            nets[(first(x, 'ref')[1], first(x, 'pin')[1])] = name
    return comps, nets

def build():
    comps, pinnet = load_netlist()
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(COPPER)
    ds = b.GetDesignSettings()
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetTrackWidth(mm(0.2)); nc.SetClearance(mm(0.15)); nc.SetViaDiameter(mm(0.6)); nc.SetViaDrill(mm(0.3))
    ds.m_TrackMinWidth = mm(0.15); ds.m_MinClearance = mm(0.15)
    ds.m_ViasMinSize = mm(0.45); ds.m_MinThroughDrill = mm(0.2)
    ds.m_CopperEdgeClearance = mm(0.3)

    netinfo = {}
    for name in sorted(set(pinnet.values())):
        NETNAMES[name.lstrip('/')] = name
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni); netinfo[name] = ni

    for ref, (val, fpid, uuid) in sorted(comps.items()):
        lib, name = fpid.split(':')
        fp = pcbnew.FootprintLoad(FPLIB + lib + '.pretty', name)
        fp.SetReference(ref); fp.SetValue(val)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetPath(pcbnew.KIID_PATH('/' + uuid)); fp.SetSheetname('Root'); fp.SetSheetfile('ebus-c6-iso.kicad_sch')
        x, y, rot = PLACE[ref]
        b.Add(fp)
        fp.SetPosition(P(x, y)); fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            net = pinnet.get((ref, pad.GetNumber()))
            if net and net in netinfo:
                pad.SetNet(netinfo[net])
        fp.Value().SetVisible(False)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        fp.Reference().SetTextThickness(mm(0.12))

    # outline
    pts = [(0, 0), (W, 0), (W, H), (0, H)]
    for i in range(4):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(P(*pts[i])); s.SetEnd(P(*pts[(i + 1) % 4])); s.SetWidth(mm(0.1)); b.Add(s)

    # isolation keepout: no copper of any kind across the barrier (U4 pads stay outside it)
    ko = pcbnew.ZONE(b)
    ko.SetIsRuleArea(True); ko.SetZoneName('ISOLATION')
    ko.SetDoNotAllowTracks(True); ko.SetDoNotAllowVias(True); ko.SetDoNotAllowZoneFills(True)
    ko.SetDoNotAllowPads(False); ko.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); [ls.AddLayer(l) for l in ((pcbnew.F_Cu, pcbnew.B_Cu) if COPPER == 2 else (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu))]
    ko.SetLayerSet(ls)
    o = ko.Outline(); o.NewOutline()
    for x, y in [(BAR_X0, -1), (BAR_X1, -1), (BAR_X1, H + 1), (BAR_X0, H + 1)]:
        o.Append(mm(OX + x), mm(OY + y))
    b.Add(ko)

    # plane / pour zones
    def zone(net, layer, x0, x1, prio=0):
        z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(netinfo[NET(net)]); z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetThermalReliefGap(mm(0.25)); z.SetThermalReliefSpokeWidth(mm(0.3))
        o = z.Outline(); o.NewOutline()
        for x, y in [(x0, 0), (x1, 0), (x1, H), (x0, H)]:
            o.Append(mm(OX + x), mm(OY + y))
        b.Add(z)
    for layer in ((pcbnew.F_Cu, pcbnew.B_Cu) if COPPER == 2 else (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu)):
        zone('GND', layer, 0, BAR_X0)
        zone('GND_ISO', layer, BAR_X1, W)
    if COPPER == 4:
        zone('+3V3', pcbnew.In2_Cu, 0, BAR_X0)
        zone('+3V3_ISO', pcbnew.In2_Cu, BAR_X1, W)

    # text
    t = pcbnew.PCB_TEXT(b); t.SetText('eBUS-C6-ISO v0.4' if COPPER == 2 else 'eBUS-C6-ISO v0.2'); t.SetLayer(pcbnew.F_SilkS)
    t.SetPosition(P(19.0, 19.6)); t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); t.SetTextThickness(mm(0.15)); b.Add(t)
    for txt, x in (('USB / GND', 20), ('eBUS / ISO', 55)):
        t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetLayer(pcbnew.B_SilkS); t.SetMirrored(True)
        t.SetPosition(P(x, 2.0)); t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); t.SetTextThickness(mm(0.15)); b.Add(t)
    barrier_silk(b)
    credit_silk(b)
    return b

def credit_silk(b):
    t = pcbnew.PCB_TEXT(b); t.SetText('By Christian Søgaard 2026'); t.SetLayer(pcbnew.B_SilkS); t.SetMirrored(True)
    t.SetPosition(P(19.0, 32.4)); t.SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); t.SetTextThickness(mm(0.15)); b.Add(t)

def barrier_silk(b):
    # isolation gap marked by two dashed-style lines, interrupted around U4
    for x in (BAR_X0, BAR_X1):
        for y0, y1 in ((0.6, 9.8), (18.2, H - 0.6)):
            s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.F_SilkS)
            s.SetStart(P(x, y0)); s.SetEnd(P(x, y1)); s.SetWidth(mm(0.12)); b.Add(s)

def place_refs(b):
    """Put every reference text next to its part, clear of pads, edges, barrier and other texts."""
    def r_of(bb, m=0.0):
        return (pcbnew.ToMM(bb.GetLeft()) - OX - m, pcbnew.ToMM(bb.GetTop()) - OY - m,
                pcbnew.ToMM(bb.GetRight()) - OX + m, pcbnew.ToMM(bb.GetBottom()) - OY + m)
    def hit(a, c):
        return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
    pads = [r_of(p.GetBoundingBox(), 0.2) for fp in b.GetFootprints() for p in fp.Pads()]
    silk = []
    for fp in b.GetFootprints():
        for it in fp.GraphicalItems():
            if it.GetLayer() == pcbnew.F_SilkS:
                silk.append((fp.GetReference(), r_of(it.GetBoundingBox(), 0.1)))
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            silk.append(('#', r_of(d.GetBoundingBox(), 0.1)))
    taken = []
    for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        t = fp.Reference()
        t.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8))); t.SetTextThickness(mm(0.15)); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextAngleDegrees(0)
        cb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if ref != 'U2' else None
        if ref == 'U2':
            t.SetPosition(P(PLACE['U2'][0], PLACE['U2'][1] - 3.6)); continue    # inside the module outline, above the EPAD
        x0, y0, x1, y1 = r_of(cb)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        tw = 0.7 * len(ref) + 0.15; th = 0.95
        cands = [(cx, y0 - th / 2 - 0.05), (cx, y1 + th / 2 + 0.05), (x0 - tw / 2 - 0.05, cy), (x1 + tw / 2 + 0.05, cy)]
        cands += [(cx + dx, cy + dy) for dx in (-1.5, 1.5, -2.5, 2.5) for dy in (-1.4, 1.4, 0)]
        placed = False
        for x, y in cands:
            box = (x - tw / 2, y - th / 2, x + tw / 2, y + th / 2)
            if box[0] < 0.3 or box[1] < 0.3 or box[2] > W - 0.3 or box[3] > H - 0.3:
                continue
            if box[2] > BAR_X0 - 0.2 and box[0] < BAR_X1 + 0.2:
                continue
            if any(hit(box, q) for q in pads) or any(hit(box, q) for q in taken):
                continue
            if any(hit(box, q) for r, q in silk):
                continue
            t.SetPosition(P(x, y)); taken.append(box); placed = True
            break
        if not placed:
            t.SetLayer(pcbnew.F_Fab)       # no room: keep it on the assembly layer only
            print('ref to F.Fab:', ref)

def courtyard_overlaps(b):
    boxes = []
    for fp in b.GetFootprints():
        if fp.GetReference() == 'U2':
            # module body only (the antenna keepout courtyard is intentionally huge)
            pos = fp.GetPosition()
            boxes.append(('U2', pcbnew.ToMM(pos.x) - OX - 6.65, pcbnew.ToMM(pos.y) - OY - 11.05,
                          pcbnew.ToMM(pos.x) - OX + 6.65, pcbnew.ToMM(pos.y) - OY + 5.9))
            continue
        bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        boxes.append((fp.GetReference(), pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY,
                      pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY))
    bad = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, c = boxes[i], boxes[j]
            if a[1] < c[3] and c[1] < a[3] and a[2] < c[4] and c[2] < a[4]:
                bad.append((a[0], c[0]))
    out = [(r, round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)) for r, x0, y0, x1, y1 in boxes
           if (x1 > W + 1.2 or y1 > H + 0.3 or x0 < -1.2 or (y0 < -0.3 and r != 'U2') or
               (x0 < BAR_X1 and x1 > BAR_X0 and r != 'U4'))]
    return bad, out

if __name__ == '__main__':
    b = build()
    place_refs(b)
    bad, out = courtyard_overlaps(b)
    print('courtyard overlaps:', bad)
    print('outside board / in barrier:', out)
    pcbnew.SaveBoard(OUT, b)
    print('saved', OUT)
