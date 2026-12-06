# eBUS-C6-ISO

**Open source, galvanisk isoleret eBUS-adapter med ESP32-C6 (WiFi), lavet til ebusd.**

![Printet set fra toppen](docs/images/pcb-top.png)

eBUS-C6-ISO forbinder varmeanlæg med **eBUS** (Vaillant, Saunier Duval, Bulex, Wolf, Kromschröder m.fl.) til dit netværk. Sammen med [ebusd](https://github.com/john30/ebusd) kan du læse og skrive værdier som fremløbstemperatur, varmekurve, d.0xx-parametre og fejlkoder fra Home Assistant, Fibaro HC3, Node-RED, MQTT og lignende.

Designet er nyt og lavet, fordi populære adaptere som Shield C6 er udgået. Hele projektet er åbent: diagram, print, kasse og de scripts, der genererer dem.

*English: [README.md](README.md)*

> **Status: v0.4, ikke testet.** Designet består KiCads ERC og DRC og er tjekket mod databladene og eBUS-specifikationen, men der er ikke bygget noget print endnu. Byg det på eget ansvar, og følg [testplanen](docs/design.da.md#8-åbne-punkter).

---

## Egenskaber

- **ESP32-C6-MINI-1**: WiFi 6 (2,4 GHz), BLE 5 og 802.15.4. **Native USB-C** til flash og log uden USB-UART-chip. Opdatering over WiFi (OTA), når den er monteret.
- **Galvanisk isolation (ADuM5211, 2,5 kV rms)** mellem eBUS og USB/WiFi. Bærbar, lader og kedel deler aldrig jord, så der opstår ingen jordsløjfer.
- **Bus-siden får strøm gennem isolatoren** (isoPower DC-DC). Adapteren trækker kun ca. 0,1 mA fra eBUS (**Class 0**).
- **Niveauer efter specifikationen** (eBUS V1.3.1): RX-tærskel ca. 13,5 V med hysterese, TX-LOW ca. 9 V med en 8,2 V zener.
- **Polaritetsfri** busklemme (diodebro) med **TVS-overspændingsbeskyttelse**.
- **Fail-safe TX**: Hvis ESP-siden genstarter eller mister strømmen, går isolatorens udgange lave, og bussen slippes. Adapteren kan aldrig holde bussen nede.
- **Billig at lave**: 2-lags print på 76 × 34 mm med JLCPCB/PCBWay-standardregler. Alle dele er almindelige.
- **Status-LED'er**: én **RGB-LED** (WS2812B-2020), som firmwaren styrer og som viser WiFi, ebusd og bus. Dertil **RX- og TX-aktivitets-LED'er**, der styres direkte af bussignalerne, så de virker også uden firmware.
- **3D-printbar kasse** med **magneter**, så den kan sidde på kedlens stålplade. Den har lysledere til de tre LED'er.

## Sådan virker den

- **Modtag:** En deler (1:11) og en LMV393-komparator registrerer, om bussen er høj eller lav. Isolatoren sender signalet videre til UART1 RX på **GPIO21**.
- **Send:** UART1 TX på **GPIO20** (inverteret i firmwaren, så hvile = lav) styrer en BC817 gennem isolatoren. Transistoren trækker bussen ned til ca. 9 V via en 8,2 V zener. Kedlens strømbegrænsede bus-forsyning bestemmer strømmen.
- **Strøm:** altid fra **USB-C (5 V, ≥ 0,5 A)**. Selve eBUS bruges kun som signal.

Fuld kredsløbsbeskrivelse, beregninger, strømbudget og stykliste: **[docs/design.da.md](docs/design.da.md)**.

## Status-LED'er

| LED | Styres af | Viser |
|---|---|---|
| **RGB** (D11, WS2812B-2020) | Firmware: GPIO18 → 74AHCT1G125-niveauskifter → LED på 5 V | WiFi-, ebusd- og bustilstand som farver (se nedenfor). Kan dæmpes |
| **RX** grøn (D12) | Hardware: lyser når EBUS_RX er lav | **Konstant** = ingen busspænding, **flimrer** = bussen lever (kedlen sender SYN-tegn hele tiden), **slukket** = bussen holdes høj |
| **TX** orange (D13) | Hardware: lyser når EBUS_TX er høj | Blinker når adapteren sender |

| Farve (forslag) | Betydning |
|---|---|
| Blå, blinker | Starter / forbinder til WiFi |
| Blå, konstant | WiFi ok, ingen ebusd-klient |
| Grøn, konstant | ebusd forbundet, bussen ok |
| Grøn, kort blink | Telegram sendt eller modtaget |
| Gul | Ingen busspænding eller fejl på bussen |
| Rød | Fejl (ingen WiFi efter timeout, arbitreringsfejl) |
| Lilla | OTA-opdatering i gang |

## Diagram

[![Diagram](docs/images/schematic.png)](kicad/ebus-c6-iso-wired.pdf)

Klik på billedet for at se PDF'en i fuld opløsning.

| Fil | Indhold |
|---|---|
| [`kicad/ebus-c6-iso-wired.pdf`](kicad/ebus-c6-iso-wired.pdf) | Diagram med tegnede ledninger mellem alle dele (nemmest at læse) |
| [`kicad/ebus-c6-iso.pdf`](kicad/ebus-c6-iso.pdf) | Projektdiagrammet, forbundet med net-labels |
| [`kicad/ebus-c6-iso.kicad_sch`](kicad/ebus-c6-iso.kicad_sch) | KiCad-kilde (åbn `kicad/ebus-c6-iso.kicad_pro`) |
| [`kicad/ebus-c6-iso-pcb.pdf`](kicad/ebus-c6-iso-pcb.pdf) | Printets lag, én side pr. lag |

## Indhold

| Sti | Indhold |
|---|---|
| [`docs/design.da.md`](docs/design.da.md) / [`docs/design.md`](docs/design.md) | Hardware-design (dansk/engelsk) |
| [`kicad/`](kicad/) | KiCad 10-projekt: diagram, print, PDF'er, stykliste og 3D-billeder |
| [`kicad/fab/`](kicad/fab/) | Produktionsfiler: Gerber-zip, borefiler, pick & place og stykliste |
| [`enclosure/`](enclosure/) | 3D-printbar kasse med magnetlommer: STL-filer og parametrisk OpenSCAD |
| [`tools/`](tools/) | Python-scripts, der genererer diagrammet og placerer og router printet |

## Bestil printet

Upload [`kicad/fab/ebus-c6-iso-gerber.zip`](kicad/fab/) hos JLCPCB eller PCBWay. Standardindstillingerne passer: 2 lag, 1,6 mm FR-4, HASL eller ENIG. Bestil en stencil, hvis du selv lodder SMD-delene. Pris (dec. 2026): 5 print koster ca. 2 $ plus fragt og moms, i alt ca. 80–110 kr.

## Flash

Sæt USB-C i, og brug `esptool.py`, PlatformIO eller ESPHome. Chippen går selv i download-mode. Hvis USB-porten ikke dukker op: hold **BOOT** inde, tryk **RST**, slip BOOT.

## Firmware

Repoet indeholder kun hardware. Brug [esp-ebus-firmware](https://github.com/esp-ebus/esp-ebus-firmware) (GPL-3.0) porteret til C6. Den skal have UART1 RX = GPIO21, TX = GPIO20, TX inverteret (`UART_SIGNAL_TXD_INV`) og RGB-LED (WS2812B-protokol) på GPIO18, fx med ESP-IDF `led_strip` eller ESPHome `esp32_rmt_led_strip`. RX/TX-LED'erne kræver ingen kode. Kør derefter ebusd med `ebusd -d ens:<ip>:9999`.

## Kasse

Se [`enclosure/README.md`](enclosure/README.md): kassen er to dele med 4 lommer til Ø10 × 3 mm neodym-magneter, og den printes i PETG eller ASA.

## Sikkerhed

eBUS er lavvolt (≤ 24 V), men adapteren sidder på dit varmeanlæg. Åbn ikke kedlens netspændingsrum. Skift kun parametre, du forstår. Isolationen er funktionel isolation og ikke forstærket isolation til netspænding. Projektet har ingen tilknytning til Vaillant eller andre producenter.

Designet af **Christian Søgaard**, 2026.

## Licens

[MIT](LICENSE) © 2026 Christian Søgaard. Licensen dækker alt i repoet: hardware-filer, dokumentation, kasse og scripts.
