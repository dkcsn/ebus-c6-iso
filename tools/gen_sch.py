#!/usr/bin/env python3
"""Generate ebus-c6-iso.kicad_sch from KiCad's stock libraries.

Every pin is connected by a net label placed on its connection point, so the
netlist below is the single source of truth. Run, then open in KiCad and
tidy the drawing if wanted; connectivity is already complete.
"""
import sys, uuid, os
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, dump, find, first, Sym

LIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'kicad', 'ebus-c6-iso.kicad_sch')
PROJECT = 'ebus-c6-iso'
ROOT = str(uuid.uuid5(uuid.NAMESPACE_URL, 'ebus-c6-iso-root'))
_n = [0]
def uid():
    _n[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f'ebus-c6-iso-{_n[0]}'))

# ---------------------------------------------------------------- parts ---
FP = dict(
    R='Resistor_SMD:R_0603_1608Metric',
    C='Capacitor_SMD:C_0603_1608Metric',
    C805='Capacitor_SMD:C_0805_2012Metric',
    PTC='Fuse:Fuse_1206_3216Metric',
    SOD123='Diode_SMD:D_SOD-123',
    SMA='Diode_SMD:D_SMA',
    SMB='Diode_SMD:D_SMB',
    LED='LED_SMD:LED_0603_1608Metric',
    SOIC8='Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
    SW='Button_Switch_SMD:SW_SPST_TL3342',
    TB='TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal',
    USBC='Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',
)

# (ref, lib_id, value, footprint, unit, x, y, {pin_number: net or None=no-connect})
P = []
def part(ref, lib, val, fp, x, y, pins, unit=1):
    P.append((ref, lib, val, fp, unit, x, y, pins))
def R(ref, val, a, b, x, y): part(ref, 'Device:R', val, FP['R'], x, y, {'1': a, '2': b})
def C(ref, val, a, b, x, y, fp=None): part(ref, 'Device:C', val, fp or FP['C'], x, y, {'1': a, '2': b})

# --- USB-C input ------------------------------------------------------------
part('J2', 'Connector:USB_C_Receptacle_USB2.0_16P', 'USB-C', FP['USBC'], 38.1, 63.5, {
    'A4': 'VBUS_IN', 'A9': 'VBUS_IN', 'B4': 'VBUS_IN', 'B9': 'VBUS_IN',
    'A5': 'CC1', 'B5': 'CC2', 'A6': 'USB_DP', 'B6': 'USB_DP', 'A7': 'USB_DM', 'B7': 'USB_DM',
    'A8': None, 'B8': None, 'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'SH': 'GND'})
R('R10', '5k1', 'CC1', 'GND', 25.4, 101.6)
R('R11', '5k1', 'CC2', 'GND', 38.1, 101.6)
part('F1', 'Device:Polyfuse', '500mA', FP['PTC'], 76.2, 38.1, {'1': 'VBUS_IN', '2': 'VBUS'})
part('D10', 'Power_Protection:USBLC6-2SC6', 'USBLC6-2SC6', 'Package_TO_SOT_SMD:SOT-23-6', 76.2, 76.2,
     {'1': 'USB_DP', '6': 'USB_DP', '3': 'USB_DM', '4': 'USB_DM', '5': 'VBUS', '2': 'GND'})

# --- 3V3 regulator ------------------------------------------------------------
part('U3', 'Regulator_Linear:AMS1117-3.3', 'AMS1117-3.3', 'Package_TO_SOT_SMD:SOT-223-3_TabPin2',
     114.3, 38.1, {'3': 'VBUS', '2': '+3V3', '1': 'GND'})
C('C1', '10u', 'VBUS', 'GND', 101.6, 60.96, FP['C805'])
C('C2', '22u', '+3V3', 'GND', 114.3, 60.96, FP['C805'])
C('C3', '100n', '+3V3', 'GND', 127.0, 60.96)
C('C4', '10u', '+3V3', 'GND', 139.7, 60.96, FP['C805'])

# --- ESP32-C6-MINI-1 ------------------------------------------------------------
esp = {'1': 'GND', '2': 'GND', '11': 'GND', '14': 'GND', '3': '+3V3', '8': 'EN',
       '27': 'EBUS_RX', '26': 'EBUS_TX', '23': 'BOOT', '17': 'USB_DM', '18': 'USB_DP',
       '24': 'LED'}
for n in range(36, 54): esp[str(n)] = 'GND'
for n in ['4', '7', '21', '32', '33', '34', '35']: esp[n] = None          # NC pads
for n in ['5', '6', '9', '10', '12', '13', '15', '16', '19', '20', '22', '25', '28', '29', '30', '31']:
    esp[n] = None                                                        # unused IO
part('U2', 'RF_Module:ESP32-C6-MINI-1', 'ESP32-C6-MINI-1', 'RF_Module:ESP32-C6-MINI-1', 101.6, 134.62, esp)
R('R12', '10k', '+3V3', 'EN', 25.4, 134.62)
C('C5', '1u', 'EN', 'GND', 38.1, 134.62)
part('SW2', 'Switch:SW_Push', 'RESET', FP['SW'], 50.8, 160.02, {'1': 'EN', '2': 'GND'})
R('R13', '10k', '+3V3', 'BOOT', 25.4, 160.02)
part('SW1', 'Switch:SW_Push', 'BOOT', FP['SW'], 50.8, 180.34, {'1': 'BOOT', '2': 'GND'})
R('R14', '10k', 'EBUS_TX', 'GND', 25.4, 185.42)   # pull-down: TX idles LOW (inverted UART)
# --- status LEDs (v0.4) ------------------------------------------------------------
# RGB status: GPIO18 -> 74AHCT1G125 (3.3 V in, 5 V out) -> WS2812B-2020 on VBUS
part('U5', '74xGxx:74AHCT1G125', '74AHCT1G125', 'Package_TO_SOT_SMD:SOT-23-5', 127.0, 215.9,
     {'1': 'GND', '2': 'LED', '3': 'GND', '4': 'LED_DIN', '5': 'VBUS'})
C('C14', '100n', 'VBUS', 'GND', 106.68, 215.9)
part('D11', 'LED:WS2812B-2020', 'WS2812B-2020', 'LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm', 157.48, 215.9,
     {'1': None, '2': 'GND', '3': 'LED_DIN', '4': 'VBUS'})
C('C15', '100n', 'VBUS', 'GND', 175.26, 215.9)
# bus activity, no firmware needed: RX LED lights while EBUS_RX is low, TX LED while EBUS_TX is high
part('D12', 'Device:LED', 'RX green', FP['LED'], 195.58, 228.6, {'2': '+3V3', '1': 'RX_LED'})
R('R15', '1k', 'EBUS_RX', 'RX_LED', 195.58, 208.28)
R('R18', '1k', 'EBUS_TX', 'TX_LED', 213.36, 208.28)
part('D13', 'Device:LED', 'TX orange', FP['LED'], 213.36, 228.6, {'2': 'TX_LED', '1': 'GND'})

# --- ADuM5211 isolator --------------------------------------------------------------
part('U4', 'Isolator:ADuM5211', 'ADuM5211ARSZ', 'Package_SO:SSOP-20_5.3x7.2mm_P0.65mm', 210.82, 101.6, {
    '1': '+3V3', '9': 'VBUS', '2': 'GND', '5': 'GND', '6': 'GND', '10': 'GND',
    '3': 'EBUS_RX', '4': 'EBUS_TX', '7': None, '8': 'GND',
    '11': 'GND_ISO', '15': 'GND_ISO', '16': 'GND_ISO', '19': 'GND_ISO',
    '12': '+3V3_ISO', '20': '+3V3_ISO', '13': 'VSEL', '14': None,
    '17': 'TX_ISO', '18': 'RX_ISO'})
C('C6', '10u', 'VBUS', 'GND', 165.1, 134.62, FP['C805'])   # VDDP
C('C7', '100n', 'VBUS', 'GND', 177.8, 134.62)   # VDDP
C('C13', '100n', '+3V3', 'GND', 190.5, 134.62)   # VDD1
C('C8', '10u', '+3V3_ISO', 'GND_ISO', 231.14, 134.62, FP['C805'])
C('C9', '100n', '+3V3_ISO', 'GND_ISO', 243.84, 134.62)
R('R16', '16k9', '+3V3_ISO', 'VSEL', 256.54, 134.62)   # VISO = 1.25*(R16+R17)/R17 = 3.36 V
R('R17', '10k', 'VSEL', 'GND_ISO', 256.54, 157.48)

# --- eBUS input -------------------------------------------------------------------
part('J1', 'Connector:Screw_Terminal_01x02', 'eBUS', FP['TB'], 396.24, 50.8, {'1': 'EBUS_A', '2': 'EBUS_B'})
part('D1', 'Device:D_TVS', 'SMBJ30CA', FP['SMB'], 365.76, 38.1, {'1': 'EBUS_A', '2': 'EBUS_B'})
part('D2', 'Device:D_Schottky', 'B5819W', FP['SOD123'], 335.28, 30.48, {'2': 'EBUS_A', '1': 'BUS+'})
part('D3', 'Device:D_Schottky', 'B5819W', FP['SOD123'], 335.28, 45.72, {'2': 'EBUS_B', '1': 'BUS+'})
part('D4', 'Device:D_Schottky', 'B5819W', FP['SOD123'], 335.28, 60.96, {'2': 'GND_ISO', '1': 'EBUS_A'})
part('D5', 'Device:D_Schottky', 'B5819W', FP['SOD123'], 335.28, 76.2, {'2': 'GND_ISO', '1': 'EBUS_B'})

# --- RX: comparator U1A -----------------------------------------------------------
R('R1', '220k', 'BUS+', 'RX_DIV', 284.48, 101.6)
R('R2', '22k', 'RX_DIV', 'GND_ISO', 284.48, 124.46)
C('C10', '470p', 'RX_DIV', 'GND_ISO', 297.18, 124.46)
part('D6', 'Diode:BAT54S', 'BAT54S', 'Package_TO_SOT_SMD:SOT-23', 309.88, 101.6,
     {'1': 'GND_ISO', '2': '+3V3_ISO', '3': 'RX_DIV'})
R('R3', '18k', '+3V3_ISO', 'VREF', 284.48, 154.94)
R('R4', '10k', 'VREF', 'GND_ISO', 284.48, 175.26)
C('C11', '100n', 'VREF', 'GND_ISO', 297.18, 175.26)
part('U1', 'Comparator:LMV393', 'LMV393', FP['SOIC8'], 340.36, 129.54,
     {'3': 'RX_DIV', '2': 'VREF', '1': 'RX_ISO'}, unit=1)
R('R5', '10k', '+3V3_ISO', 'RX_ISO', 368.3, 116.84)
R('R6', '1M', 'RX_ISO', 'RX_DIV', 368.3, 139.7)

# --- TX: comparator U1B + BC817 + zener ---------------------------------------------
part('U1', 'Comparator:LMV393', 'LMV393', FP['SOIC8'], 340.36, 175.26,
     {'5': 'TX_ISO', '6': 'VREF', '7': 'Q_BASE'}, unit=2)
R('R7', '2k2', '+3V3_ISO', 'Q_BASE', 368.3, 167.64)
R('R8', '10k', 'Q_BASE', 'GND_ISO', 368.3, 190.5)
part('Q1', 'Transistor_BJT:BC817', 'BC817-40', 'Package_TO_SOT_SMD:SOT-23', 391.16, 177.8,
     {'1': 'Q_BASE', '2': 'GND_ISO', '3': 'Q_COL'})
part('Z1', 'Device:D_Zener', '8V2 1.5W', FP['SMA'], 391.16, 152.4, {'2': 'Q_COL', '1': 'BUS+'})
part('U1', 'Comparator:LMV393', 'LMV393', FP['SOIC8'], 340.36, 213.36,
     {'8': '+3V3_ISO', '4': 'GND_ISO'}, unit=3)
C('C12', '100n', '+3V3_ISO', 'GND_ISO', 360.68, 213.36)

# --- power flags (nets driven only by passive / power_in pins) ----------------------
FLAGS = [('VBUS', 88.9, 25.4), ('GND', 63.5, 106.68), ('+3V3_ISO', 231.14, 154.94),
         ('GND_ISO', 243.84, 157.48)]

# ------------------------------------------------------------ library load ---
_libs = {}
def libsym(lib_id):
    lib, name = lib_id.split(':')
    if lib not in _libs:
        tree = parse(open(LIB + lib + '.kicad_sym').read())[0]
        _libs[lib] = {s[1]: s for s in find(tree, 'symbol')}
    syms = _libs[lib]
    s = syms[name]
    ext = first(s, 'extends')
    if not ext:
        return s
    # flatten a derived symbol: parent graphics/pins, child properties
    import copy
    parent = copy.deepcopy(libsym(f'{lib}:{ext[1]}'))
    parent[1] = name
    childprops = {p[1]: p for p in find(s, 'property')}
    out = [Sym('symbol'), name]
    for e in parent[2:]:
        if isinstance(e, list) and e and e[0] == 'property' and e[1] in childprops:
            out.append(childprops.pop(e[1]))
        elif isinstance(e, list) and e and e[0] == 'symbol':
            e[1] = e[1].replace(ext[1], name, 1)
            out.append(e)
        else:
            out.append(e)
    out[2:2] = list(childprops.values())
    return out

def pins_of(lib_id, unit):
    s = libsym(lib_id)
    res = {}
    for u in find(s, 'symbol'):
        uidx = int(u[1].rsplit('_', 2)[-2])
        if uidx not in (0, unit):
            continue
        for p in find(u, 'pin'):
            at = first(p, 'at')
            res[first(p, 'number')[1]] = (float(at[1]), float(at[2]), int(float(at[3])))
    return res

# ---------------------------------------------------------------- emit ---
def eff(hide=False, justify=None):
    e = [Sym('effects'), [Sym('font'), [Sym('size'), 1.27, 1.27]]]
    if justify: e.append([Sym('justify')] + [Sym(j) for j in justify])
    if hide: e.append([Sym('hide'), Sym('yes')])
    return e
def prop(k, v, x, y, hide=False):
    return [Sym('property'), k, v, [Sym('at'), x, y, 0], eff(hide)]
def r(v): return round(v, 2)

items, labels, ncs, used = [], {}, set(), set()
for ref, lib, val, fp, unit, x, y, pins in P:
    used.add(lib)
    lp = pins_of(lib, unit)
    missing = set(pins) - set(lp)
    if missing: raise SystemExit(f'{ref}: unknown pins {missing}')
    unmapped = set(lp) - set(pins)
    for n in unmapped:
        if not lp[n][2] is None and lib != 'Comparator:LMV393':
            raise SystemExit(f'{ref}: pin {n} not assigned')
    sym = [Sym('symbol'), [Sym('lib_id'), lib], [Sym('at'), x, y, 0], [Sym('unit'), unit],
           [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
           [Sym('dnp'), Sym('no')], [Sym('uuid'), uid()],
           prop('Reference', ref, x + 3, y - 2), prop('Value', val, x + 3, y + 2),
           prop('Footprint', fp, x, y, True), prop('Datasheet', '', x, y, True)]
    for n in lp:
        sym.append([Sym('pin'), n, [Sym('uuid'), uid()]])
    sym.append([Sym('instances'), [Sym('project'), PROJECT, [Sym('path'), '/' + ROOT,
                [Sym('reference'), ref], [Sym('unit'), unit]]]])
    items.append(sym)
    for n, net in pins.items():
        px, py, ang = lp[n]
        pt = (r(x + px), r(y - py))
        if net is None:
            ncs.add(pt)
        else:
            out = (ang + 180) % 360
            prev = labels.get(pt)
            if prev and prev[0] != net:
                raise SystemExit(f'{ref} pin {n}: {net} collides with {prev[0]} at {pt}')
            labels[pt] = (net, out)

flag_n = 0
for net, x, y in FLAGS:
    flag_n += 1
    used.add('power:PWR_FLAG')
    ref = f'#FLG0{flag_n}'
    items.append([Sym('symbol'), [Sym('lib_id'), 'power:PWR_FLAG'], [Sym('at'), x, y, 0], [Sym('unit'), 1],
                  [Sym('exclude_from_sim'), Sym('no')], [Sym('in_bom'), Sym('yes')], [Sym('on_board'), Sym('yes')],
                  [Sym('dnp'), Sym('no')], [Sym('uuid'), uid()],
                  prop('Reference', ref, x, y - 3, True), prop('Value', 'PWR_FLAG', x, y - 4),
                  prop('Footprint', '', x, y, True), prop('Datasheet', '', x, y, True),
                  [Sym('pin'), '1', [Sym('uuid'), uid()]],
                  [Sym('instances'), [Sym('project'), PROJECT, [Sym('path'), '/' + ROOT,
                   [Sym('reference'), ref], [Sym('unit'), 1]]]]])
    labels[(r(x), r(y))] = (net, 90)

for (x, y), (net, ang) in labels.items():
    just = ['left', 'bottom'] if ang in (0, 90) else ['right', 'bottom']
    items.append([Sym('label'), net, [Sym('at'), x, y, ang], eff(justify=just), [Sym('uuid'), uid()]])
for (x, y) in ncs:
    items.append([Sym('no_connect'), [Sym('at'), x, y], [Sym('uuid'), uid()]])

texts = [
    ('USB-SIDE (GND)', 25.4, 17.78), ('ISOLATION BARRIER (U4) ->', 147.32, 17.78),
    ('EBUS-SIDE (GND_ISO = BUS-)', 215.9, 17.78),
    ('eBUS-C6-ISO v0.1 - see DESIGN.md. Values to be verified on the bench.', 25.4, 279.4)]
for t, x, y in texts:
    items.append([Sym('text'), t, [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), x, y, 0],
                  [Sym('effects'), [Sym('font'), [Sym('size'), 2.54, 2.54]], [Sym('justify'), Sym('left')]],
                  [Sym('uuid'), uid()]])
items.append([Sym('polyline'), [Sym('pts'), [Sym('xy'), 210.82, 20.32], [Sym('xy'), 210.82, 266.7]],
              [Sym('stroke'), [Sym('width'), 0.5], [Sym('type'), Sym('dash')]], [Sym('uuid'), uid()]])

libsyms = []
for lib_id in sorted(used):
    s = libsym(lib_id)
    s = [Sym('symbol'), lib_id] + s[2:]
    libsyms.append(s)

doc = [Sym('kicad_sch'), [Sym('version'), 20250114], [Sym('generator'), 'eeschema'],
       [Sym('generator_version'), '9.0'], [Sym('uuid'), ROOT], [Sym('paper'), 'A3'],
       [Sym('title_block'), [Sym('title'), 'eBUS-C6-ISO - isolated eBUS adapter, ESP32-C6'],
        [Sym('date'), '2026-12-06'], [Sym('rev'), '0.4'], [Sym('company'), 'Christian Søgaard'],
        [Sym('comment'), 1, 'github.com/dkcsn/ebus-c6-iso - MIT License']],
       [Sym('lib_symbols')] + libsyms] + items + \
      [[Sym('sheet_instances'), [Sym('path'), '/', [Sym('page'), '1']]], [Sym('embedded_fonts'), Sym('no')]]

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w').write(dump(doc) + '\n')
nets = sorted({n for n, _ in labels.values()})
print(f'wrote {OUT}: {len(P)} symbol units, {len(labels)} labels, {len(ncs)} no-connects, {len(nets)} nets')
print(' '.join(nets))
