// eBUS-C6-ISO v0.4 – kasse med magneter til fyrets metalplade
// OpenSCAD. Vælg del med -D 'part="base"' / "lid" / "assembly".
// Alle mål i mm. Printkoordinater (x højre, y ned, origo øverst til venstre
// som i KiCad) omregnes med Y(y) = 34 - y, så modellen ses fra komponentsiden.

part = "assembly";          // "base", "lid", "lightpipes", "assembly"

// ---------- parametre --------------------------------------------------------
pcb_w = 76;  pcb_h = 34;  pcb_t = 1.6;
gap     = 0.4;              // luft mellem print og væg
wall    = 2.0;
floor_t = 2.0;
under   = 4.0;              // luft under printet (THT-ben på J1 stikker 1,9 mm ud)
top_clr = 14.6;             // højeste komponent: J1-klemme 13,8 mm over printet
lid_t   = 1.8;
split_z = 13.5;             // delingen mellem bund og låg
lip_h   = 3.0;  lip_t = 1.2;  lip_clr = 0.15;
ant_ext = 6.0;              // ESP-antennen rager 5,45 mm ud over printets øverste kant
usb_ext = 0.9;              // USB-C rager 0,58 mm ud over venstre kant

mag_d = 10.2;  mag_h = 3.1;     // Ø10 x 3 mm neodym-magneter (limes i), 0,1 mm tillæg
mag_pos = [[27, 6], [27, 28], [56, 6], [56, 28]];   // printkoordinater, langt fra antennen

$fn = 48;

// afledte mål
pcb_z0 = floor_t + under;               // printets underside
pcb_z1 = pcb_z0 + pcb_t;                // printets overside
in_x0 = -usb_ext;            in_x1 = pcb_w + gap;
in_y0 = -gap;                in_y1 = pcb_h + ant_ext;      // scad-Y
out_x0 = in_x0 - wall;       out_x1 = in_x1 + wall;
out_y0 = in_y0 - wall;       out_y1 = in_y1 + wall;
top_in = pcb_z1 + top_clr;
top_out = top_in + lid_t;
r_corner = 2.5;

function Y(y) = pcb_h - y;

// komponenter (fra KiCad 3D-modellerne)
usb_y = 24.0;  usb_z = pcb_z0 + 2.78;  usb_w = 13.4;  usb_hh = 7.6;     // USB-C-stik med kabel
j1_y0 = 1.0;   j1_y1 = 12.6;                    // klemmens bredde (y)
j1_z0 = pcb_z1 + 0.8;  j1_z1 = pcb_z1 + 10.0;   // indføringshuller
j1_screws = [[70.8, 3.92], [70.8, 9.0]];
// status-LED'er (v0.4): [x, y, huldiameter, lyslederdiameter, tekst]
leds = [[19.0, 15.0, 3.4, 3.0, "RGB"], [25.2, 15.0, 2.4, 2.0, "RX"], [28.4, 15.0, 2.4, 2.0, "TX"]];
btn_boot = [30.6, 23.6];  btn_rst = [30.6, 30.4];
// pressere/støtter: steder uden komponenter (isolationsspalten er god)
press = [[40, 3], [40, 31], [20, 2], [58, 2], [4, 32], [74, 32]];

module rbox(x0, y0, x1, y1, z0, z1, r) {
    translate([0, 0, z0]) linear_extrude(z1 - z0)
        offset(r) offset(-r) translate([x0, y0]) square([x1 - x0, y1 - y0]);
}

module outer_shell() { rbox(out_x0, out_y0, out_x1, out_y1, 0, top_out, r_corner); }
module cavity()      { rbox(in_x0, in_y0, in_x1, in_y1, floor_t, top_in, 1.0); }

module wall_holes() {
    // USB-C i venstre væg
    translate([out_x0 - 1, Y(usb_y) - usb_w / 2, usb_z - usb_hh / 2])
        rotate([0, 90, 0]) translate([-usb_hh, 0, 0]) cube([usb_hh, usb_w, wall + 3]);
    // eBUS-ledninger ind i J1 gennem højre væg
    translate([in_x1 - 1, Y(j1_y1), j1_z0]) cube([wall + 3, j1_y1 - j1_y0, j1_z1 - j1_z0]);
}

module usb_hole_rounded() {
    translate([out_x0 - 1, Y(usb_y), usb_z]) rotate([0, 90, 0])
        linear_extrude(wall + 3) offset(2) offset(-2) square([usb_hh, usb_w], center = true);
}

module lid_holes() {
    for (s = j1_screws) translate([s[0], Y(s[1]), top_in - 1]) cylinder(d = 4.4, h = lid_t + 2);   // skruetrækker
    for (l = leds) translate([l[0], Y(l[1]), top_in - 1]) cylinder(d = l[2], h = lid_t + 2);       // LED-vinduer
    for (b = [btn_boot, btn_rst]) translate([b[0], Y(b[1]), top_in - 1]) cylinder(d = 2.2, h = lid_t + 2); // papirclips
}

module lid_text() {
    d = 0.6;
    translate([0, 0, top_out - d]) linear_extrude(d + 1) {
        translate([42, Y(-2.4)]) text("eBUS-C6-ISO", size = 4.2, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        translate([btn_boot[0] + 3, Y(btn_boot[1])]) text("BOOT", size = 2.4, valign = "center", font = "Liberation Sans:style=Bold");
        translate([btn_rst[0] + 3, Y(btn_rst[1])])  text("RST", size = 2.4, valign = "center", font = "Liberation Sans:style=Bold");
        for (i = [0 : len(leds) - 1]) let(l = leds[i])        // TX-teksten over hullet, de andre under
            translate([l[0], Y(l[1] + (i == 2 ? -2.9 : 2.9))]) text(l[4], size = 1.8, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
        translate([64.5, Y(6.5)]) text("eBUS", size = 2.4, halign = "right", valign = "center", font = "Liberation Sans:style=Bold");
        translate([40, Y(17)]) text("ISO", size = 2.4, halign = "center", valign = "center", font = "Liberation Sans:style=Bold");
    }
}

// ---------- bund ---------------------------------------------------------------
module base() {
    difference() {
        union() {
            difference() {
                intersection() { outer_shell(); rbox(out_x0 - 1, out_y0 - 1, out_x1 + 1, out_y1 + 1, -1, split_z, 0.01); }
                cavity();
            }
            // kant som printet hviler på (ikke ved USB-ben og ikke ved antennen)
            difference() {
                rbox(in_x0, in_y0, in_x1, Y(0) + 0.0001, floor_t, pcb_z0, 0.5);
                rbox(1.2, Y(34 - 1.2), pcb_w - 1.2, Y(1.2), floor_t - 1, pcb_z0 + 1, 0.5);
                translate([in_x0 - 1, Y(31), floor_t - 1]) cube([9, 14, under + 2]);       // USB-C-ben
            }
            // støttepinde under pressepunkterne
            for (p = press) translate([p[0], Y(p[1]), floor_t - 0.01]) cylinder(d = 3.2, h = under + 0.01);
            // forhøjninger rundt om magnetlommerne
            for (m = mag_pos) translate([m[0], Y(m[1]), floor_t - 0.01]) cylinder(d = mag_d + 3.2, h = mag_h + 1.2 - floor_t + 0.01);
        }
        wall_holes_base();
        // magnetlommer åbne nedad (magneten ligger direkte på stålpladen)
        for (m = mag_pos) translate([m[0], Y(m[1]), -0.01]) cylinder(d = mag_d, h = mag_h + 0.01);
        // gribehak til at løfte låget af
        translate([(out_x0 + out_x1) / 2 - 5, out_y0 - 1, split_z - 1.2]) cube([10, wall + 0.6, 2]);
    }
}

module wall_holes_base() {
    usb_hole_rounded();
    translate([in_x1 - 1, Y(j1_y1), j1_z0]) cube([wall + 3, j1_y1 - j1_y0, j1_z1 - j1_z0]);
}

// ---------- låg ----------------------------------------------------------------
module lid() {
    difference() {
        union() {
            difference() {
                intersection() { outer_shell(); rbox(out_x0 - 1, out_y0 - 1, out_x1 + 1, out_y1 + 1, split_z, top_out + 1, 0.01); }
                cavity();
            }
            // læbe der går ned i bunden og holder låget på plads (friktion)
            difference() {
                rbox(in_x0 + lip_clr, in_y0 + lip_clr, in_x1 - lip_clr, in_y1 - lip_clr, split_z - lip_h, split_z + 0.01, 1.0);
                rbox(in_x0 + lip_clr + lip_t, in_y0 + lip_clr + lip_t, in_x1 - lip_clr - lip_t, in_y1 - lip_clr - lip_t, split_z - lip_h - 1, split_z + 1, 0.5);
                translate([in_x1 - 3, Y(j1_y1) - 0.6, split_z - lip_h - 1]) cube([4, j1_y1 - j1_y0 + 1.2, lip_h + 2]);   // klemmen
            }
            // små klik-knopper på læben (0,35 mm) – de går i hak i bundens væg
            for (x = [15, 61]) for (side = [0, 1])
                translate([x, side == 0 ? in_y0 + lip_clr : in_y1 - lip_clr, split_z - lip_h / 2])
                    scale([3, 0.7, 1.2]) sphere(d = 1, $fn = 24);
            // pressepinde som holder printet nede
            for (p = press) translate([p[0], Y(p[1]), pcb_z1 + 0.1]) cylinder(d = 3.0, h = top_in - pcb_z1);
        }
        lid_holes();
        lid_text();
        translate([in_x1 - 1, Y(j1_y1), j1_z0]) cube([wall + 3, j1_y1 - j1_y0, j1_z1 - j1_z0]);
    }
}

// lysledere: print i klar/transparent PETG, sættes i låget indefra før det lukkes.
// Kraven under lågets loft holder dem på plads, og bunden hviler lige over LED'en.
module lightpipe(d) {
    h = top_out - (pcb_z1 + 1.0);
    cylinder(d = d, h = h);
    translate([0, 0, h - lid_t - 1.0]) cylinder(d = d + 1.0, h = 1.0);
}
module lightpipes() { for (i = [0 : len(leds) - 1]) translate([i * 8, 0, 0]) lightpipe(leds[i][3]); }

// hakker i bundens væg til klik-knopperne
module snap_grooves() {
    for (x = [15, 61]) for (side = [0, 1])
        translate([x, side == 0 ? in_y0 : in_y1, split_z - lip_h / 2])
            scale([3.4, 0.9, 1.5]) sphere(d = 1, $fn = 24);
}

// ---------- print til kontrol --------------------------------------------------
module pcb_dummy() {
    color("darkgreen") translate([0, 0, pcb_z0]) cube([pcb_w, pcb_h, pcb_t]);
    color("silver") translate([1.55, Y(11.5), pcb_z1]) cube([13.3, 16.95, 2.4]);                // ESP32-C6-MINI-1 inkl. antenne
    color("lightgreen") translate([65.4, Y(12.28), pcb_z0 - 1.9]) cube([9.8, 10.9, 15.4]);       // J1
    color("gray") translate([-0.58, Y(28.47), pcb_z0 + 0.65]) cube([7.8, 8.94, 4.26]);           // J2 USB-C
}

if (part == "base") difference() { base(); snap_grooves(); }
else if (part == "lid") translate([0, 0, top_out]) mirror([0, 0, 1]) lid();     // printes med toppen nedad
else if (part == "lightpipes") lightpipes();
else if (part == "assembly") {
    difference() { base(); snap_grooves(); }
    pcb_dummy();
    %translate([0, 0, 0]) lid();
}
