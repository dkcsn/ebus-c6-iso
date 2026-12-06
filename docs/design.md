# eBUS-C6-ISO – hardware design

Version **v0.4** (2026-12). The circuit was checked against the ADuM5211 data sheet (Rev. B), the ESP32-C6-MINI-1 data sheet (v1.5) and the eBUS specification V1.3.1. KiCad ERC and DRC pass with 0 errors. **No board has been built or tested yet.**

*Dansk version: [design.da.md](design.da.md)*

## 1. Goals

- A new, open design. It does not copy any existing adapter layout and uses no closed firmware.
- **ESP32-C6-MINI-1** as MCU: WiFi 6, BLE, 802.15.4 and native USB.
- **Galvanic isolation** between the eBUS and the USB/ESP side. The bus-side logic is powered from USB through the isolator's built-in DC-DC converter, so the adapter draws almost nothing from the bus (Class 0).
- Bus front end based on well-known open principles from the FHEM eBUS adapter V2 and esp-ebus: diode bridge, comparator for RX, transistor plus zener for TX.
- Works with [ebusd](https://github.com/john30/ebusd) over TCP, using firmware ported from [esp-ebus-firmware](https://github.com/esp-ebus/esp-ebus-firmware) (GPL-3.0, not part of this repository).

## 2. Block diagram

```
          USB SIDE (GND)                  ┊               eBUS SIDE (GND_ISO = BUS−)
                                          ┊
 USB-C ─ PTC ─ VBUS 5V ─┬─ AMS1117 ─ +3V3 ─► ADuM5211 VDD1 (logic)
                        └────────────────► ADuM5211 VDDP (power)  VISO ─► +3V3_ISO
   │ D+/D− ─ ESD ─ ESP32-C6 GPIO12/13     ┊                                   │
 ESP32-C6 GPIO20 (TX, inverted) ───────►  ┊ ─ VIB→VOB ─► TX_ISO ─► U1B buffer ─► Q1 BC817 ─ Z1 8.2V ─ BUS+
          GPIO21 (RX) ◄─────────────────  ┊ ◄ VOA←VIA ◄─ RX_ISO ◄─ U1A comparator ◄─ divider ◄─ BUS+
                                          ┊
                                          ┊               eBUS A/B ─ TVS ─ diode bridge ─ BUS+ / BUS−
```

## 3. Circuit

### 3.1 USB and 3.3 V (USB side)

| Ref | Part | Function |
|---|---|---|
| J2 | USB-C receptacle (USB 2.0, 16-pin, GCT USB4105) | Power and data |
| R10, R11 | 5.1 kΩ | CC1/CC2 to GND (USB-C sink, 5 V) |
| F1 | PTC 500 mA (1206) | Over-current protection |
| D10 | USBLC6-2SC6 | ESD protection on D+/D− and VBUS |
| U3 | AMS1117-3.3 (SOT-223) | 5 V → 3.3 V, 1 A. 10 µF in, 22 µF out |
| C3, C4 | 100 nF + 10 µF at the ESP 3V3 pin | Decoupling (WiFi current peaks ≈ 350 mA) |

A lower-dropout LDO (AP2112K-3.3, ME6211) is a drop-in alternative.

### 3.2 ESP32-C6-MINI-1

| Signal | GPIO (module pad) | Notes |
|---|---|---|
| USB D− / D+ | GPIO12 / GPIO13 (17/18) | Native USB Serial/JTAG: flashing and logging, no USB-UART chip |
| eBUS RX (UART1 RX) | **GPIO21** (27) | From ADuM5211 VOA (pin 3), not inverted |
| eBUS TX (UART1 TX) | **GPIO20** (26) | To ADuM5211 VIB (pin 4). **UART TX is inverted in firmware** so that idle = low. **10 kΩ pull-down (R14)** keeps it low during boot |
| BOOT button | GPIO9 (23) | To GND, strapping pin |
| RESET | EN (8) | 10 kΩ to 3V3, 1 µF to GND, button to GND |
| RGB status LED | GPIO18 (24) | Via 74AHCT1G125 to a WS2812B-2020 (see 3.7) |

Strapping pins (GPIO4, 5, 8, 9, 15) and the UART0 pins (GPIO16/17) are not used for the bus, so the boot log can never reach the eBUS. GPIO20/21 sit on the module's right-hand edge, facing the isolator, which keeps the traces short. The 5 V supply must deliver ≥ 0.5 A (382 mA peak while transmitting on WiFi).

### 3.3 Isolation: ADuM5211

| Pin | Name | Connection |
|---|---|---|
| 1 | VDD1 (logic, side 1) | **+3V3** (same logic level as the ESP), 100 nF (C13) |
| 9 | VDDP (isoPower supply) | **VBUS 5 V**, 10 µF + 100 nF (C6, C7) close to the pin |
| 2, 5, 6, 10 | GNDP | GND |
| 3 | VOA (output, side 1) | → EBUS_RX (GPIO21) |
| 4 | VIB (input, side 1) | ← EBUS_TX (GPIO20) |
| 8 | PDIS | **GND** (low = DC-DC on, no internal pull) |
| 12 | VISO | +3V3_ISO, 10 µF + 100 nF (C8, C9) |
| 13 | VSEL | Divider **R16 16.9 k** (VISO→VSEL) / **R17 10 k** (VSEL→GND_ISO) → VISO = 1.25 × 26.9/10 = **3.36 V** |
| 17 | VOB (output, iso) | → TX_ISO |
| 18 | VIA (input, iso) | ← RX_ISO |
| 20 | VDD2 (logic, iso) | +3V3_ISO |
| 11, 15, 16, 19 | GNDISO | GND_ISO |
| 7, 14 | NC | – |

- With VDDP fed from 5 V, VISO can supply 30 mA at 3.3 V (20 mA if VDDP were 3.3 V). It also takes load off the LDO.
- **Fail-safe default:** an output goes **low** when its input side is unpowered. That is why TX is inverted: **low = idle = bus released**. The adapter cannot hold the bus down during power-up or reset, or when the ESP side fails.
- 2500 V rms (UL 1577) and 5.3 mm creepage inside the package. The data channels run up to 1 Mbit/s, far more than 2400 baud needs.
- ⚠️ The figures above come from data sheet Rev. B. Compare with the latest revision before you order.
- EMI: isoPower switches at about 125 MHz. Keep the VISO load low and follow ADI AN-0971 if EMC testing is needed.

### 3.4 eBUS input (bus side)

| Ref | Part | Function |
|---|---|---|
| J1 | 2-pole screw terminal, 5.08 mm (Phoenix MKDS 1,5) | eBUS A/B, polarity does not matter |
| D1 | **SMBJ30CA** (bidirectional TVS) | Surge/ESD protection, ahead of the bridge |
| D2–D5 | 4 × B5819W (40 V / 1 A Schottky) | Bridge → BUS+ and BUS− (= GND_ISO) |

eBUS levels (spec V1.3.1): HIGH > 15 V (max 24 V), receiver LOW ≤ 12 V, **transmitter LOW 8–10 V (typ. 9 V)**, 12–15 V undefined, 2400 baud ± 1.2 %.

### 3.5 RX: bus → ESP (U1A, LMV393)

```
BUS+ ── R1 220k ──┬── A ──► U1A IN+        +3V3_ISO ─ R3 18k ─┬─ VREF ─► U1A IN−, U1B IN−
                  R2 22k  ∥ C10 470p                         R4 10k ∥ C11 100n
GND_ISO ──────────┴──────                   GND_ISO ──────────┴──
A ── D6 BAT54S clamp to +3V3_ISO / GND_ISO
U1A OUT ── R5 10k pull-up to +3V3_ISO ──► RX_ISO (ADuM5211 VIA)
U1A OUT ── R6 1M ── A   (hysteresis)
```

- Divider 1/11: 24 V → 2.18 V, 15 V → 1.36 V, 9 V → 0.82 V. That stays inside the LMV393 input range (Vcc − 0.9 V).
- Threshold 3.3 V × 10/28 = **1.18 V ≈ 13.0 V on BUS+ ≈ 13.3–13.6 V at the terminals**. It sits in the middle of the undefined 12–15 V band.
- Hysteresis ≈ 66 mV at node A ≈ **0.7 V on the bus**.
- Filter 20 kΩ × 470 pF ≈ 9.4 µs. The spec allows ≈ 20 µs eBUS→RXD delay.
- Polarity: bus high → RX high = UART idle, so RX needs no inversion.
- Bus load ≈ 85 µA (HIGH) / 37 µA (LOW) → I_Δ ≈ 0.05 mA < 0.307 mA → **Class 0**.

### 3.6 TX: ESP → bus (U1B, BC817-40, zener)

```
TX_ISO (ADuM5211 VOB) ──► U1B IN+      VREF ──► U1B IN−
U1B OUT ── R7 2.2k pull-up ── Q1 base,  R8 10k base–emitter
Q1 BC817-40: E → GND_ISO,  C → Z1 anode
Z1 8.2 V / 1.5 W (1SMA5923B): cathode → BUS+
```

- Firmware inverts UART TX: ESP-IDF `uart_set_line_inverse(UART_NUM_1, UART_SIGNAL_TXD_INV)`.
- Idle: TX low → Q1 off → bus released.
- Bit 0: TX high → Q1 on → BUS+ ≈ 8.3 V → **≈ 9.0–9.2 V at the terminals** (two Schottky drops), which meets the 8–10 V transmitter LOW.
- The current is limited by the boiler's bus supply (50–100 mA). Z1 dissipates at most ≈ 0.8 W during a bit and far less on average.
- RX sees its own echo, which eBUS arbitration requires.

### 3.7 Status LEDs (USB side)

```
GPIO18 ── U5 74AHCT1G125 (VCC = VBUS, OE = GND) ── D11 WS2812B-2020 DIN      VDD = VBUS, 100 nF (C14, C15)
+3V3 ── D12 green LED ── R15 1k ── EBUS_RX        (lights while RX is low)
EBUS_TX ── R18 1k ── D13 orange LED ── GND        (lights while TX is high = transmitting)
```

- The WS2812B needs a data HIGH of 0.7 × VDD (3.5 V at 5 V), which the ESP's 3.3 V output does not reliably reach. The 74AHCT1G125 runs on 5 V and has TTL inputs (VIH 2.0 V), so it shifts 3.3 V up to 5 V cleanly.
- RGB current: ≈ 1 mA quiescent, up to ≈ 36 mA at full white. Dim it to 5–10 % in firmware.
- The RX/TX LEDs load the isolator output and the ESP pin with ≈ 1.3 mA. That is far below what they can drive, and it does not change the bus side or the Class 0 load.
- RX LED: **steady** = no bus voltage (bus not connected or shorted), **flickering** = bus alive, **off** = bus held high without SYN (unusual).

## 4. Power budget

| Side | Load | Current |
|---|---|---|
| Bus side (VISO 3.36 V) | LMV393, dividers, R7, R5, ADuM VDD2 | **≈ 4.3 mA of 30 mA available** |
| From the eBUS | Divider + leakage | **≈ 0.1 mA, I_Δ ≈ 0.05 mA (Class 0)** |
| USB 5 V | ESP32-C6 average / peak | ≈ 80 / 382 mA |
| | ADuM5211 VDDP | ≈ 15 mA |
| | RGB LED (dimmed / full white) + RX/TX LEDs | ≈ 3 / 40 mA |
| | **Recommended supply** | **≥ 2.5 W (5 V / 0.5 A)** |

## 5. Bill of materials

| Qty | Part | Package | Ref |
|---|---|---|---|
| 1 | ESP32-C6-MINI-1 (or -1U with external antenna) | module | U2 |
| 1 | ADuM5211ARSZ | SSOP-20 | U4 |
| 1 | LMV393 dual comparator | SOIC-8 | U1 |
| 1 | AMS1117-3.3 | SOT-223 | U3 |
| 1 | USBLC6-2SC6 | SOT-23-6 | D10 |
| 1 | BC817-40 | SOT-23 | Q1 |
| 1 | Zener 8.2 V 1.5 W (1SMA5923B) | SMA | Z1 |
| 4 | B5819W | SOD-123 | D2–D5 |
| 1 | SMBJ30CA | SMB | D1 |
| 1 | BAT54S | SOT-23 | D6 |
| 1 | PTC 500 mA | 1206 | F1 |
| 1 | USB-C receptacle, 16-pin (GCT USB4105) | SMD/THT | J2 |
| 1 | Screw terminal, 2-pole, 5.08 mm | THT | J1 |
| 2 | Tactile switch TL3342 (BOOT, RESET) | SMD | SW1, SW2 |
| 1 | WS2812B-2020 RGB LED | 2 × 2 mm | D11 |
| 1 | 74AHCT1G125 | SOT-23-5 | U5 |
| 1 | LED 0603 green (RX) | 0603 | D12 |
| 1 | LED 0603 orange (TX) | 0603 | D13 |
| – | R: 220k, 22k, 18k, 16.9k (1 %), 10k ×7, 2.2k, 1k ×2, 1M, 5.1k ×2 | 0603 | |
| – | C: 470 pF, 100 nF ×8, 1 µF, 10 µF ×4, 22 µF | 0603/0805 | |

The machine-generated BOM is [`kicad/ebus-c6-iso-bom.csv`](../kicad/ebus-c6-iso-bom.csv).

## 6. PCB

- **76 × 34 mm, 2 layers**: signals on both layers, with GND and GND_ISO pours on top and bottom. +3V3 and +3V3_ISO are routed as wider traces. Traces are 0.2 mm (0.3–0.5 mm on power and the bus side), vias 0.5/0.25 mm, clearance 0.15 mm. These are standard JLCPCB/PCBWay rules.
- **Isolation gap: 4.8 mm** under the ADuM5211 (x = 37.6–42.4 mm), with no copper on any layer. The width is set by the distance between the package's two pin rows. It is more than enough for functional isolation on a 24 V bus, but it is **not** reinforced isolation.
- There is no stitching capacitor across the barrier. Add a 1–2 nF Y-capacitor if EMC testing requires it.
- The ESP module's **antenna overhangs the board edge** by 5.45 mm, with no copper under it. USB-C is on the left edge. The eBUS terminal is on the right edge, with the TVS and the bridge next to it.
- Fabrication outputs are in [`kicad/fab/`](../kicad/fab/): Gerbers + Excellon (zip), pick-and-place CSV, BOM.

## 7. Firmware

- Starting point: **esp-ebus-firmware** (GPL-3.0, ESP-IDF/PlatformIO), which currently targets the ESP32-C3.
- The port needs: a PlatformIO env `esp32-c6`, the pin mapping UART1 RX = GPIO21 and TX = GPIO20, **TX inversion** (`UART_SIGNAL_TXD_INV`), the RGB status LED on GPIO18 (WS2812B protocol via RMT, e.g. `led_strip`), and a check of the arbitration timing.
- Use with ebusd: `-d ens:<ip>:9999` (enhanced protocol) or `-d <ip>:9999` (raw), depending on the firmware.

## 8. Open points / test plan

1. Compare the ADuM5211 pinout and VSEL divider with the latest data sheet revision.
2. Check the J1 wire-entry direction (it should face the board edge) and the USB-C footprint before ordering.
3. First power-up: use a current-limited lab supply (24 V through 470 Ω ≈ 50 mA, which mimics an eBUS supply) and check RX/TX with a scope **before** you connect the adapter to a boiler.
4. Measure VISO (≈ 3.36 V), the RX threshold (≈ 13.5 V at the terminals) and the TX LOW level (≈ 9 V).
5. Check WiFi range with the board inside the case, mounted on the boiler.
