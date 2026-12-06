# Kasse til eBUS-C6-ISO (3D-print, magnetbeslag)

| Fil | Indhold |
|---|---|
| `ebus-c6-iso-base.stl` | Bund med 4 magnetlommer, USB-C-hul (venstre ende) og slids til eBUS-ledningerne (højre ende) |
| `ebus-c6-iso-lightpipes.stl` | 3 lysledere til RGB-, RX- og TX-LED'erne (print i klar/transparent PETG) |
| `ebus-c6-iso-lid.stl` | Låg, allerede vendt med toppen nedad til print |
| `ebus-c6-iso-case.scad` | Parametrisk OpenSCAD-kilde. Ret mål øverst i filen og eksportér igen |

Udvendige mål ca. **81 × 44 × 24 mm**. Den ene langside har 6 mm ekstra plads til ESP-antennen, som rager ud over printkanten ved ESP-modulet (hjørnet ved USB-C-enden).

## Print
- PETG eller ASA anbefales: kedlen bliver varm, og PLA bliver blødt ved ca. 55 °C. 0,2 mm lag, 3 perimetre og 20 % infill. Der skal ikke bruges support. Hullet til USB-C er en kort bro på 13 mm.
- Bunden printes som den står. Låget printes med toppen nedad, sådan som STL-filen ligger.

## Montering
1. Lim 4 stk. **Ø10 × 3 mm neodym-magneter (N42/N52)** i lommerne under bunden med epoxy eller CA-lim. Vend dem ens. Magneterne ligger direkte mod pladen og giver ca. 4 × 2 kg træk.
2. Læg printet i bunden. Det hviler på en kant og 6 støttepinde. Printet har ingen monteringshuller, så låget holder det fast med 6 pressepinde, der rammer steder uden komponenter. Et af stederne er isolationsspalten.
3. Tryk låget på. Det holder med en indvendig læbe og 4 små klik-knopper. Brug hakket på langsiden til at lirke det af igen.
4. eBUS-ledningerne går ind gennem slidsen i højre ende. Klemmeskruerne spændes med en lille skruetrækker gennem de to huller i låget. Polariteten er ligegyldig.
5. RST og BOOT trykkes med en papirclips gennem de små huller.
6. **LED'er:** sæt de tre lysledere i hullerne ved RGB, RX og TX indefra, før låget lukkes. Kraven under lågets loft holder dem, og den nederste ende sidder lige over hver LED. Uden lysledere kan LED'erne stadig ses direkte gennem hullerne.

## Placering på fyret
- Tjek med en magnet, at pladen er af stål. Nogle fronter er af plast eller aluminium. Så brug dobbeltklæbende tape eller strips i stedet.
- **WiFi:** Metal lige bag antennen dæmper signalet. Vend **antennesiden (langsiden ved ESP-modulet, nærmest USB-C-enden) opad eller ud over pladens kant**, og hold den mindst 15 mm fra andet metal. Placér ikke kassen inde bag kedlens front.
- Hold kassen væk fra varme rør og røggasaftræk. PETG kan holde til ca. 70 °C.
- Lav en trækaflastning: bind ledningen fast med et kabelbinder lige uden for kassen.

## Mål taget fra
KiCad 3D-modellerne af printet. J1-klemmen er højest, ca. 13,8 mm over printet, og dens ledningshuller vender mod printets højre kant. USB-C rager 0,58 mm ud over venstre kant. **Kassen er ikke prøveprintet.** Tjek pasformen med det første print, og justér `gap`, `lip_clr` og `top_clr` i scad-filen efter behov.
