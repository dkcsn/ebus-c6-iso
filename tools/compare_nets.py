#!/usr/bin/env python3
"""Export netlists of the label and wired schematics and compare connectivity."""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from sexp import parse, find, first
K = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
D = os.path.join(os.path.dirname(__file__), '..', 'kicad')
def nets(sch):
    out = os.path.join(D, '_tmp.net')
    subprocess.run([K, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', out, os.path.join(D, sch)],
                   capture_output=True, check=True)
    t = parse(open(out).read())[0]; os.remove(out)
    res = {}
    for n in find(first(t, 'nets'), 'net'):
        nodes = frozenset(f"{first(x,'ref')[1]}.{first(x,'pin')[1]}" for x in find(n, 'node'))
        res[nodes] = first(n, 'name')[1].lstrip('/')
    return res
a, b = nets('ebus-c6-iso.kicad_sch'), nets('ebus-c6-iso-wired.kicad_sch')
only_a = [(a[k], sorted(k)) for k in a if k not in b]
only_b = [(b[k], sorted(k)) for k in b if k not in a]
if not only_a and not only_b:
    print(f'IDENTICAL connectivity: {len(a)} nets')
else:
    print('label version only:'); [print('  ', n, k) for n, k in only_a]
    print('wired version only:'); [print('  ', n, k) for n, k in only_b]
    sys.exit(1)
