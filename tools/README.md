# Generator scripts

| Script | What it does |
|---|---|
| `gen_sch.py` | **Master netlist.** Writes `kicad/ebus-c6-iso.kicad_sch` (net labels on every pin) |
| `gen_sch_wired.py` | Writes the same circuit as `ebus-c6-iso-wired.kicad_sch` with wires drawn by a small router |
| `compare_nets.py` | Exports both netlists with `kicad-cli` and checks that they are identical |
| `gen_pcb.py` | Builds `ebus-c6-iso.kicad_pcb`: outline, layer stack, rules, placement, isolation keepout, copper pours, silkscreen (run with KiCad's Python) |
| `route_pcb.py` | Grid A* autorouter with rip-up and retry. Routes every net and fills the zones (run with KiCad's Python) |
| `sexp.py` | Minimal S-expression parser and writer for KiCad files |

See [`../kicad/README.md`](../kicad/README.md#regenerating) for the order to run them in.
