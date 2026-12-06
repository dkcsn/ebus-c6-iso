# eBUS-C6-ISO – isoleret eBUS-adapter med ESP32-C6

Status: **v0.4 (2026-12)**, 2-lags print. Tjekket mod databladene (ADuM5211 Rev. B, ESP32-C6-MINI-1 v1.5, eBUS-spec V1.3.1). KiCad: ERC og DRC giver 0 fejl. Intet er bygget eller testet.

*English version: [design.md](design.md)*

## 1. Mål

- Nyt design. Ingen kopi af Shield C6 og ingen lukket firmware.
- **ESP32-C6-MINI-1** som MCU med WiFi og native USB.
- **Galvanisk isolation** mellem eBUS og USB/ESP. Bus-siden får strøm fra USB via isoleret DC-DC, så adapteren næsten ikke trækker strøm fra bussen.
- Frontend efter det åbne princip fra adapter V2 (chons, GPL) og esp-ebus (danman): diodebro, komparator til RX, transistor med 8,2 V zener til TX.
- Virker med ebusd over TCP og med firmware porteret fra [esp-ebus-firmware](https://github.com/esp-ebus/esp-ebus-firmware) (GPL-3.0).

## 2. Blokdiagram

```
            USB-SIDE (GND)                 ┊                EBUS-SIDE (GND_ISO = BUS−)
                                           ┊
 USB-C ─ PTC ─ VBUS 5V ─┬─ AMS1117 ─ +3V3 ─► ADuM5211 VDD1 (logik)
                        └────────────────► ADuM5211 VDDP (strøm)   VISO ─► +3V3_ISO
   │ D+/D− ─ ESD ─ ESP32-C6 GPIO12/13      ┊                                    │
   │                                       ┊                                    │
 ESP32-C6 GPIO20 (TX, inverteret) ──────►  ┊ ─ VIB→VOB ─► TX_ISO ─► U1B buffer ─► Q1 BC817 ─ Z1 8,2V ─ BUS+
          GPIO21 (RX) ◄──────────────────  ┊ ◄ VOA←VIA ◄─ RX_ISO ◄─ U1A komparator ◄─ deler ◄─ BUS+
                                           ┊
                                           ┊                eBUS A/B ─ TVS ─ diodebro ─ BUS+ / BUS−
```

## 3. Kredsløb i detaljer

### 3.1 USB og 3,3 V (USB-siden)

| Ref | Del | Funktion |
|---|---|---|
| J2 | USB-C receptacle (USB 2.0, 16-pin) | Strøm og data |
| R10, R11 | 5,1 kΩ | CC1/CC2 til GND (USB-C sink, 5 V) |
| F1 | PTC 500 mA (1206) | Overstrøm |
| D10 | USBLC6-2SC6 | ESD på D+/D− og VBUS |
| U3 | AMS1117-3.3 (SOT-223) | 5 V → 3,3 V, 1 A. C: 10 µF ind, 22 µF ud |
| C | 100 nF + 10 µF ved ESP's 3V3-ben | Afkobling (WiFi-strømspidser ~350 mA) |

AMS1117 er valgt, fordi den sidder på det scannede print. En LDO med lavere dropout (fx AP2112K-3.3 eller ME6211) er et fint alternativ.

### 3.2 ESP32-C6-MINI-1

| Signal | GPIO | Bemærkning |
|---|---|---|
| USB D− / D+ | GPIO12 / GPIO13 | Native USB-Serial/JTAG. Flash og log, ingen USB-chip |
| eBUS RX (UART1 RX) | **GPIO21** (pad 27) | Fra ADuM5211 VOA (pin 3), ikke inverteret |
| eBUS TX (UART1 TX) | **GPIO20** (pad 26) | Til ADuM5211 VIB (pin 4). **UART TX inverteres i firmwaren**, så hvile = lav. **10 kΩ pull-down (R14)** holder den lav under boot |
| BOOT-knap | GPIO9 | Til GND, strapping-ben |
| RESET | EN | 10 kΩ til 3V3 + 1 µF til GND + knap til GND |
| RGB-status-LED | GPIO18 | Via 74AHCT1G125 til en WS2812B-2020 (se 3.7) |

Undgå strapping-benene GPIO4, 5, 8, 9 og 15 og UART0-benene GPIO16/17 til eBUS. Boot-loggen på UART0 må ikke ende på bussen. ✅ Tjekket: GPIO20/21 er frie ben (pad 26/27, på modulets højre side mod isolatoren, så sporene bliver korte), GPIO18 er fri (pad 24), og GPIO10/11 findes ikke på modulet. Strømforsyningen skal kunne levere ≥ 0,5 A (382 mA top ved TX).

### 3.3 Isolation: ADuM5211 (tjekket mod databladet, Rev. B)

| Pin | Navn | Forbindelse |
|---|---|---|
| 1 | VDD1 (logik side 1) | **+3V3** (logikniveau = ESP), 100 nF (C13) |
| 9 | VDDP (isoPower-forsyning) | **VBUS 5 V**, 10 µF + 100 nF (C6, C7) ≤ 2 mm fra benet |
| 2, 5, 6, 10 | GNDP | GND |
| 3 | VOA (ud, side 1) | → EBUS_RX (ESP GPIO21) |
| 4 | VIB (ind, side 1) | ← EBUS_TX (ESP GPIO20) |
| 8 | PDIS | **GND** (lav = DC-DC tændt; ingen intern pull) |
| 12 | VISO | +3V3_ISO, 10 µF + 100 nF (C8, C9) |
| 13 | VSEL | Deler: **R16 16,9k** (VISO→VSEL) / **R17 10k** (VSEL→GND_ISO) → VISO = 1,25 × 26,9/10 = **3,36 V** |
| 17 | VOB (ud, iso) | → TX_ISO |
| 18 | VIA (ind, iso) | ← RX_ISO |
| 20 | VDD2 (logik iso) | +3V3_ISO |
| 11, 15, 16, 19 | GNDISO | GND_ISO |
| 7, 14 | NC | Ikke forbundet |

- **VDDP fra 5 V giver 30 mA (100 mW) på VISO ved 3,3 V.** Fra 3,3 V kun 20 mA. Det aflaster også LDO'en.
- **Default-niveau:** en udgang går **lav**, hvis indgangssiden er uden strøm (og efter ca. 6,4 µs uden refresh). Derfor er TX-signalet vendt om, så **lav = hvile = bussen fri**. Adapteren kan ikke holde bussen nede ved opstart, ved reset eller hvis ESP-siden falder ud.
- 2500 V rms (UL 1577), clearance og creepage 5,3 mm i huset, 1 Mbps i ARSZ-versionen. Det er rigeligt til 2400 baud.
- ⚠️ Rev. G (den nyeste) var ikke tilgængelig, så tallene stammer fra Rev. B. Sammenlign med Rev. G før bestilling.
- EMI: isoPower skifter ved 125 MHz. Hold VISO-belastningen lav, og følg ADI AN-0971, hvis der skal laves EMC-test.

### 3.4 eBUS-indgang (bus-siden)

| Ref | Del | Funktion |
|---|---|---|
| J1 | 2-polet skrueklemme 5,08 mm | eBUS A/B, polaritet ligegyldig |
| D1 | **SMBJ30CA** (bidirektionel TVS) | Overspænding/ESD, før broen (polariteten er ukendt) |
| D2–D5 | 4× B5819W (40 V/1 A Schottky) | Diodebro → BUS+ og BUS− (= GND_ISO) |

eBUS-spec V1.3.1: HIGH > 15 V (maks. 24 V), LOW ≤ 12 V for modtageren. **Sender-LOW skal ligge på 8–10 V (typisk 9 V).** 12–15 V er udefineret. 2400 baud ± 1,2 %. Spec'en kræver ikke uafhængig polaritet direkte, men referencekredsløbet med isolation bruger en diodebro.

### 3.5 RX: bus → ESP (U1A, LMV393)

```
BUS+ ── R1 220k ──┬── A ──► U1A IN+        +3V3_ISO ─ R3 18k ─┬─ B ─► U1A IN−, U1B IN−
                  R2 22k                                      R4 10k + C 100nF
                  │  C10 470p                                   │
GND_ISO ──────────┴───────                  GND_ISO ──────────┴──
A ── D6 BAT54S klemme til +3V3_ISO/GND_ISO
U1A OUT ── R5 10k pull-up til +3V3_ISO ──► RX_ISO (ADuM5211 kanal B ind)
U1A OUT ── R6 1M ── A   (hysterese)
```

Beregning:

- Deler 220k/22k = 1/11: 24 V → 2,18 V, 15 V → 1,36 V, 9 V → 0,82 V. Holder sig under LMV393's indgangsområde (Vcc − 0,9 V ≈ 2,4 V).
- Reference 3,3 V × 10/(10+18) = **1,18 V ≈ 13,0 V på BUS+ ≈ 13,3–13,6 V på klemmerne**. Det ligger i spec'ens udefinerede bånd (12–15 V), tæt på spec'ens reference på ca. 13,6 V.
- Hysterese: 3,3 V × 20k/1M ≈ 66 mV på node A ≈ **0,7 V på bussen**.
- Filter 20 kΩ × 470 pF ≈ 9,4 µs. Spec'en tillader højst ca. 20 µs forsinkelse eBUS→RXD.
- Polaritet: bus høj → OUT høj → RX høj = UART i hvile. Der skal ikke inverteres i firmwaren.
- Strøm fra bussen: ≈ 20 V / 242 kΩ ≈ **85 µA** (HIGH) mod ≈ 37 µA (LOW). I_Δ ≈ 0,05 mA er under grænsen på 0,307 mA, så adapteren er **Class 0**.

### 3.6 TX: ESP → bus (U1B, BC817-40, zener)

```
TX_ISO (ADuM5211 VOB) ──► U1B IN+      VREF (1,18 V) ──► U1B IN−
U1B OUT ── R7 2,2k pull-up til +3V3_ISO
U1B OUT ──────────────────────── Q1 base,  R8 10k base–emitter
Q1 BC817-40: E → GND_ISO,  C → Z1 anode
Z1 8,2 V / 1,5 W (1SMA5923B): katode → BUS+
```

- **Firmwaren inverterer UART TX** (ESP-IDF `uart_set_line_inverse(UART_NUM_1, UART_SIGNAL_TXD_INV)`).
- Hvile: TX = lav → TX_ISO lav → U1B OUT lav → Q1 slukket → bussen er fri. Det samme sker, hvis ADuM5211's indgangsside er uden strøm, fordi udgangen så defaulter til lav.
- Bit 0: TX = høj → OUT bliver høj via R7 → Ib ≈ 1,2 mA → Q1 leder → BUS+ ≈ 8,2 V + Vce(sat) ≈ 8,3 V. **På klemmerne ≈ 9,0–9,2 V** med broens to Schottky-fald. Det opfylder sender-LOW 8–10 V.
- Strømmen begrænses af bus-forsyningen (spec: 50–100 mA kortslutningsstrøm). Z1 afsætter maks. 8,2 V × 100 mA ≈ 0,82 W i en bit, gennemsnittet er langt lavere. 1,5 W SMA giver margin.
- RX ser sit eget ekko, og det kræver eBUS-arbitreringen.

### 3.7 Status-LED'er (USB-siden)

```
GPIO18 ── U5 74AHCT1G125 (VCC = VBUS, OE = GND) ── D11 WS2812B-2020 DIN      VDD = VBUS, 100 nF (C14, C15)
+3V3 ── D12 grøn LED ── R15 1k ── EBUS_RX          (lyser når RX er lav)
EBUS_TX ── R18 1k ── D13 orange LED ── GND          (lyser når TX er høj = sender)
```

- WS2812B kræver data-HIGH på 0,7 × VDD (3,5 V ved 5 V), og det når ESP'ens 3,3 V ikke sikkert. 74AHCT1G125 kører på 5 V med TTL-indgange (VIH 2,0 V), så den løfter 3,3 V rent til 5 V.
- RGB-strøm: ca. 1 mA i hvile og op til ca. 36 mA ved fuld hvid. Dæmp til 5–10 % i firmwaren.
- RX/TX-LED'erne belaster isolatorudgangen og ESP-benet med ca. 1,3 mA. Det er langt under, hvad de kan levere, og det ændrer intet på bussiden eller Class 0-belastningen.
- RX-LED: **konstant** = ingen busspænding (ikke tilsluttet eller kortsluttet), **flimrer** = bussen lever, **slukket** = bussen holdes høj uden SYN (usædvanligt).

## 4. Strømbudget

| Side | Forbruger | Strøm |
|---|---|---|
| Bus-side (VISO 3,36 V) | LMV393 | ~0,2 mA |
| | R3/R4, R16/R17 | 0,24 mA |
| | R7 (U1B OUT lav i hvile) | 1,5 mA |
| | R5 (når RX er lav) | 0,33 mA |
| | ADuM5211 VDD2 | ~2 mA |
| | **I alt** | **≈ 4,3 mA af 30 mA mulige** |
| Fra eBUS | Deler + lækstrøm | **≈ 0,1 mA, I_Δ ≈ 0,05 mA (Class 0)** |
| USB 5 V | ESP32-C6 (gennemsnit / top) | ~80 / 382 mA |
| | ADuM5211 VDDP (tomgang 3,2 mA + last ved ~24 % virkningsgrad) | ~15 mA |
| | RGB-LED (dæmpet / fuld hvid) + RX/TX-LED'er | ~3 / 40 mA |
| | **Anbefalet lader** | **≥ 2,5 W (5 V/0,5 A)** |

## 5. Stykliste (BOM, første version)

| Antal | Del | Hus | Ref |
|---|---|---|---|
| 1 | ESP32-C6-MINI-1 (eller -1U med ekstern antenne) | Modul | U2 |
| 1 | ADuM5211 (ARSZ) | SSOP-20 | U4 |
| 1 | LMV393 dual komparator | SOIC-8 / VSSOP-8 | U1 |
| 1 | AMS1117-3.3 | SOT-223 | U3 |
| 1 | USBLC6-2SC6 | SOT-23-6 | D10 |
| 1 | BC817-40 | SOT-23 | Q1 |
| 1 | Zener 8,2 V 1,5 W (1SMA5923B) | SMA | Z1 |
| 4 | B5819W | SOD-123 | D2–D5 |
| 1 | SMBJ30CA | SMB | D1 |
| 1 | BAT54S | SOT-23 | D6 |
| 1 | PTC 500 mA | 1206 | F1 |
| 1 | USB-C receptacle 16-pin | SMD | J2 |
| 1 | Skrueklemme 2-polet 5,08 mm | THT | J1 |
| 2 | Tactile switch (BOOT, RESET) | SMD | SW1, SW2 |
| 1 | WS2812B-2020 RGB-LED | 2 × 2 mm | D11 |
| 1 | 74AHCT1G125 | SOT-23-5 | U5 |
| 1 | LED 0603 grøn (RX) | 0603 | D12 |
| 1 | LED 0603 orange (TX) | 0603 | D13 |
| — | R: 220k, 22k, 18k, 16,9k (1 %), 10k ×7, 2,2k, 1k ×2, 1M, 5,1k ×2 | 0603 | |
| — | C: 470 pF, 100 nF ×8, 1 µF, 10 µF ×4, 22 µF | 0603/0805 | |

Den fulde, maskingenererede stykliste ligger i `kicad/ebus-c6-iso-bom.csv`.

## 6. Print og layout

- **76 × 34 mm, 2 lag**: signaler på begge lag og GND- og GND_ISO-pour på top og bund. +3V3 og +3V3_ISO er routet som bredere spor. Spor 0,2 mm (0,3–0,5 mm på forsyning og bussiden), vias 0,5/0,25 mm, clearance 0,15 mm. Det er JLCPCB/PCBWay's standardregler og billigste klasse.
- **Isolationsspalte 4,8 mm** under ADuM5211 (x = 37,6–42,4 mm). Den er en keepout på alle lag: ingen spor, vias eller pour. Bredden er sat af afstanden mellem chippens to benrækker, så spalten kan ikke blive bredere. Det er rigeligt til eBUS (24 V, funktionel isolation), men det er **ikke** forstærket isolation.
- Der er **ingen stitching-kapacitans** over barrieren (planerne overlapper ikke). Tilføj en 1–2 nF Y-kondensator, hvis EMI-test kræver det.
- ESP32-C6-MINI-1 sidder i øverste venstre hjørne med **antennedelen ud over printkanten** (intet kobber under antennen). USB-C sidder på venstre kant, eBUS-klemmen på højre kant med diodebroen lige ved.
- Tjekket: DRC 0 fejl, 0 manglende forbindelser og skema-paritet OK. De eneste 2 advarsler er modulets silketryk over printkanten ved antennen, og det er meningen.
- Produktionsfiler: `kicad/fab/ebus-c6-iso-gerber.zip` (Gerber + Excellon), `ebus-c6-iso-pos.csv` (pick & place), `ebus-c6-iso-bom.csv`.

## 7. Firmware

- Udgangspunkt: **esp-ebus-firmware** (GPL-3.0, ESP-IDF/PlatformIO). Den understøtter i dag kun ESP32-C3.
- Port til C6: nyt PlatformIO-env `esp32-c6`, ben-mapping (UART1 RX = GPIO21, TX = GPIO20), **TX-inversion** (`UART_SIGNAL_TXD_INV`), RGB-status-LED på GPIO18 (WS2812B-protokol via RMT, fx `led_strip`), tjek af timing og interrupts i arbitreringskoden.
- Brug med ebusd: `-d ens:<ip>:9999` (enhanced) eller `-d <ip>:9999` (raw), alt efter hvad firmwaren tilbyder.
- John30's ebusd-esp32-firmware bruges **ikke**. Den er lukket og bundet til hans print.

## 8. Åbne punkter

1. ✅ ADuM5211: ben-layout, VSEL-deler, PDIS, default-niveau og VISO-budget er tjekket (Rev. B). ⚠️ Sammenlign med Rev. G.
2. ✅ ESP32-C6-MINI-1: GPIO20/21/18 er frie. KiCad-symbolet og -footprintet passer til databladets tabel 3-1.
3. ✅ eBUS-spec V1.3.1: tærskel, sender-LOW, Class 0 og forsinkelse er indarbejdet.
4. Antenne-keepout: modulets antennedel uden for printkanten (≤ 1 mm), intet kobber under antennen på noget lag, ≥ 15 mm til kabinet.
5. Test af første print: strømbegrænset laboratorieforsyning (24 V via 470 Ω ≈ 50 mA, ligesom en eBUS-forsyning) og et oscilloskop på RX/TX, før printet kommer på kedlen.
6. Licens: **MIT** (se `LICENSE`). Designet bygger kun på principper fra V2/esp-ebus og spec'ens referencekredsløb, ikke på deres layout.
