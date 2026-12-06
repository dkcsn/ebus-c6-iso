# eBUS-C6-ISO

**Open-source, galvanically isolated eBUS adapter with an ESP32-C6 (WiFi), made for ebusd.**

![PCB top view](docs/images/pcb-top.png)

eBUS-C6-ISO connects heating systems that speak **eBUS** (Vaillant, Saunier Duval, Bulex, Wolf, Kromschröder and others) to your network. Paired with [ebusd](https://github.com/john30/ebusd), it lets you read and write values such as flow temperature, the heating curve, d.0xx diagnostic parameters and error codes from Home Assistant, Fibaro HC3, Node-RED, MQTT and similar systems.

It is a new design, made because popular adapters such as the Shield C6 are discontinued. The whole project is open: schematic, PCB, enclosure and the scripts that generate them.

*Dansk: [README.da.md](README.da.md)*

> **Status: v0.4, untested.** The design passes KiCad ERC/DRC and was checked against the data sheets and the eBUS specification, but no board has been built yet. Build it at your own risk, and see the [test plan](docs/design.md#8-open-points--test-plan).

---

## Features

- **ESP32-C6-MINI-1**: WiFi 6 (2.4 GHz), BLE 5 and 802.15.4. **Native USB-C** for flashing and logging, with no USB-UART chip. Updates over the air (OTA) once installed.
- **Galvanic isolation (ADuM5211, 2.5 kV rms)** between the eBUS and USB/WiFi. Your laptop, the USB charger and the boiler never share ground, so there are no ground loops.
- **Bus side powered through the isolator** (isoPower DC-DC). The adapter draws only ≈ 0.1 mA from the eBUS (**Class 0**).
- **Spec-compliant levels** (eBUS V1.3.1): RX threshold ≈ 13.5 V with hysteresis, TX LOW ≈ 9 V with an 8.2 V zener.
- **Polarity-free** bus terminal (diode bridge) with **TVS surge protection**.
- **Fail-safe TX**: if the ESP side resets or loses power, the isolator outputs go low and the bus is released. The adapter can never hold the bus down.
- **Cheap to make**: 2-layer PCB, 76 × 34 mm, standard JLCPCB/PCBWay rules. All parts are common.
- **Status LEDs**: one **RGB LED** (WS2812B-2020) for WiFi/ebusd/bus status set by firmware, plus **RX and TX activity LEDs** driven directly by the bus signals. They work even without firmware.
- **3D-printable enclosure** with **magnets**, so it sticks to the boiler's steel casing. It has light pipes for the three LEDs.

## How it works

```
 USB-C 5V ──► LDO 3.3V ──► ESP32-C6 ──UART──► ADuM5211 ──► comparator / transistor ──► eBUS (15–24 V)
                └──────────── 5V ──────────► isoPower ──► 3.3V_ISO (bus-side logic)
              │◄──────── USB side (GND) ────────┤ 4.8 mm gap ├───── eBUS side (GND_ISO) ─────►│
```

- **Receive:** a 1:11 divider and an LMV393 comparator detect bus HIGH/LOW. The isolator passes the signal to UART1 RX on **GPIO21**.
- **Transmit:** UART1 TX on **GPIO20** (inverted in firmware, so idle = low) drives a BC817 through the isolator. The transistor pulls the bus down to ≈ 9 V through an 8.2 V zener. The boiler's current-limited bus supply sets the current.
- **Power:** always from **USB-C (5 V, ≥ 0.5 A)**. The eBUS itself is only used as a signal.

Full circuit description, calculations, power budget and BOM: **[docs/design.md](docs/design.md)**.

## Status LEDs

| LED | Driven by | Shows |
|---|---|---|
| **RGB** (D11, WS2812B-2020) | Firmware, GPIO18 → 74AHCT1G125 level shifter → LED on 5 V | WiFi, ebusd and bus state as colours (see below), dimmable |
| **RX** green (D12) | Hardware: lights while EBUS_RX is low | **Steady** = no bus voltage, **flickering** = bus alive (the boiler sends SYN bytes all the time), **off** = bus held high |
| **TX** orange (D13) | Hardware: lights while EBUS_TX is high | Flashes when the adapter transmits |

| Colour (suggested) | Meaning |
|---|---|
| Blue, blinking | Booting / connecting to WiFi |
| Blue, steady | WiFi OK, no ebusd client |
| Green, steady | ebusd connected, bus OK |
| Green, short flash | Telegram sent or received |
| Yellow | No bus voltage or bus errors |
| Red | Error (no WiFi after timeout, arbitration errors) |
| Purple | OTA update running |

## Schematic

[![Schematic](docs/images/schematic.png)](kicad/ebus-c6-iso-wired.pdf)

Click the image for the full-resolution PDF.

| File | Contents |
|---|---|
| [`kicad/ebus-c6-iso-wired.pdf`](kicad/ebus-c6-iso-wired.pdf) | Schematic with wires between all parts (easiest to read) |
| [`kicad/ebus-c6-iso.pdf`](kicad/ebus-c6-iso.pdf) | Project schematic, connections made with net labels |
| [`kicad/ebus-c6-iso.kicad_sch`](kicad/ebus-c6-iso.kicad_sch) | KiCad source (open `kicad/ebus-c6-iso.kicad_pro`) |
| [`kicad/ebus-c6-iso-pcb.pdf`](kicad/ebus-c6-iso-pcb.pdf) | PCB layers, one page per layer |

## Repository layout

| Path | Contents |
|---|---|
| [`docs/design.md`](docs/design.md) | Hardware design: circuit, calculations, BOM, PCB notes, test plan |
| [`kicad/`](kicad/) | KiCad 10 project: schematic, PCB, PDFs, BOM, 3D renders |
| [`kicad/fab/`](kicad/fab/) | Ready-to-order fabrication files: Gerber zip, drill, pick-and-place, BOM |
| [`enclosure/`](enclosure/) | 3D-printable case with magnet pockets: STL + parametric OpenSCAD source |
| [`tools/`](tools/) | Python scripts that generate the schematic, place and route the PCB |

## Ordering the PCB

1. Upload [`kicad/fab/ebus-c6-iso-gerber.zip`](kicad/fab/) to JLCPCB, PCBWay or a similar fab.
2. The default options work: 2 layers, 1.6 mm FR-4, HASL (lead-free) or ENIG, any colour.
3. Optional: order a **stencil** if you will solder the SMD parts yourself. The ADuM5211 has a 0.65 mm pin pitch.
4. For assembly (PCBA), use `ebus-c6-iso-bom.csv` and `ebus-c6-iso-pos.csv`. Check the rotations in the fab's preview.

Rough price (December 2026): 5 bare boards ≈ 2 USD plus shipping and VAT.

## Assembly

- Solder the SMD parts first, then the USB-C connector and the screw terminal. Hot air or a hotplate works well for the ESP module's exposed pad.
- The **antenna** of the ESP32-C6-MINI-1 must overhang the board edge as drawn. Do not put metal near it.
- First power-up: USB only, no bus. Check that +3V3 ≈ 3.3 V and +3V3_ISO ≈ 3.36 V.
- Then connect a **current-limited** 24 V test supply (24 V through 470 Ω) to the terminal and check RX/TX with a scope **before** you connect the adapter to a real boiler.

## Flashing

The ESP32-C6 has built-in USB Serial/JTAG. Plug in USB-C and use `esptool.py`, PlatformIO or ESPHome. The chip enters download mode automatically.

If the USB port does not show up (crashed firmware): hold **BOOT**, tap **RST**, release BOOT. In the enclosure, press the buttons with a paper clip.

## Firmware

This repository contains **hardware only**. Suggested firmware:

- **[esp-ebus-firmware](https://github.com/esp-ebus/esp-ebus-firmware)** (GPL-3.0). It needs a small port to the ESP32-C6:
  - UART1 **RX = GPIO21**, **TX = GPIO20**
  - **invert TX**: `uart_set_line_inverse(UART_NUM_1, UART_SIGNAL_TXD_INV)`
  - RGB status LED (WS2812B protocol) on **GPIO18**, for example ESP-IDF `led_strip` or ESPHome `esp32_rmt_led_strip`. RX/TX LEDs need no code
- Then run **ebusd** on your server or Home Assistant add-on:
  ```bash
  ebusd -d ens:<adapter-ip>:9999 --scanconfig
  ```
  Use `ens:` (enhanced protocol) or plain `<ip>:9999` (raw), depending on what the firmware provides.

## Enclosure

[`enclosure/`](enclosure/) contains a two-part case (≈ 81 × 44 × 24 mm) with four pockets for **Ø10 × 3 mm neodymium magnets**. It holds the PCB without mounting holes, has openings for USB-C and the eBUS wires, screwdriver holes for the terminal, pinholes for BOOT/RST and windows with printable light pipes for the RGB, RX and TX LEDs. Print it in PETG or ASA. See [enclosure/README.md](enclosure/README.md).

![Enclosure](docs/images/enclosure.png)

## Safety and disclaimer

- The eBUS is a low-voltage bus (≤ 24 V), but the adapter is connected to your heating system. Do not open the boiler's mains compartment. If you are unsure, ask a qualified installer.
- Writing wrong values to a boiler can affect heating, hot water or safety functions. Only change parameters you understand.
- The isolation provides **functional isolation**, not reinforced isolation for mains voltages.
- This project is not affiliated with Vaillant or any other manufacturer, or with the eBUS organisation. All trademarks belong to their owners.

## Credits

- [ebusd](https://github.com/john30/ebusd) by john30: the eBUS daemon this adapter is made for.
- The FHEM eBUS adapter V2 and [esp-ebus](https://github.com/esp-ebus): the open bus front-end principles (bridge, comparator, zener TX) this design builds on. No layout or firmware was copied.
- eBUS specification V1.3.1 (eBUS Interest Group).
- KiCad symbol, footprint and 3D-model libraries (CC-BY-SA 4.0 with the KiCad library exception).

Designed by **Christian Søgaard**, 2026.

## License

[MIT](LICENSE) © 2026 Christian Søgaard. The license covers everything in this repository: hardware design files, documentation, enclosure and scripts.
