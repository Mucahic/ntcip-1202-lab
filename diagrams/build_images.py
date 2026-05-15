"""
MUCAHIC // LAB - dossier-08 icin cover ve diyagram gorsellerini PIL ile uret.
Site temasi: dark amber tactical.

Cikti -> ../../../images/dossier-08/
    cover.jpg
    controller_anatomy.png
    ntcip_stack.png
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "images", "dossier-08"))
os.makedirs(OUT, exist_ok=True)

# Tactical renk paleti (sitedeki styles.css ile uyumlu)
C_BG       = (10, 13, 10)
C_PANEL    = (20, 23, 26)
C_DEEP     = (6, 8, 6)
C_LINE     = (40, 44, 40)
C_LINE_HI  = (62, 66, 60)
C_AMBER    = (212, 160, 71)
C_AMBER_HI = (232, 184, 92)
C_AMBER_DK = (138, 106, 48)
C_TEXT     = (232, 229, 220)
C_TEXT2    = (184, 177, 160)
C_TEXT_DIM = (122, 116, 102)
C_GREEN    = (91, 168, 91)
C_RED      = (190, 80, 70)
C_YELLOW   = (210, 175, 80)


def load_font(size, bold=False):
    """Windows sistem fontlari, monospace tercih."""
    candidates = [
        ("C:/Windows/Fonts/consolab.ttf", True),
        ("C:/Windows/Fonts/consola.ttf", False),
        ("C:/Windows/Fonts/cour.ttf", False),
        ("C:/Windows/Fonts/arial.ttf", False),
    ]
    for path, is_bold in candidates:
        if bold and not is_bold:
            continue
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def text(d, xy, txt, font, fill=C_TEXT, anchor="lt"):
    # PIL multiline + anchor desteklemiyor; multiline ise anchor'i atla
    if "\n" in str(txt):
        d.multiline_text(xy, txt, font=font, fill=fill)
    else:
        d.text(xy, txt, font=font, fill=fill, anchor=anchor)


def hline(d, y, x1, x2, color=C_LINE, width=1):
    d.line([(x1, y), (x2, y)], fill=color, width=width)


def vline(d, x, y1, y2, color=C_LINE, width=1):
    d.line([(x, y1), (x, y2)], fill=color, width=width)


def rect_outline(d, x1, y1, x2, y2, color=C_LINE, width=1):
    d.rectangle([x1, y1, x2, y2], outline=color, width=width)


# ---------------- COVER (1600x900) ----------------

def build_cover():
    W, H = 1600, 900
    img = Image.new("RGB", (W, H), C_BG)
    d = ImageDraw.Draw(img)

    # Background grid (faint)
    for x in range(0, W, 40):
        d.line([(x, 0), (x, H)], fill=(14, 18, 14), width=1)
    for y in range(0, H, 40):
        d.line([(0, y), (W, y)], fill=(14, 18, 14), width=1)

    # Diagonal "STREET MAP" feel: 4 cross intersections
    def draw_intersection(cx, cy, road_len=110, road_w=22, lit=("g","r","r","r")):
        # 4 yollu kavsak. lit = (N,E,S,W) renk kodu
        # ana yollar
        d.rectangle([cx - road_w, cy - road_len, cx + road_w, cy + road_len],
                    fill=(28, 30, 28))
        d.rectangle([cx - road_len, cy - road_w, cx + road_len, cy + road_w],
                    fill=(28, 30, 28))
        # serit cizgileri
        for sx in range(-road_len, road_len, 14):
            d.line([(cx + sx, cy), (cx + sx + 7, cy)], fill=(80, 76, 60), width=1)
            d.line([(cx, cy + sx), (cx, cy + sx + 7)], fill=(80, 76, 60), width=1)
        # isiklar
        color_map = {"g": C_GREEN, "r": C_RED, "y": C_YELLOW}
        light_pos = [
            (cx, cy - road_w - 12),  # N
            (cx + road_w + 12, cy),  # E
            (cx, cy + road_w + 12),  # S
            (cx - road_w - 12, cy),  # W
        ]
        for i, (lx, ly) in enumerate(light_pos):
            col = color_map.get(lit[i], C_RED)
            d.ellipse([lx - 5, ly - 5, lx + 5, ly + 5], fill=col)

    # Sol panel - 6 mini kavsak grid
    grid_origin_x = 110
    grid_origin_y = 110
    grid_step_x = 220
    grid_step_y = 220
    lit_patterns = [
        ("g","r","g","r"),  # NS green
        ("r","g","r","g"),  # EW green
        ("y","r","y","r"),  # NS yellow
        ("r","r","r","r"),  # all red
        ("g","g","g","g"),  # gridlock illusion
        ("r","g","r","g"),
        ("g","r","g","r"),
        ("r","r","r","r"),
    ]
    idx = 0
    for row in range(2):
        for col in range(3):
            cx = grid_origin_x + col * grid_step_x
            cy = grid_origin_y + row * grid_step_y
            draw_intersection(cx, cy, road_len=85, road_w=18,
                              lit=lit_patterns[idx % len(lit_patterns)])
            idx += 1

    # Sag panel - buyuk merkez kavsak
    cx, cy = 1180, 480
    draw_intersection(cx, cy, road_len=240, road_w=42, lit=("r","g","r","g"))

    # Sahte arac noktalar (amber)
    import random
    random.seed(42)
    for _ in range(40):
        # rastgele bir yol uzerinde nokta
        side = random.choice(["NS_v", "EW_h"])
        if side == "NS_v":
            px = cx + random.choice([-12, 12])
            py = cy + random.randint(-220, 220)
        else:
            px = cx + random.randint(-220, 220)
            py = cy + random.choice([-12, 12])
        d.rectangle([px - 3, py - 3, px + 3, py + 3], fill=C_AMBER)

    # Sol alt - "CLASSIFIED" filigran
    f_huge = load_font(110, bold=True)
    f_big = load_font(56, bold=True)
    f_med = load_font(28, bold=False)
    f_sm = load_font(18, bold=False)
    f_xs = load_font(14, bold=False)
    f_mono = load_font(20, bold=False)

    text(d, (70, 700), "TRAFFIC GRID", f_huge, fill=C_TEXT)
    text(d, (70, 815), "// NTCIP-1202 // OFFENSIVE OPS", f_med, fill=C_AMBER)

    # Sag ust - status stripe
    d.rectangle([0, 0, W, 38], fill=C_PANEL, outline=None)
    text(d, (24, 9), "// CLASSIFIED // PERSONNEL FILE // DOSSIER-08 // MUCAHIC",
         f_sm, fill=C_AMBER)
    text(d, (W - 24, 9),
         "TS=2026-05-14  OPER=OP-0042  REGION=TR  CLEARANCE=SECRET",
         f_xs, fill=C_TEXT_DIM, anchor="rt")

    # Sag dikey OID pencere
    panel_x = 1020
    panel_y = 70
    panel_w = 540
    panel_h = 360
    d.rectangle([panel_x, panel_y, panel_x + panel_w, panel_y + panel_h],
                fill=C_DEEP, outline=C_LINE_HI, width=1)
    text(d, (panel_x + 16, panel_y + 12),
         "// SNMP // NTCIP 1202 // OID READ", f_sm, fill=C_AMBER)
    hline(d, panel_y + 38, panel_x + 10, panel_x + panel_w - 10, C_LINE_HI)
    oid_lines = [
        ("1.3.6.1.4.1.1206.4.2.1.1.99.0", "MUCAHIC-LAB-CTRL // NTCIP 1202"),
        ("1.3.6.1.4.1.1206.4.2.1.1.1.0 ", "currentPhase  = 2"),
        ("1.3.6.1.4.1.1206.4.2.1.1.2.0 ", "greenTime     = 25 s"),
        ("1.3.6.1.4.1.1206.4.2.1.1.3.0 ", "forceAllRed   = 0"),
        ("1.3.6.1.4.1.1206.4.2.1.1.4.0 ", "greenLock     = 0"),
        ("1.3.6.1.4.1.1206.4.2.1.1.5.0 ", "preemption    = 0"),
        ("1.3.6.1.4.1.1206.4.2.1.1.6.0 ", "loopSpoofMask = 0"),
    ]
    ly = panel_y + 56
    for oid, val in oid_lines:
        text(d, (panel_x + 16, ly), oid, f_xs, fill=C_TEXT_DIM)
        text(d, (panel_x + 280, ly), val, f_xs, fill=C_AMBER)
        ly += 22
    hline(d, ly + 4, panel_x + 10, panel_x + panel_w - 10, C_LINE_HI)
    text(d, (panel_x + 16, ly + 14),
         "community: 'public'   auth: -      view: read-write", f_xs, fill=C_TEXT2)
    text(d, (panel_x + 16, ly + 36),
         "snmpset -v2c -c private 127.0.0.1 .3.0 i 1", f_xs, fill=C_AMBER_HI)
    text(d, (panel_x + 16, ly + 58),
         "  -> ALL-RED LOCKED  (gridlock pushed)", f_xs, fill=C_RED)

    img.save(os.path.join(OUT, "cover.jpg"), quality=88)
    print(f"[ok] {OUT}/cover.jpg")


# ---------------- CONTROLLER ANATOMY (1400x900) ----------------

def build_controller_anatomy():
    W, H = 1400, 900
    img = Image.new("RGB", (W, H), C_BG)
    d = ImageDraw.Draw(img)

    f_title = load_font(34, bold=True)
    f_sec = load_font(20, bold=True)
    f_body = load_font(18, bold=False)
    f_sm = load_font(14, bold=False)
    f_xs = load_font(12, bold=False)
    f_xxs = load_font(11, bold=False)
    f_label = load_font(16, bold=True)

    # Header
    text(d, (40, 30), "TRAFFIC CONTROLLER CABINET", f_title, fill=C_TEXT)
    text(d, (40, 76),
         "// SOKAKTAKI GRI KUTU - GENELDE NEMA TS2 STD. // EMBEDDED LINUX VEYA RTOS",
         f_sm, fill=C_AMBER)
    hline(d, 110, 40, W - 40, C_LINE_HI, 1)

    # Cabinet exterior (sol)
    cab_x, cab_y, cab_w, cab_h = 60, 150, 560, 660
    d.rectangle([cab_x, cab_y, cab_x + cab_w, cab_y + cab_h],
                fill=C_PANEL, outline=C_AMBER_DK, width=2)
    # vent slats
    for vy in range(cab_y + 30, cab_y + 100, 8):
        d.line([(cab_x + 40, vy), (cab_x + cab_w - 40, vy)],
               fill=(46, 50, 46), width=1)
    # Knox lock
    d.ellipse([cab_x + cab_w - 70, cab_y + cab_h - 70,
               cab_x + cab_w - 30, cab_y + cab_h - 30],
              fill=C_DEEP, outline=C_AMBER_DK, width=2)
    text(d, (cab_x + cab_w - 50, cab_y + cab_h - 86),
         "Knox", f_xxs, fill=C_TEXT_DIM, anchor="mb")
    text(d, (cab_x + cab_w/2, cab_y - 16),
         "// SAHA KABINI (Cabinet)", f_sec, fill=C_AMBER, anchor="mt")

    # Internal modules
    def module(x, y, w, h, name, sub, color=C_LINE_HI, accent=C_AMBER):
        d.rectangle([x, y, x + w, y + h], fill=C_DEEP, outline=color, width=1)
        d.rectangle([x, y, x + w, y + 22], fill=color, outline=color)
        text(d, (x + 8, y + 4), name, f_sm, fill=C_TEXT)
        text(d, (x + 8, y + 30), sub, f_xxs, fill=C_TEXT2)

    mod_x = cab_x + 30
    mod_y = cab_y + 140
    mod_w = 230
    mod_h = 80
    gap = 18

    module(mod_x, mod_y, mod_w, mod_h, "CPU // MAIN PROC",
           "Linux 3.x veya RTOS\nphase scheduler\ncoordination plan loader")
    module(mod_x + mod_w + gap, mod_y, mod_w, mod_h, "CONFLICT MONITOR",
           "DONANIM SAFETY\nbeklenmedik yesil kombinasyonu\n-> FLASH mode'a alir")
    module(mod_x, mod_y + mod_h + gap, mod_w, mod_h, "BIU / MIO",
           "Bus Interface Unit\nfield wires -> rele kartlari\n12V/120V switching")
    module(mod_x + mod_w + gap, mod_y + mod_h + gap, mod_w, mod_h, "DETECTOR I/F",
           "induction loop, kamera,\nradar girisi (analog/IP)\nADC -> CPU")
    module(mod_x, mod_y + 2 * (mod_h + gap), mod_w, mod_h, "COMMS MODULE",
           "Ethernet (TMC backhaul)\n4G/RF fallback\nNTCIP/SNMP soketi")
    module(mod_x + mod_w + gap, mod_y + 2 * (mod_h + gap), mod_w, mod_h,
           "POWER + UPS",
           "AC mains, battery backup\n24/48V dagitim\nsurge protection")

    # Sag panel - text aciklama / hierarchy
    info_x = cab_x + cab_w + 70
    info_y = 150
    info_w = W - info_x - 40
    d.rectangle([info_x, info_y, info_x + info_w, info_y + 660],
                fill=C_DEEP, outline=C_LINE_HI, width=1)
    text(d, (info_x + 20, info_y + 18),
         "ATTACK SURFACE // YONLERDEN BIRI YETER", f_sec, fill=C_AMBER)
    hline(d, info_y + 56, info_x + 10, info_x + info_w - 10, C_LINE_HI)

    bullets = [
        ("01", "FIZIKSEL",
         "Kabin kilidi cogu sehirde Knox master ile acilir.",
         "Ic, asindirma, anahtar veya brut zorlama."),
        ("02", "SERVIS PORTU",
         "RS-232 ve USB - servis lock'u olmadan root shell.",
         "Vendor laptop'lari icin acik birakildi, bizim icin acik."),
        ("03", "RF PREEMPTION",
         "Opticom IR strobe (ambulans isigi) - eBay'de klon var.",
         "Sahte sirenle kavsagi 'emergency'ye sokmak."),
        ("04", "NTCIP // SNMP",
         "TCP yerine UDP/161, community-string \"public/private\".",
         "Auth yok. Bu yazinin asil hedefi."),
        ("05", "VENDOR REMOTE",
         "Bakim VPN'i veya RDP. Cogu sehirde uretici 7/24 acik.",
         "Bypass + lateral; tum sehrin kavsaklari bir tu$a uzakta."),
    ]
    by = info_y + 80
    for code, name, line1, line2 in bullets:
        d.rectangle([info_x + 16, by, info_x + 60, by + 28],
                    fill=C_AMBER, outline=C_AMBER)
        text(d, (info_x + 38, by + 6), code, f_label, fill=C_DEEP, anchor="mt")
        text(d, (info_x + 78, by + 4), name, f_sec, fill=C_TEXT)
        text(d, (info_x + 78, by + 36), line1, f_sm, fill=C_TEXT2)
        text(d, (info_x + 78, by + 60), line2, f_xs, fill=C_TEXT_DIM)
        by += 110

    # Footer
    text(d, (W - 40, H - 40),
         "// MUCAHIC // CABINET BREAKDOWN // 2026.05.14", f_xs,
         fill=C_TEXT_DIM, anchor="rs")

    img.save(os.path.join(OUT, "controller_anatomy.png"), optimize=True)
    print(f"[ok] {OUT}/controller_anatomy.png")


# ---------------- NTCIP STACK / ATTACK CHAIN (1400x600) ----------------

def build_ntcip_stack():
    W, H = 1400, 660
    img = Image.new("RGB", (W, H), C_BG)
    d = ImageDraw.Draw(img)

    f_title = load_font(28, bold=True)
    f_sec = load_font(18, bold=True)
    f_body = load_font(14, bold=False)
    f_sm = load_font(13, bold=False)
    f_xs = load_font(11, bold=False)

    text(d, (40, 30), "NTCIP 1202 ZINCIRI // SALDIRGANIN YOLU", f_title, fill=C_TEXT)
    text(d, (40, 70),
         "// UDP/161 // COMMUNITY-STRING AUTH // FIELD I/O", f_sm, fill=C_AMBER)
    hline(d, 100, 40, W - 40, C_LINE_HI)

    # 4 kutu yatayda + oklar
    box_y = 220
    box_h = 220
    boxes = [
        ("ATTACKER", "Laptop // snmpset", "127.0.0.1:1161\n-c private",
         "snmpset -v2c -c private \\\n  <ip> 1.3.6.1.4.1.1206 \\\n  .4.2.1.1.3.0 i 1"),
        ("NTCIP MESSAGE", "SNMP v2c\nUDP/161",
         "ASN.1 BER encoded\nSET-REQUEST PDU\nforceAllRed = 1",
         "no auth\nno integrity\nclear text"),
        ("CONTROLLER", "Linux + signal app",
         "SNMP daemon\nphase scheduler\nconflict monitor (HW)",
         "MibScalar write\n-> internal state\n-> phase override"),
        ("FIELD I/O", "Signal heads + sensors",
         "BIU -> rele -> 120V lamba\nN/E/S/W direksiyonu\n-> insanlar duruyor",
         "induction loop\nradar / kamera\npreemption antenni"),
    ]
    box_w = (W - 40 - 40 - 60 * 3) // 4
    bx = 40
    arrow_y = box_y + box_h // 2
    for i, (head, sub, mid, tail) in enumerate(boxes):
        d.rectangle([bx, box_y, bx + box_w, box_y + box_h],
                    fill=C_PANEL, outline=C_AMBER if i == 0 or i == 2 else C_LINE_HI,
                    width=2 if i in (0, 2) else 1)
        # head band
        d.rectangle([bx, box_y, bx + box_w, box_y + 34],
                    fill=C_AMBER if i == 0 else (C_AMBER_DK if i == 2 else C_LINE_HI))
        text(d, (bx + box_w/2, box_y + 8), head, f_sec,
             fill=C_DEEP if i == 0 else C_TEXT, anchor="mt")
        # sub
        text(d, (bx + 12, box_y + 46), sub, f_body, fill=C_TEXT)
        # mid
        ymid = box_y + 86
        for line in mid.split("\n"):
            text(d, (bx + 12, ymid), line, f_xs, fill=C_TEXT2)
            ymid += 16
        # tail mono blockl
        d.rectangle([bx + 8, box_y + box_h - 76, bx + box_w - 8, box_y + box_h - 8],
                    fill=C_DEEP, outline=C_LINE)
        ty = box_y + box_h - 72
        for line in tail.split("\n"):
            text(d, (bx + 14, ty), line, f_xs, fill=C_AMBER_HI)
            ty += 14
        # ok cizgi (sonraki kutuya)
        if i < len(boxes) - 1:
            ax1 = bx + box_w
            ax2 = ax1 + 60
            d.line([(ax1, arrow_y), (ax2 - 8, arrow_y)], fill=C_AMBER, width=3)
            d.polygon([(ax2 - 8, arrow_y - 7), (ax2 - 8, arrow_y + 7),
                       (ax2, arrow_y)], fill=C_AMBER)
            # label
            label = ["UDP/161", "ASN.1", "BIU\nbus"][i]
            text(d, ((ax1 + ax2) / 2, arrow_y - 18), label, f_xs,
                 fill=C_TEXT_DIM, anchor="mb")
        bx += box_w + 60

    # alt aciklama
    text(d, (40, H - 80),
         "// auth katmani sadece community-string. Sahada degisik vendor cikan,",
         f_sm, fill=C_TEXT2)
    text(d, (40, H - 58),
         "default 'public/private' degerleri yillarca degistirilmeden duruyor.",
         f_sm, fill=C_TEXT2)
    text(d, (40, H - 36),
         "// MitM + ASN.1 imzasi yok -> arada paket icine tum SET-REQUEST yazilabilir.",
         f_sm, fill=C_AMBER)

    img.save(os.path.join(OUT, "ntcip_stack.png"), optimize=True)
    print(f"[ok] {OUT}/ntcip_stack.png")


if __name__ == "__main__":
    build_cover()
    build_controller_anatomy()
    build_ntcip_stack()
    print("DONE")
