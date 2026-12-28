"""WBP_Rpg (map, UI and data of the RPG chapter, from data/rpg_world.json) and WBP_RpgTitle (new game / continue).
Run inside UE: import build_rpg; build_rpg.run()"""
import json
import os
import unreal
from wg_lib import *
import build_rpg_base as RB
import build_audio as A
from build_levels import run_actions
from build_progress import flat, C as _C

HERE = os.path.dirname(os.path.abspath(__file__))
S, SIZE = 80, 52
PATH = "/Game/WBP_Rpg"
ART = "/Game/Art/"
SHOWN, GONE = unreal.SlateVisibility.HIT_TEST_INVISIBLE, unreal.SlateVisibility.HIDDEN
HINT, PICK, SRC, STELE, BLANKC = (0.55, 0.55, 0.6, 1), (1.0, 0.62, 0.12, 1), (0.75, 0.55, 0.2, 1), (0.2, 0.95, 0.75, 1), (1.0, 0.85, 0.1, 1)
PAPER, INKC = (0.62, 0.47, 0.27, 1), (0.012, 0.007, 0.004, 1)      # sentences with an answer: ink on paper
TILE = (0.09, 0.06, 0.025, 0.95)       # word tiles look like small wooden blocks
LAMP = "燈"
GOLD, INK = (0.80, 0.62, 0.32, 1), (0.010, 0.010, 0.014, 0.94)
LAYERS = ["Paper", "Decor", "Blank", "Block", "Fill", "Hazard", "Source", "Pickup", "Stele", "Npc", "Push", "Word"]
PRE = {"block": ("Block", "B"), "fill": ("Fill", "F"), "hazard": ("Hazard", "H"), "push": ("Push", "S"), "decor": ("Decor", "D"), "word": ("Word", "T")}
SNAP = ["Decor", "Block", "Fill", "Hazard", "Pickup", "Push", "Monster"]


def load(n=0):
    """0 = RPG chapter, 1.. = main-game level in the new format."""
    return json.load(open(os.path.join(HERE, "data", "stage_%d.json" % n if n else "rpg_world.json"), encoding="utf-8"))


def has_stage(n):
    return os.path.exists(os.path.join(HERE, "data", "stage_%d.json" % n))


MODES = {"chase": 1, "flee": 2, "still": 3, "sleep": 4}


def options(d):
    """[(blank index, option)] in effect order."""
    return [(i, o) for i, b in enumerate(d["blanks"]) for o in b["options"]]


def start_options(d):
    return [(k, o) for k, (i, o) in enumerate(options(d)) if d["blanks"][i].get("start") and o["answer"] == d["blanks"][i]["start"]]


def tex(name):
    return ART + name if EAL.does_asset_exist(ART + name) else None


def ref(path):
    return "\"/Script/Engine.Texture2D'%s.%s'\"" % (path, path.rsplit("/", 1)[1])


def import_art(folder):
    """Import every png of a folder as an uncompressed-looking UI texture."""
    done = []
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith(".png"):
            continue
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = os.path.join(folder, f), "/Game/Art", f[:-4]
        t.automated, t.save, t.replace_existing = True, True, True
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
        a = unreal.load_asset(ART + f[:-4])
        a.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        a.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        a.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        EAL.save_loaded_asset(a, False)
        done.append(f[:-4])
    return done


def picture(bp, name, parent, texture, fallback, **kw):
    w = add_image(bp, name, parent, (1, 1, 1, 1) if texture else fallback, **kw)
    if texture:
        w.set_brush_from_texture(unreal.load_asset(texture), False)
    w.set_visibility(SHOWN)
    return w


def tint(w, rgba):
    w.set_color_and_opacity(unreal.LinearColor(*rgba))
    return w


def slot_style(b):
    t = tex("slot")
    if not t:
        flat(b)
        return
    box = lambda v: "(DrawAs=Image,ImageSize=(X=88,Y=88),TintColor=(SpecifiedColor=(R=%s,G=%s,B=%s,A=1.0)),ResourceObject=%s)" % (v, v, v, ref(t))
    L.set_object_property_from_string(b, "WidgetStyle", "(Normal=%s,Hovered=%s,Pressed=%s,Disabled=%s)" % (box("1.0"), box("1.6"), box("0.6"), box("0.5")))


def slot(bp, i, parent, pos):
    b = add(bp, unreal.Button, "Btn_Slot%d" % i, parent)
    place(b, pos=pos, size=(88, 88))
    slot_style(b)
    b.set_editor_property("is_focusable", False)
    s = add_text(bp, "Txt_Slot%d" % i, "Btn_Slot%d" % i, "", 40, (0.85, 0.78, 0.62, 1), justify="CENTER").slot
    s.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_CENTER)
    s.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_CENTER)


def small_button(bp, name, parent, text, pos, size=(150, 60), font=26):
    b = add_button(bp, name, parent, text, name.replace("Btn", "Txt"), pos=pos, size=size, font=font, bg=(0.05, 0.045, 0.04, 1), fg=(0.85, 0.78, 0.62, 1))
    flat(b)
    b.set_editor_property("is_focusable", False)
    return b


def cells_of(s):
    dr, dc = (1, 0) if s.get("vertical") else (0, 1)
    return [(s["row"] + dr * i, s["col"] + dc * i) for i in range(len(s["text"]))]


def effects(d):
    """[(kind, hide, show, feedback)] in effect order: every blank option, then every npc."""
    blanks = [(o.get("hide", []), o.get("show", []), o["feedback"]) for b in d["blanks"] for o in b["options"]]
    npcs = [(d["npcs"][k].get("hide", []), d["npcs"][k].get("show", []), None) for k in npc_order(d)]
    return blanks, npcs


def positions(d, chars):
    return [(ch, r, c) for r, row in enumerate(d["rows"]) for c, ch in enumerate(row) if ch in chars]


def npc_order(d):
    return [p[0] for p in positions(d, d["npcs"])]


# ---------------------------------------------------------------- layout
def layout(bp, d):
    rows = d["rows"]
    W_, H_ = len(rows[0]) * S, len(rows) * S
    make_stage(bp, (0.004, 0.004, 0.007, 1))
    picture(bp, "Img_Region", "Stage", tex("region1"), (0.004, 0.004, 0.007, 1), pos=(0, 0), size=(1920, 1080))
    v = place(add(bp, unreal.CanvasPanel, "View", "Stage"), pos=(0, 130), size=(1920, 700))
    v.set_clipping(unreal.WidgetClipping.CLIP_TO_BOUNDS)
    v.set_visibility(SHOWN)
    place(add(bp, unreal.CanvasPanel, "WorldCanvas", "View"), pos=(0, 0), size=(W_, H_))
    F = RB.FEEL
    for n in LAYERS:
        place(add(bp, unreal.CanvasPanel, "L_" + n, "WorldCanvas"), fill=True)
        if n == "Paper":        # light lies on the ground, under every character
            place(add(bp, unreal.CanvasPanel, "L_Glow", "WorldCanvas"), fill=True)
            hs = F["player"]["halo_size"]
            tint(picture(bp, "Img_PlayerGlow", "WorldCanvas", tex("glow"), (0, 0, 0, 0), pos=(0, 0), size=(hs, hs), align=(0.5, 0.5)), F["player"]["halo_color"])
    lamps = []          # every character that is a lamp shines when the player comes near
    rgba = lambda c: (c[0], c[1], c[2], 1)

    def ground(q):
        """Plain walls are the most common characters: a bit darker than what one can use."""
        c = q["color"]
        v = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        k = min(0.26, 0.8 * v) / v if q["char"] in "牆岩" and v > 0.2 else 1
        return (c[0] * k, c[1] * k, c[2] * k, 1)
    back = (0.004, 0.004, 0.007, 0.9)
    goal = player = None
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            x, y = c * S, r * S
            if ch in d["legend"]:
                q = d["legend"][ch]
                layer, pre = PRE[q["layer"]]
                (add_token if layer in ("Push", "Word") else add_cell)(*((bp, "%s_%d_%d" % (pre, r, c), "L_" + layer, q["char"], x, y) + ((rgba(q["color"]), TILE if layer == "Word" else back, SIZE) if layer in ("Push", "Word") else (SIZE, ground(q)))))
                if q["char"] == LAMP and layer == "Decor":
                    lamps.append(("%s_%d_%d" % (pre, r, c), x, y))
            elif ch in d["pickups"]:
                q = d["pickups"][ch]
                inf = q.get("infinite")
                add_cell(bp, "Pick_%d_%d" % (r, c), "L_Source" if inf else "L_Pickup", q["char"], x, y, SIZE, SRC if inf else PICK)
            elif ch in d["npcs"]:
                add_token(bp, "Npc_" + str(npc_order(d).index(ch)), "L_Npc", d["npcs"][ch]["char"], x, y, rgba(d["npcs"][ch]["color"]), back, 54)
            elif ch == "C":
                add_token(bp, "Stele_%d_%d" % (r, c), "L_Stele", "碑", x, y, STELE, back, 54)
            elif ch == "@":
                player = (x, y)
            elif ch == "G":
                goal = (x, y)
    k = 0
    for i, s in enumerate(d["blanks"] + d["hints"]):
        for j, ((r, c), ch) in enumerate(zip(cells_of(s), s["text"])):
            blank = i < len(d["blanks"])
            if blank and j == 0:        # one strip of paper under the whole sentence
                n = len(s["text"])
                size = (80, 80 * n - 4) if s.get("vertical") else (80 * n - 4, 76)
                add_image(bp, "P_%d" % i, "L_Paper", PAPER, pos=(c * S - 4, r * S - 3), size=size)
            if ch == BLANK:
                if s.get("push"):       # wooden frame: only tiles fit in here
                    add_image(bp, "PF_%d" % i, "L_Paper", (0.10, 0.045, 0.012, 1), pos=(c * S - 4, r * S - 3), size=(78, 76))
                    add_image(bp, "U_%d" % i, "L_Decor", PAPER, pos=(c * S + 3, r * S + 4), size=(64, 62))
                if s.get("swap"):       # underline = this word can be exchanged
                    add_image(bp, "U_%d" % i, "L_Decor", RB.INK_SWAP, pos=(c * S + 2, r * S + 66), size=(66, 5))
                add_cell(bp, "Blank_%d" % i, "L_Blank", s.get("start") or ch, c * S, r * S, SIZE, RB.INK_SWAP if s.get("swap") else RB.INK_OPEN)
            else:
                add_cell(bp, "W_%d_%d" % (i, j), "L_Decor", ch, c * S, r * S, SIZE, INKC if blank else HINT)
    bl, np = effects(d)
    for tag, group in (("SB", bl), ("SN", np)):
        for i, (_h, show, _f) in enumerate(group):
            for j, q in enumerate(show):
                add_cell(bp, "%s_%d_%d" % (tag, i, j), "L_Decor", q["char"], q["col"] * S, q["row"] * S, SIZE, rgba(q["color"])).set_visibility(GONE)
                if q["char"] == LAMP:
                    lamps.append(("%s_%d_%d" % (tag, i, j), q["col"] * S, q["row"] * S))
    for k, o in start_options(d):       # what the sentences say at the beginning is already true
        for r, c in o.get("hide", []):
            L.find_widget(bp, "%s_%d_%d" % (PRE[d["legend"][rows[r][c]]["layer"]][1], r, c)).set_visibility(GONE)
        for j in range(len(o.get("show", []))):
            L.find_widget(bp, "SB_%d_%d" % (k, j)).set_visibility(SHOWN)
    add_token(bp, "Tok_Goal", "WorldCanvas", d["goal"]["char"], goal[0], goal[1], rgba(d["goal"]["color"]), (0, 0, 0, 0) if d["goal"]["char"] == LAMP else back, 54)
    if d["goal"]["char"] == LAMP:
        lamps.append(("Tok_Goal", goal[0], goal[1]))
    ls = F["lamp"]["size"]
    for i, (_n, x, y) in enumerate(lamps):
        w = tint(picture(bp, "Glow_%d" % i, "L_Glow", tex("glow"), (0, 0, 0, 0), pos=(x + 36, y + 36), size=(ls, ls), align=(0.5, 0.5)), F["lamp"]["color"])
        w.set_render_opacity(0.0)
    place(add(bp, unreal.CanvasPanel, "L_Monster", "WorldCanvas"), fill=True)
    for i, (ch, r, c) in enumerate(positions(d, d["monsters"])):
        add_token(bp, "M_%d" % i, "L_Monster", d["monsters"][ch]["char"], c * S, r * S, rgba(d["monsters"][ch]["color"]), back, SIZE)
    place(add(bp, unreal.CanvasPanel, "L_Mood", "WorldCanvas"), fill=True)      # one "asleep" mark per monster
    for i, (ch, r, c) in enumerate(positions(d, d["monsters"])):
        add_text(bp, "Mood_%d" % i, "L_Mood", "眠", 22, (0.35, 0.6, 1.0, 1), pos=(c * S + 44, r * S - 14)).set_visibility(GONE)
    add_token(bp, "Tok_Player", "WorldCanvas", "我", player[0], player[1], tuple(F["player"]["text"]), tuple(F["player"]["tile"]), 54)
    ms = F["player"]["marker_size"]
    picture(bp, "Img_PlayerMark", "WorldCanvas", tex("marker"), GOLD, pos=player, size=(ms, ms), align=(0.5, 1.0))
    t = add_token(bp, "Tip_Space", "WorldCanvas", "空白鍵", 0, 0, (0.02, 0.02, 0.02, 1), (1.0, 0.8, 0.25, 0.95), 22, 4)
    place(t, align=(0.5, 1.0))
    t.set_visibility(GONE)
    hud(bp, d)
    return [n for n, _x, _y in lamps]


def hud(bp, d):
    for i, (y, h) in enumerate(((0, 130), (830, 250))):
        add_image(bp, "Img_Strip%d" % i, "Stage", (0.004, 0.004, 0.006, 0.82), pos=(0, y), size=(1920, h)).set_visibility(SHOWN)
        add_image(bp, "Img_Line%d" % i, "Stage", (0.38, 0.31, 0.21, 0.5), pos=(0, 129 if i == 0 else 830), size=(1920, 1)).set_visibility(SHOWN)
    add_text(bp, "Txt_Region", "Stage", "", 30, GOLD, pos=(40, 40), align=(0, 0.5))
    for i in range(RB.NHEART):
        picture(bp, "Heart_%d" % i, "Stage", tex("heart_full"), (0.7, 0.04, 0.03, 1), pos=(40 + 46 * i, 72), size=(40, 40))
    add_text(bp, "Txt_Feedback", "Stage", d["intro"], 28, (0.72, 0.72, 0.76, 1), pos=(915, 64), align=(0.5, 0.5), justify="CENTER").set_editor_property("wrap_text_at", 960.0)
    small_button(bp, "Btn_Hint", "Stage", "提示 H", (1495, 64))
    small_button(bp, "Btn_Bag", "Stage", "背包 B", (1660, 64))
    small_button(bp, "Btn_Pause", "Stage", "暫停 P", (1825, 64))
    for i in range(8):
        slot(bp, i, "Stage", (588 + 94 * i, 860))
        add_text(bp, "Txt_Num%d" % i, "Stage", str(i + 1), 14, (0.3, 0.27, 0.2, 1), pos=(632 + 94 * i, 960), align=(0.5, 0.5), justify="CENTER")
    add_text(bp, "Txt_Keys", "Stage", "WASD 移動　　空白鍵 互動　　1-8 選字（連選兩字就合成）　　X 拆字　　B 背包　　H 提示　　R 歸位", 20, (0.46, 0.44, 0.40, 1), pos=(960, 1020), align=(0.5, 0.5), justify="CENTER")
    H = RB.FEEL["hand"]         # one big slot for the word that is selected
    place(add(bp, unreal.CanvasPanel, "HandPanel", "Stage"), pos=(H["x"], H["y"]), size=(H["size"], H["size"])).set_visibility(SHOWN)
    picture(bp, "Img_Hand", "HandPanel", tex("hand_slot") or tex("slot"), INK, pos=(0, 0), size=(H["size"], H["size"]))
    add_text(bp, "Txt_Hand", "HandPanel", "", H["font"], tuple(H["text"]), pos=(H["size"] / 2, H["size"] / 2), align=(0.5, 0.5), justify="CENTER")
    add_text(bp, "Txt_HandLabel", "Stage", H["label"], H["label_font"], (0.5, 0.44, 0.33, 1), pos=(H["label_x"], H["label_y"]), align=(0.5, 0.5), justify="CENTER")
    small_button(bp, "Btn_Answer", "Stage", "T 解答 2:00", (1812, 905), size=(186, 60), font=22)
    # region banner
    place(add(bp, unreal.CanvasPanel, "BannerPanel", "Stage"), pos=(0, 0), size=(1920, 1080)).set_visibility(SHOWN)
    add_image(bp, "Img_Banner", "BannerPanel", (0.004, 0.004, 0.006, 0.75), pos=(960, 300), size=(760, 130), align=(0.5, 0.5))
    add_text(bp, "Txt_Banner", "BannerPanel", "", 56, GOLD, pos=(960, 300), align=(0.5, 0.5), justify="CENTER")
    # hurt flash
    f = add_image(bp, "Img_Flash", "Stage", (0.5, 0.01, 0.01, 0.6), pos=(0, 0), size=(1920, 1080))
    f.set_visibility(SHOWN)
    f.set_render_opacity(0.0)
    # backpack window
    place(add(bp, unreal.CanvasPanel, "BagPanel", "Stage"), pos=(360, 135), size=(1200, 700))
    picture(bp, "Img_BagBG", "BagPanel", tex("bag_panel"), INK, pos=(0, 0), size=(1200, 700))
    add_text(bp, "Txt_BagTitle", "BagPanel", "背包", 40, GOLD, pos=(600, 75), align=(0.5, 0.5), justify="CENTER")
    for i in range(8, RB.NSLOT):
        k = i - 8
        slot(bp, i, "BagPanel", (228 + 94 * (k % 8), 125 + 94 * (k // 8)))
    add_text(bp, "Txt_BagInfo", "BagPanel", "", 28, (0.8, 0.75, 0.65, 1), pos=(600, 350), align=(0.5, 0.5), justify="CENTER")
    small_button(bp, "Btn_Split", "BagPanel", "拆字 X", (510, 415))
    small_button(bp, "Btn_BagClose", "BagPanel", "關閉 B", (690, 415))
    w = add_text(bp, "Txt_Dict", "BagPanel", "", 26, (0.62, 0.57, 0.46, 1), pos=(170, 475), align=(0, 0))
    w.set_editor_property("auto_wrap_text", True)
    place(w, size=(860, 150), auto=False)
    L.find_widget(bp, "BagPanel").set_visibility(GONE)
    # dialogue
    q = json.load(open(os.path.join(HERE, "data", "dialog.json"), encoding="utf-8"))        # above the slots, so the words one carries stay visible; layout by Gemini (T023)
    place(add(bp, unreal.CanvasPanel, "DialogPanel", "Stage"), pos=(q["x"], q["y"]), size=(q["w"], q["h"]))
    picture(bp, "Img_DialogBG", "DialogPanel", tex("dialog_panel"), INK, pos=(0, 0), size=(q["w"], q["h"]))
    picture(bp, "Img_Portrait", "DialogPanel", tex("npc1"), (0, 0, 0, 0), pos=(q["portrait_x"], q["portrait_y"]), size=(q["portrait_size"], q["portrait_size"]))
    add_text(bp, "Txt_DialogName", "DialogPanel", "", q["name_font"], GOLD, pos=(q["name_x"], q["name_y"]), align=(0, 0))
    w = add_text(bp, "Txt_DialogText", "DialogPanel", "", q["text_font"], (0.85, 0.83, 0.78, 1), pos=(q["text_x"], q["text_y"]), align=(0, 0))
    w.set_editor_property("auto_wrap_text", True)
    place(w, size=(q["text_w"], q["text_h"]), auto=False)
    add_text(bp, "Txt_DialogNext", "DialogPanel", "點畫面或按空白鍵", q["next_font"], (0.4, 0.36, 0.28, 1), pos=(q["next_x"], q["next_y"]), align=(1, 0.5))
    L.find_widget(bp, "DialogPanel").set_visibility(GONE)


# ---------------------------------------------------------------- graphs + data
def graphs(bp, d, lamps=()):
    g = G(bp, "EventGraph")
    ev = g.event("Construct", (0, 0))
    nodes, x = [], 300
    pairs = [("Player", "Tok_Player"), ("Door", "Tok_Goal"), ("Prompt", "Tip_Space"), ("PromptText", "T_Tip_Space"), ("World", "WorldCanvas"), ("Feedback", "Txt_Feedback"),
             ("DialogBox", "DialogPanel"), ("BagBox", "BagPanel"), ("Flash", "Img_Flash"), ("Banner", "BannerPanel"), ("RegionText", "Txt_Region"),
             ("BannerText", "Txt_Banner"), ("DialogName", "Txt_DialogName"), ("DialogText", "Txt_DialogText"), ("BagInfo", "Txt_BagInfo"),
             ("DictText", "Txt_Dict"), ("RegionImg", "Img_Region"), ("AnswerText", "Txt_Answer"), ("AnswerButton", "Btn_Answer"), ("Portrait", "Img_Portrait"),
             ("PlayerGlow", "Img_PlayerGlow"), ("PlayerMark", "Img_PlayerMark"), ("HandBox", "HandPanel"), ("HandText", "Txt_Hand"), ("GlowPanel", "L_Glow")]
    pairs += [(n + "Panel", "L_" + n) for n in ["Block", "Fill", "Push", "Hazard", "Monster", "Pickup", "Source", "Npc", "Stele", "Blank", "Word", "Mood"]]
    for var, widget in pairs:
        s = g.set(var, (x, 0))
        g.link(g.get(widget, (x - 100, 150)), widget, s, var)
        nodes.append(s)
        x += 250
    sl = ["Txt_Slot%d" % i for i in range(RB.NSLOT)]
    for var, names in [("Slots", sl), ("SlotButtons", ["Btn_Slot%d" % i for i in range(RB.NSLOT)]), ("TextList", sl + ["Blank_%d" % i for i in range(len(d["blanks"]))]),
                       ("Hearts", ["Heart_%d" % i for i in range(RB.NHEART)]), ("SnapPanels", ["L_" + n for n in SNAP])] + ([("Lamps", list(lamps))] if lamps else []):
        ma = g.node("/Script/BlueprintGraph.K2Node_MakeArray", (x - 50, 250))
        for _ in names[1:]:
            L.add_node_input_pin(bp, "EventGraph", ma)
        for i, n in enumerate(names):
            g.link(g.get(n, (x - 300, 250 + 50 * i)), n, ma, "[%d]" % i)
        s = g.set(var, (x, 0))
        g.link(ma, "Array", s, var)
        nodes.append(s)
        x += 300
    g.chain(ev, *nodes, g.me("InitLevel", (x, 0)))
    tk = g.event("Tick", (0, 1700))
    lt = g.me("LevelTick", (300, 1700))
    g.link(tk, "InDeltaTime", lt, "Dt")
    g.chain(tk, lt)
    y = 2000
    for i in range(RB.NSLOT):
        g.chain(g.widget_event("Btn_Slot%d" % i, pos=(0, y)), g.me("OnSlotClicked", (300, y), Index=i))
        y += 150
    for b, fn in (("Btn_Pause", "OpenPause"), ("Btn_Hint", "ShowHint"), ("Btn_Answer", "ShowAnswer"), ("Btn_Bag", "ToggleBag"), ("Btn_BagClose", "ToggleBag"), ("Btn_Split", "SplitSelected")):
        g.chain(g.widget_event(b, pos=(0, y)), g.me(fn, (300, y)))
        y += 150
    compile_save(bp)

    rows = d["rows"]
    bl, np = effects(d)
    mon = {(r, c): i for i, (_ch, r, c) in enumerate(positions(d, d["monsters"]))}
    swaps = {k for k, (i, _o) in enumerate(options(d)) if d["blanks"][i].get("swap")}
    behave = [[(mon[tuple(q["monster"])], MODES[q["mode"]]) for q in o.get("behave", [])] for _i, o in options(d)]
    for fn, tag, group in (("OnBlankSolved", "SB", bl), ("OnBlankUndo", "SB", bl), ("OnBehave", "SB", bl), ("OnNpcDone", "SN", np)):
        if not L.add_function_override(bp, fn):
            raise RuntimeError("override failed " + fn)
        g = G(bp, fn)
        prev, y = (g.entry(), "then"), 0
        for i, (hide, show, fb) in enumerate(group):
            acts = [("vis", "%s_%d_%d" % (PRE[d["legend"][rows[r][c]]["layer"]][1], r, c), "Hidden") for r, c in hide]
            acts += [("vis", "%s_%d_%d" % (tag, i, j), "HitTestInvisible") for j in range(len(show))]
            acts += [("feedback", fb)] if fb else []
            modes = []
            if fn == "OnBlankUndo":
                acts = [(a[0], a[1], "HitTestInvisible" if a[2] == "Hidden" else "Hidden") for a in acts if a[0] == "vis"] if i in swaps else []
                modes = [(m, 0) for m, _v in behave[i]] if i in swaps else []
            elif fn == "OnBehave":
                acts, modes = [], behave[i]
            if not acts and not modes:
                continue
            eq = g.call(KML, "EqualEqual_IntInt", (200, y + 150), B=i)
            g.link(g.entry(), "Index", eq, "A")
            b = g.branch((400, y))
            g.link(eq, "ReturnValue", b, "Condition")
            g.link(prev[0], prev[1], b, "execute")
            last = (b, "then")
            for m, v in modes:
                n = g.call(KAL, "Array_Set", (700 + 300 * m, y + 200), bSizeToFit=True)
                g.link(g.get("MonsterMode", (550 + 300 * m, y + 330)), "MonsterMode", n, "TargetArray")
                g.defaults(n, {"Index": m, "Item": v})
                g.link(last[0], last[1], n, "execute")
                last = (n, "then")
            if acts:
                run_actions(g, last, acts, 700, y)
            prev, y = (b, "else"), y + 400
        compile_save(bp)


def source_caps(d, num):
    """How many copies of every endless word the verified route carries at most (at least one)."""
    routes = json.load(open(os.path.join(HERE, "data", "routes.json"), encoding="utf-8"))
    return caps_of(d, routes.get(str(num), d["walkthrough"]))


def caps_of(d, route):
    from collections import Counter
    parts = {c: (a, b) for a, b, c in d["recipes"]}
    comb = {(a, b): c for a, b, c in d["recipes"]}
    comb.update({(b, a): c for a, b, c in d["recipes"]})
    caps = {q["char"]: 1 for q in d["pickups"].values() if q.get("infinite")}
    bag, shown = Counter(), {i: b.get("start", "") for i, b in enumerate(d["blanks"])}
    for s in route:
        if s[0] == "pick":
            q = d["pickups"][d["rows"][s[1]][s[2]]]
            w = q["char"]
            if q.get("infinite"):
                have = bag[w]
                if w in parts:
                    a, b = parts[w]
                    have += bag[a] // 2 if a == b else min(bag[a], bag[b])
                caps[w] = max(caps[w], have + 1)
            bag[w] += 1
        elif s[0] == "combine":
            bag[s[1]] -= 1; bag[s[2]] -= 1; bag[comb[(s[1], s[2])]] += 1
        elif s[0] == "split":
            bag[s[1]] -= 1
            for x in parts[s[1]]:
                bag[x] += 1
        elif s[0] in ("fill", "swap"):
            bag[s[2]] -= 1
            if shown[s[1]]:
                bag[shown[s[1]]] += 1
            shown[s[1]] = s[2]
        elif s[0] == "take":
            bag[shown[s[1]]] += 1
            shown[s[1]] = ""
        elif s[0] == "give":
            bag[s[2]] -= 1
            bag[d["npcs"][s[1]].get("give", "")] += 1
        elif s[0] == "talk" and not d["npcs"][s[1]].get("want"):
            bag[d["npcs"][s[1]].get("give", "")] += 1

    def atoms(x):
        return atoms(parts[x][0]) + atoms(parts[x][1]) if x in parts else Counter([x])
    for b in d["blanks"]:           # every other accepted answer must stay possible too, e.g. two fires for one word
        for o in b["options"]:
            need = atoms(o["answer"])
            for w in caps:
                for k, n in atoms(w).items():
                    if need[k]:
                        caps[w] = max(caps[w], -(-need[k] // n))
    return caps


def data(bp, d, num=0):
    esc = lambda t: str(t).replace("\\", "\\\\").replace('"', '\\"')
    arr = lambda v: "(" + ",".join('"%s"' % esc(t) for t in v) + ")"
    vec = lambda v: "(" + ",".join("(X=%f,Y=%f)" % p for p in v) + ")"
    rows = d["rows"]
    cols = len(rows[0])
    rec = [(a + "+" + b, c) for a, b, c in d["recipes"]] + [(b + "+" + a, c) for a, b, c in d["recipes"] if a != b]
    set_cdo(bp, "RecipeMap", "(" + ",".join('("%s","%s")' % p for p in rec) + ")")
    set_cdo(bp, "SplitMap", "(" + ",".join('("%s","%s+%s")' % (c, a, b) for a, b, c in d["recipes"]) + ")")
    bm, k = [], 0
    for i, b in enumerate(d["blanks"]):
        for o in b["options"]:
            bm.append('("%d:%s",%d)' % (i, o["answer"], k))
            k += 1
    set_cdo(bp, "BlankMap", "(" + ",".join(bm) + ")")
    reg = []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != " ":
                hit = [i for i, q in enumerate(d["regions"]) if q["rect"][0] <= r <= q["rect"][2] and q["rect"][1] <= c <= q["rect"][3]]
                if hit:
                    reg.append("(%d,%d)" % (c * 1000 + r, hit[0]))
    set_cdo(bp, "RegionMap", "(" + ",".join(reg) + ")")
    set_cdo(bp, "RegionNames", arr(q["name"] for q in d["regions"]))
    N = [d["npcs"][q] for q in npc_order(d)]
    for var, f in (("NpcName", lambda n: n["name"]), ("NpcTalk", lambda n: "|".join(n["talk"])), ("NpcThanks", lambda n: "|".join(n.get("thanks", []))),
                   ("NpcAfter", lambda n: "|".join(n.get("after", []))), ("NpcWant", lambda n: n.get("want", "")), ("NpcGive", lambda n: n.get("give", ""))):
        set_cdo(bp, var, arr(f(n) for n in N))
    faces = [tex("npc%d" % i) for i in range(1, 6)]
    set_cdo(bp, "Portraits", "(" + ",".join(ref(t) if t else "None" for t in faces) + ")")
    set_cdo(bp, "NpcPortrait", "(" + ",".join(str(int(n.get("portrait", "npc0")[3:]) - 1 if n.get("portrait", "") and faces[int(n["portrait"][3:]) - 1] else -1) for n in N) + ")")
    M = [(d["monsters"][ch], r, c) for ch, r, c in positions(d, d["monsters"])]
    set_cdo(bp, "MonsterName", arr(m[0]["char"] for m in M))
    set_cdo(bp, "MonsterWeak", arr(",".join(m[0].get("weak", [])) for m in M))
    set_cdo(bp, "MonsterDrop", arr(m[0].get("drop", "") for m in M))
    set_cdo(bp, "MonsterDirs", vec((m[0]["dir"][0] * S, m[0]["dir"][1] * S) for m in M))
    set_cdo(bp, "MonsterStart", vec((c * S, r * S) for _m, r, c in M))
    set_cdo(bp, "StoneStart", vec((c * S, r * S) for r, row in enumerate(rows) for c, ch in enumerate(row) if d["legend"].get(ch, {}).get("layer") == "push"))
    arts = [tex(q.get("art", "")) if q.get("art") else None for q in d["regions"]]
    set_cdo(bp, "RegionArt", "(" + ",".join(ref(t) if t else "None" for t in arts) + ")")
    for var, n in (("HeartFull", "heart_full"), ("HeartEmpty", "heart_empty")):
        if tex(n):
            set_cdo(bp, var, ref(tex(n)).strip('"'))
    set_cdo(bp, "Prologue", "|".join(d["prologue"]))
    set_cdo(bp, "Epilogue", "|".join(d["epilogue"]))
    set_cdo(bp, "BlankCount", str(len(d["blanks"])))
    set_cdo(bp, "SfxMap", "(" + ",".join('("%s",%s)' % (n, A.wave_ref("sfx_" + n)) for n in A.SFX if A.wave_ref("sfx_" + n) != "None") + ")")
    A.set_music(bp, num or "rpg")
    set_cdo(bp, "BlankSwap", arr("1" if b.get("swap") else "0" for b in d["blanks"]))
    set_cdo(bp, "BlankPush", arr("1" if b.get("push") else "0" for b in d["blanks"]))
    set_cdo(bp, "BlankBorrow", arr("1" if b.get("borrow") else "0" for b in d["blanks"]))
    tiles = [(d["legend"][ch]["char"], c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if d["legend"].get(ch, {}).get("layer") == "word"]
    set_cdo(bp, "WordChars", arr(q[0] for q in tiles))
    set_cdo(bp, "WordStart", vec((c * S, r * S) for _q, c, r in tiles))
    set_cdo(bp, "EffSolves", arr("1" if o.get("solves", True) else "0" for _i, o in options(d)))
    tips = json.load(open(os.path.join(HERE, "data", "tips.json"), encoding="utf-8"))["stage_%d" % num if num else "rpg"]
    order = npc_order(d)
    key = lambda k: "n%d" % order.index(k[1:]) if k[0] == "n" else k
    set_cdo(bp, "StepKey", arr(key(q["key"]) for q in tips))
    set_cdo(bp, "StepTip", arr(q["tip"] for q in tips))
    set_cdo(bp, "StepAnswer", arr("|".join(q["answer"]) for q in tips))
    set_cdo(bp, "EffKey", arr("%d:%s" % (i, o["answer"] if d["blanks"][i].get("swap") else "*") for i, o in options(d)))
    set_cdo(bp, "SourceCap", "(" + ",".join('("%s",%d)' % kv for kv in source_caps(d, num).items()) + ")")
    set_cdo(bp, "LampLines", arr(RB.LINES["lamps"]))
    clear = d.get("clear") or dict(title=d["title"], sub="字境旅程・完", button="返回主畫面")
    set_cdo(bp, "LevelNumber", str(num))
    if num:
        set_cdo(bp, "SaveSlot", "Stage%d" % num)
    for var, t in (("ClearTitle", clear["title"]), ("ClearSub", clear["sub"]), ("ClearButton", clear["button"]), ("MonsterMsg", "你被撞倒了，失去一顆心。")):
        set_cdo(bp, var, 'INVTEXT("%s")' % esc(t))
    mv = RB.FEEL["move"]
    for var, v in (("WorldW", cols * S), ("WorldH", len(rows) * S), ("MoveDelay", mv["step_seconds"]), ("FirstRepeat", mv["first_repeat_seconds"]),
                   ("GlideSpeed", S / mv["step_seconds"] * 1.04)):      # a slide ends just before the next step starts
        set_cdo(bp, var, "%f" % v)
    name = bp.get_name()
    set_cdo(bp, "SelfClass", "/Game/%s.%s_C" % (name, name))
    set_cdo(bp, "NextLevelClass", "/Game/WBP_Menu.WBP_Menu_C")
    set_cdo(bp, "MenuClass", "/Game/WBP_Menu.WBP_Menu_C")
    EAL.save_loaded_asset(bp, False)


def build_title(d):
    from build_ui import button_to, seal
    bp = new_widget_bp("/Game/WBP_RpgTitle", replace=True)
    make_stage(bp, (0.004, 0.004, 0.007, 1))
    picture(bp, "Img_TitleBG", "Stage", tex("region4") or tex("title_bg"), (0.004, 0.004, 0.007, 1), pos=(0, 0), size=(1920, 1080))
    mid = dict(align=(0.5, 0.5), justify="CENTER")
    add_text(bp, "Txt_RpgTitle", "Stage", d["title"], 76, (0.86, 0.80, 0.68, 1), pos=(960, 330), **mid)
    add_image(bp, "Img_Rule", "Stage", (0.38, 0.31, 0.21, 0.85), pos=(960, 410), size=(420, 1), align=(0.5, 0.5))
    add_text(bp, "Txt_RpgSub", "Stage", "字境旅程", 28, (0.45, 0.42, 0.36, 1), pos=(960, 455), **mid)
    for i, (n, t) in enumerate((("Btn_New", "新的旅程"), ("Btn_Continue", "繼續旅程"), ("Btn_RpgBack", "返回"))):
        small_button(bp, n, "Stage", t, (960, 600 + 90 * i), size=(300, 64), font=30)
    seal(bp)
    g = G(bp, "EventGraph")
    ex = g.call(GPS, "DoesSaveGameExist", (300, 0), SlotName=RB.SLOT, UserIndex=0)
    en = g.call(WIDGET, "SetIsEnabled", (600, 0))
    g.link(g.get("Btn_Continue", (450, 150)), "Btn_Continue", en, "self")
    g.link(ex, "ReturnValue", en, "bInIsEnabled")
    g.chain(g.event("Construct", (0, 0)), ex, en)
    ev = g.widget_event("Btn_New", pos=(0, 500))
    dl = g.call(GPS, "DeleteGameInSlot", (300, 500), SlotName=RB.SLOT, UserIndex=0)
    from build_ui import go_to_widget
    first, _ = go_to_widget(g, 600, 500, PATH)
    g.chain(ev, dl)
    g.link(dl, "then", first, "execute")
    button_to(g, "Btn_Continue", 1000, widget_path=PATH)
    button_to(g, "Btn_RpgBack", 1500, widget_path="/Game/WBP_Menu")
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)


def build_map(path, d, n):
    base = unreal.load_asset(RB.BASE).generated_class()
    bp = new_widget_bp(path, parent_class=base, replace=True)
    lamps = layout(bp, d)
    L.mark_modified(bp, True)
    compile_save(bp)
    graphs(bp, d, lamps)
    data(bp, d, n)
    return bp


def run(title=True):
    d = load()
    bp = build_map(PATH, d, 0)
    if title:
        build_title(d)
    return bp


def level_path(n):
    """Level n in the new format when it exists, else the old one."""
    return "/Game/WBP_Stage%d" % n if EAL.does_asset_exist("/Game/WBP_Stage%d" % n) else "/Game/WBP_Level%d" % n


def link_stages(last=5):
    for n in range(1, last + 1):
        if EAL.does_asset_exist("/Game/WBP_Stage%d" % n):
            nxt = level_path(n + 1) if n < last else "/Game/WBP_Ending"
            bp = unreal.load_asset("/Game/WBP_Stage%d" % n)
            set_cdo(bp, "NextLevelClass", "%s.%s_C" % (nxt, nxt.rsplit("/", 1)[1]))
            EAL.save_loaded_asset(bp, False)


def run_stages(ns):
    for n in ns:
        build_map("/Game/WBP_Stage%d" % n, load(n), n)
    link_stages()


OWN_PLAY = False       # True only while a play session started by these scripts is running


def start_play():
    global OWN_PLAY
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les.is_in_play_in_editor():
        raise RuntimeError("somebody is playing")
    les.editor_request_begin_play()
    OWN_PLAY = True


def end_play():
    """Ends the session only if it is ours."""
    global OWN_PLAY
    if OWN_PLAY:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
    OWN_PLAY = False


def rebuild(stages=(), base=False, chapter=False, play=False):
    """The one safe order. Everything that references a rebuilt asset is rebuilt too, then all widgets are checked:
    starting PIE with a broken widget opens a modal dialog that blocks the editor."""
    global OWN_PLAY
    import build_ui, build_progress
    OWN_PLAY = False
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("PIE is running")
    eds = unreal.get_editor_subsystem(unreal.AssetEditorSubsystem)
    for a in EAL.list_assets("/Game", False):
        if "/WBP_" in a:
            eds.close_all_editors_for_asset(unreal.load_asset(a))
    unreal.SystemLibrary.collect_garbage()      # widgets of the last play session must be gone before assets are deleted
    if base:
        build_ui.build_pause_stage()
        RB.build()
        chapter, stages = True, [n for n in range(1, 6) if has_stage(n)]
    if chapter:
        run()
    if stages:
        run_stages(stages)
        build_progress.build_select()
    build_progress.build_menu()
    names = [a.split(".")[0] for a in EAL.list_assets("/Game", False) if "/WBP_" in a]
    bad = {n: r for n, r in ((n, L.compile_blueprint(unreal.load_asset(n))) for n in names) if r != "OK"}
    if bad:
        raise RuntimeError("broken widgets: %s" % bad)
    if play:
        start_play()
    print("rebuilt, %d widgets OK" % len(names))
