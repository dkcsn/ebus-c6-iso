# Enclosure (3D print, magnetic mount)

*Dansk: [README.da.md](README.da.md)*

| File | Contents |
|---|---|
| `ebus-c6-iso-base.stl` | Base with 4 magnet pockets, a USB-C opening (left end) and a slot for the eBUS wires (right end) |
| `ebus-c6-iso-lid.stl` | Lid, already flipped top-down for printing |
| `ebus-c6-iso-lightpipes.stl` | 3 light pipes for the RGB, RX and TX LEDs (print in clear/transparent PETG) |
| `ebus-c6-iso-case.scad` | Parametric OpenSCAD source. Edit the parameters at the top and export again |

Outside dimensions are about **81 × 44 × 24 mm**. One long side has 6 mm extra room for the ESP antenna, which overhangs the PCB edge next to the ESP module (the corner above the USB-C end).

![Enclosure](../docs/images/enclosure.png)

## Printing
- Use **PETG or ASA**. A boiler gets warm, and PLA softens at about 55 °C.
- 0.2 mm layers, 3 perimeters, 20 % infill. No supports are needed (the USB-C opening is a short 13 mm bridge).
- Print the base upright and the lid top-down, as the STL is oriented.

## Assembly
1. Glue 4 × **Ø10 × 3 mm neodymium magnets (N42/N52)** into the pockets under the base with epoxy or CA glue. They sit directly on the steel and give about 4 × 2 kg of pull.
2. Drop the PCB into the base. It rests on a ledge and 6 support pins. The PCB has no mounting holes, so 6 pins in the lid press it down on component-free spots.
3. Press the lid on. An inner lip with 4 small snap bumps holds it. Use the notch on the long side to pry it open.
4. Feed the eBUS wires through the slot in the right end. Tighten the terminal screws through the two holes in the lid. Polarity does not matter.
5. Press RST and BOOT with a paper clip.
6. **LEDs:** push the three light pipes into the RGB, RX and TX windows from inside the lid before you close it. The collar under the lid ceiling holds them, and the lower end sits just above each LED. Without light pipes the LEDs are still visible straight through the holes.

## Mounting on the boiler
- Check with a magnet that the casing is steel. Some fronts are plastic or aluminium; use double-sided tape or cable ties there.
- **WiFi:** metal right behind the antenna weakens the signal. Mount the box with the **antenna side (the long side by the ESP module, nearest the USB-C end) facing up or past the edge of the panel**, and keep it at least 15 mm from other metal. Do not mount the box inside the boiler's front cover.
- Keep it away from hot pipes and the flue. PETG handles about 70 °C.
- Add strain relief: tie the cable down just outside the box.

## Fit
All dimensions come from the KiCad 3D models of the PCB. J1 is the tallest part (about 13.8 mm above the board), and its wire entries face the right edge. USB-C overhangs the left edge by 0.58 mm. Check the fit with your first print and adjust `gap`, `lip_clr` and `top_clr` in the SCAD file if needed.
