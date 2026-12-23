"""Build WBP_Level1..3 (v2) as children of WBP_LevelBase.
Level 1 is one screen; levels 2 and 3 are large character maps seen through a scrolling view."""
import json
import os
import unreal
from wg_lib import *
from build_base import slot_of, BASE

S = 80
SIZE = 52
HINT = (0.62, 0.62, 0.68, 1.0)
PICK = (1.0, 0.62, 0.12, 1.0)
BLANKC = (1.0, 0.85, 0.1, 1.0)
TREE, WATER, GRASS = (0.05, 0.42, 0.12, 1), (0.03, 0.22, 0.95, 1), (0.02, 0.12, 0.05, 1)
STONE, WALL, FOG = (0.42, 0.42, 0.48, 1), (0.2, 0.2, 0.26, 1), (0.3, 0.33, 0.42, 1)
FIRE, ASH, VOID = (1.0, 0.16, 0.02, 1), (0.22, 0.10, 0.07, 1), (0.16, 0.03, 0.42, 1)
WOLF, SNAKE, SHADOW = (0.95, 0.08, 0.05, 1), (0.72, 0.12, 0.85, 1), (0.6, 0.35, 1.0, 1)
BRIDGE = (0.45, 0.22, 0.06, 1)
LAYERS = ["L_Decor", "L_Blank", "L_Block", "L_Fill", "L_Hazard", "L_Blink", "L_Pickup", "L_Push"]
SHOWN = unreal.SlateVisibility.HIT_TEST_INVISIBLE
GONE = unreal.SlateVisibility.HIDDEN


# ---------------------------------------------------------------- frame + HUD
def frame(bp, title, bg, view_y, view_h, world_w, world_h):
    s = make_stage(bp, bg)
    v = place(add(bp, unreal.CanvasPanel, "View", s), pos=(0, view_y), size=(1920, view_h))
    v.set_clipping(unreal.WidgetClipping.CLIP_TO_BOUNDS)
    v.set_visibility(SHOWN)
    place(add(bp, unreal.CanvasPanel, "WorldCanvas", "View"), pos=(0, 0), size=(world_w, world_h))
    for n in LAYERS:
        place(add(bp, unreal.CanvasPanel, n, "WorldCanvas"), fill=True)


def actors(bp, player_xy, goal, back):
    """goal: (char, x, y, color)"""
    g = add_token(bp, "Tok_Goal", "WorldCanvas", goal[0], goal[1], goal[2], goal[3], back, 54)
    g.set_visibility(GONE)
    place(add(bp, unreal.CanvasPanel, "L_Monster", "WorldCanvas"), fill=True)
    add_token(bp, "Tok_Player", "WorldCanvas", "我", player_xy[0], player_xy[1], (1, 1, 1, 1), back, 54)
    t = add_token(bp, "Tip_Space", "WorldCanvas", "空白鍵", 0, 0, (0.02, 0.02, 0.02, 1), (1.0, 0.8, 0.25, 0.95), 18, 4)
    place(t, align=(0.5, 1.0))
    t.set_visibility(GONE)


def hud(bp, title, intro, lines):
    if lines:
        for i, y in enumerate((129, 830)):
            add_image(bp, "Img_Line%d" % i, "Stage", (1, 1, 1, 0.12), pos=(0, y), size=(1920, 1))
    add_text(bp, "Txt_LevelTitle", "Stage", title, 28, (0.35, 0.35, 0.42, 1), pos=(40, 60), align=(0, 0.5))
    add_text(bp, "Txt_Feedback", "Stage", intro, 30, (0.75, 0.8, 0.9, 1), pos=(960, 66), align=(0.5, 0.5), justify="CENTER")
    b = add_button(bp, "Btn_Pause", "Stage", "暫停", "Txt_Pause", pos=(1820, 64), size=(140, 64), font=28,
                   bg=(0.25, 0.25, 0.32, 1), fg=(1, 1, 1, 1))
    b.set_editor_property("is_focusable", False)
    place(add(bp, unreal.HorizontalBox, "SlotBox", "Stage"), pos=(960, 915), align=(0.5, 0.5), auto=True)
    for i in range(4):
        sb = add(bp, unreal.SizeBox, "Box_Slot%d" % i, "SlotBox")
        sb.set_width_override(96)
        sb.set_height_override(96)
        sb.slot.set_padding(unreal.Margin(8, 0, 8, 0))
        b = add(bp, unreal.Button, "Btn_Slot%d" % i, "Box_Slot%d" % i)
        b.set_editor_property("is_focusable", False)
        bs = add_text(bp, "Txt_Slot%d" % i, "Btn_Slot%d" % i, "", 44, (0.03, 0.03, 0.03, 1), justify="CENTER").slot
        bs.set_horizontal_alignment(unreal.HorizontalAlignment.H_ALIGN_CENTER)
        bs.set_vertical_alignment(unreal.VerticalAlignment.V_ALIGN_CENTER)
    add_text(bp, "Txt_Keys", "Stage", "WASD 移動　　空白鍵 互動　　1-4 或滑鼠 選字　　P 暫停", 20, (0.25, 0.25, 0.3, 1),
             pos=(960, 1010), align=(0.5, 0.5), justify="CENTER")


def sentence(bp, prefix, text, x, y, color=HINT, vertical=False):
    """Walkable words on the floor; □ becomes blank widget <prefix>."""
    for i, ch in enumerate(text):
        px, py = (x, y + S * i) if vertical else (x + S * i, y)
        if ch == BLANK:
            add_cell(bp, prefix, "L_Blank", ch, px, py, SIZE, BLANKC)
        else:
            add_cell(bp, "%s_%d" % (prefix, i), "L_Decor", ch, px, py, SIZE, color)


# ---------------------------------------------------------------- shared graphs
def register_graph(bp):
    g = G(bp, "EventGraph")
    ev = g.event("Construct", (0, 0))
    nodes, x = [], 300
    pairs = [("Player", "Tok_Player"), ("Door", "Tok_Goal"), ("Prompt", "Tip_Space"), ("World", "WorldCanvas"), ("Feedback", "Txt_Feedback")]
    pairs += [(n + "Panel", "L_" + n) for n in ["Block", "Fill", "Push", "Hazard", "Blink", "Monster", "Pickup", "Blank"]]
    for var, widget in pairs:
        s = g.set(var, (x, 0))
        g.link(g.get(widget, (x - 100, 150)), widget, s, var)
        nodes.append(s)
        x += 260
    for var, prefix in [("Slots", "Txt_Slot"), ("SlotButtons", "Btn_Slot")]:
        ma = g.node("/Script/BlueprintGraph.K2Node_MakeArray", (x - 50, 250))
        for _ in range(3):
            L.add_node_input_pin(bp, "EventGraph", ma)
        for i in range(4):
            g.link(g.get("%s%d" % (prefix, i), (x - 300, 250 + 50 * i)), "%s%d" % (prefix, i), ma, "[%d]" % i)
        s = g.set(var, (x, 0))
        g.link(ma, "Array", s, var)
        nodes.append(s)
        x += 300
    g.chain(ev, *nodes, g.me("InitLevel", (x, 0)))
    tk = g.event("Tick", (0, 1500))
    lt = g.me("LevelTick", (300, 1500))
    g.link(tk, "InDeltaTime", lt, "Dt")
    g.chain(tk, lt)
    for i in range(4):
        g.chain(g.widget_event("Btn_Slot%d" % i, pos=(0, 600 + 150 * i)), g.me("OnSlotClicked", (300, 600 + 150 * i), Index=i))
    g.chain(g.widget_event("Btn_Pause", pos=(0, 1250)), g.me("OpenPause", (300, 1250)))


def actions_graph(bp, per_index):
    """per_index: list (by blank index) of action lists."""
    if not L.add_function_override(bp, "OnBlankSolved"):
        raise RuntimeError("override OnBlankSolved failed")
    g = G(bp, "OnBlankSolved")
    e = g.entry()
    prev, y = (e, "then"), 0
    for idx, actions in enumerate(per_index):
        eq = g.call(KML, "EqualEqual_IntInt", (200, y + 150), B=idx)
        g.link(e, "Index", eq, "A")
        b = g.branch((400, y))
        g.link(eq, "ReturnValue", b, "Condition")
        g.link(prev[0], prev[1], b, "execute")
        run_actions(g, (b, "then"), actions, 700, y)
        prev = (b, "else")
        y += 400


def run_actions(g, prev, actions, x, y):
    for a in actions:
        if a[0] == "feedback":
            n = g.me("ShowFeedback", (x, y), Msg=a[1])
        else:
            kind, name, val = a
            w = g.get(name, (x - 120, y + 180))
            if kind == "vis":
                n = g.call(WIDGET, "SetVisibility", (x, y), InVisibility=val)
            elif kind == "icolor":
                n = g.call(IMG, "SetColorAndOpacity", (x, y), InColorAndOpacity=val)
            else:
                raise RuntimeError("unknown action " + kind)
            g.link(w, name, n, "self")
        g.link(prev[0], prev[1], n, "execute")
        prev = (n, "then")
        x += 320


def finish(bp, path, answers, clear, floats=(), dirs=(), msgs=()):
    compile_save(bp)
    set_cdo(bp, "LevelNumber", path[-1])
    q = lambda t: 'INVTEXT("%s")' % t
    set_cdo(bp, "BlankAnswers", "(" + ",".join('"%s"' % a for a in answers) + ")")
    for p, t in zip(("ClearTitle", "ClearSub", "ClearButtonText"), clear):
        set_cdo(bp, p, q(t))
    for p, t in msgs:
        set_cdo(bp, p, q(t))
    for p, v in floats:
        set_cdo(bp, p, "%f" % v)
    if dirs:
        set_cdo(bp, "MonsterDirs", "(" + ",".join("(X=%f,Y=%f)" % d for d in dirs) + ")")
    set_cdo(bp, "SelfClass", "%s.%s_C" % (path, path.rsplit("/", 1)[1]))
    EAL.save_loaded_asset(bp, False)


def new_level(path):
    return new_widget_bp(path, parent_class=unreal.load_asset(BASE).generated_class(), replace=True)


def wire(bp, actions):
    L.mark_modified(bp, True)
    compile_save(bp)
    register_graph(bp)
    compile_save(bp)
    actions_graph(bp, actions)


# ---------------------------------------------------------------- level 1: one dark room
def level1():
    path, bg = "/Game/WBP_Level1", (0, 0, 0, 1)
    bp = new_level(path)
    gx, gy = (lambda c: 550 + S * c), (lambda r: 260 + S * r)
    frame(bp, "", bg, 0, 1080, 1920, 1080)
    place(add(bp, unreal.CanvasPanel, "WallGroup", "L_Decor"), fill=True)
    L.find_widget(bp, "WallGroup").set_visibility(GONE)
    door = (gx(5), 180)
    ring = [(x, y) for x in [470] + [gx(c) for c in range(12)] + [1510] for y in (180, 740)] + [(x, gy(r)) for r in range(6) for x in (470, 1510)]
    for i, (x, y) in enumerate(ring):
        if (x, y) != door:      # the door replaces this piece of wall
            add_cell(bp, "Wall_%d" % i, "WallGroup", "牆", x, y, SIZE, (0.5, 0.5, 0.55, 1))
    sentence(bp, "Blank_0", "需要光" + BLANK + "才能看見出路", gx(1), gy(1))
    add_cell(bp, "Pick_Sun", "L_Pickup", "日", gx(2), gy(3), SIZE, (1.0, 0.25, 0.05, 1))
    add_cell(bp, "Pick_Moon", "L_Pickup", "月", gx(8), gy(3), SIZE, (1.0, 0.8, 0.15, 1))
    actors(bp, (gx(5), gy(3)), ("門", door[0], door[1], (0.15, 1.0, 0.3, 1)), (0.005, 0.005, 0.008, 1))
    hud(bp, "第一扇門", "撿起散落的字，合成後填進「□」。", False)
    wire(bp, [[("icolor", "Img_BG", (0.022, 0.022, 0.032, 1.0)), ("vis", "WallGroup", "HitTestInvisible"),
               ("feedback", "光亮了起來。走到最上方的「門」上，按空白鍵。")]])
    finish(bp, path, ["明"], ("恭喜通關第一關！", "光照亮了出路。", "前往第二關"))


# ---------------------------------------------------------------- big maps
def check_map(rows):
    w = len(rows[0])
    for i, r in enumerate(rows):
        if len(r) != w:
            raise RuntimeError("map row %d has %d columns, expected %d" % (i, len(r), w))
    return w, len(rows)


def map_level(path, title, intro, bg, back, rows, tiles, picks, monsters, goal, goal_dim, sentences, extra, actions, answers, clear,
              floats, msgs):
    """tiles: char -> (layer, 字, color); picks: char -> (字, color); monsters: char -> (字, color, dir)."""
    cols, nrows = check_map(rows)
    bp = new_level(path)
    frame(bp, title, bg, 130, 700, cols * S, nrows * S)
    player, goal_xy, mons = None, None, []
    short = {"L_Block": "B", "L_Fill": "F", "L_Hazard": "H", "L_Blink": "K", "L_Decor": "D"}
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            x, y = c * S, r * S
            if ch == ".":
                continue
            if ch == "@":
                player = (x, y)
            elif ch == "G":
                goal_xy = (x, y)
            elif ch in tiles:
                layer, zi, col = tiles[ch]
                if layer in ("L_Push", "L_Blink"):
                    add_token(bp, "%s_%d_%d" % ("S" if layer == "L_Push" else "K", r, c), layer, zi, x, y, col, back, SIZE)
                else:
                    add_cell(bp, "%s_%d_%d" % (short[layer], r, c), layer, zi, x, y, SIZE, col)
                if layer == "L_Blink":
                    add_cell(bp, "D_%d_%d" % (r, c), "L_Decor", "燼" if zi == "火" else zi, x, y, SIZE, ASH)
            elif ch in picks:
                pn = "Pick_" + (ch if ch.isalnum() and ord(ch) < 128 else str(ord(ch)))
                if L.find_widget(bp, pn):
                    pn += "_%d_%d" % (r, c)
                add_cell(bp, pn, "L_Pickup", picks[ch][0], x, y, SIZE, picks[ch][1])
            elif ch in monsters:
                mons.append((monsters[ch], x, y))
            else:
                raise RuntimeError("unknown map char %r at %d,%d" % (ch, r, c))
    if goal_dim:
        add_cell(bp, "GoalDim", "L_Decor", goal[0], goal_xy[0], goal_xy[1], 54, goal_dim)
    for i, (text, r, c, vertical) in enumerate(sentences):
        sentence(bp, "Blank_%d" % i, text, c * S, r * S, vertical=vertical)
    for name, zi, r, c, col in extra:       # hidden floor pieces revealed by actions
        add_cell(bp, name, "L_Decor", zi, c * S, r * S, SIZE, col).set_visibility(GONE)
    actors(bp, player, (goal[0], goal_xy[0], goal_xy[1], goal[1]), back)
    for i, ((zi, col, _d), x, y) in enumerate(mons):
        add_token(bp, "M_%d" % i, "L_Monster", zi, x, y, col, back, SIZE)
    hud(bp, title, intro, True)
    wire(bp, actions(mons))
    fl = [("WorldW", cols * S), ("WorldH", nrows * S), ("ViewH", 700), ("MinX", 0), ("MinY", 0),
          ("MaxX", (cols - 1) * S), ("MaxY", (nrows - 1) * S)] + list(floats)
    finish(bp, path, answers, clear, fl, [m[0][2] for m in mons], msgs)
    return bp


# ---------------------------------------------------------------- level 2: forest and rivers
MAP2 = [
    #         1         2         3
    # 2345678901234567890123456789012345
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
    "T.........TW............WWW....W...T",
    "T..,....,.TW.,....T.....WWW.v..W...T",
    "T.T.....T.TW>...........WWW....W.G.T",
    "T.T.....,.TW..T...T..Td.WWW..S.W...T",
    "T.....S....W............WWW....W...T",
    "T.@...a...TW....T.......WWW....W...T",
    "T.......T.TW............WWW....W...T",
    "T...S.....TW.T....T.....WWW..S.W...T",
    "T.........TW............WWW....W...T",
    "T,..T..S..TW..T....T.T..WWW....W...T",
    "T.T.......TW...........<WWW...^W...T",
    "T.........TW.c........b.WWW....W.,.T",
    "TTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTTT",
]
BRIDGE_CELLS = [(6, 24), (6, 25), (6, 26)]


def level2():
    def actions(mons):
        wolves = [("vis", "M_%d" % i, "Hidden") for i, m in enumerate(mons) if m[0][0] == "狼"]
        return [wolves + [("feedback", "烈焰照亮林間，狼群四散而逃。")],
                [a for r, c in BRIDGE_CELLS for a in (("vis", "F_%d_%d" % (r, c), "Hidden"), ("vis", "Bridge_%d" % c, "HitTestInvisible"))]
                + [("feedback", "喬木橫臥河面，化為一座橋。")]]
    map_level(
        "/Game/WBP_Level2", "第二扇門・林與河", "填滿「□」、推石渡溪，點亮對岸的「燈」。", (0.003, 0.010, 0.008, 1), (0.003, 0.010, 0.008, 1), MAP2,
        tiles={"T": ("L_Block", "樹", TREE), "W": ("L_Fill", "水", WATER), "S": ("L_Push", "石", STONE), ",": ("L_Decor", "草", GRASS)},
        picks={"a": ("火", PICK), "b": ("火", PICK), "c": ("木", PICK), "d": ("喬", PICK)},
        monsters={">": ("狼", WOLF, (80, 0)), "<": ("狼", WOLF, (-80, 0)), "x": ("狼", WOLF, (0, 0)),
                  "v": ("蛇", SNAKE, (0, 80)), "^": ("蛇", SNAKE, (0, -80))},
        goal=("燈", (1.0, 0.75, 0.15, 1)), goal_dim=(0.12, 0.10, 0.06, 1),
        sentences=[("雙火成" + BLANK + "，狼群自散", 5, 13, False), ("河上無" + BLANK + "，喬木可成", 9, 13, False),
                   ("溪水擋路，推石入水", 9, 1, False)],
        extra=[("Bridge_%d" % c, "橋", r, c, BRIDGE) for r, c in BRIDGE_CELLS],
        actions=actions, answers=["炎", "橋"],
        clear=("恭喜通關第二關！", "燈火亮起，森林安靜地退去。", "前往第三關"),
        floats=[("MonsterInterval", 0.6)], msgs=[("MonsterMsg", "你被林中的野獸撲倒了。")])


# ---------------------------------------------------------------- level 3: fog, flames, abyss
def _row3(a, p1, p2, c, edge=False):
    if edge:
        return "#" * 40
    return "#" + a + "F" + "." + "f" + p1 + "f" + p2 + "f" + "...." + "VVVVV" + c + "#"


MAP3 = [
    _row3("", "", "", "", True),
    _row3("..........", "..", "..", ".........."),
    _row3("........x.", "..", "..", ".........."),
    _row3("..#....#..", "p.", "..", ".#..##..#."),
    _row3(".m#....#..", "..", "..", ".#j......."),
    _row3("..#....#..", "..", "..", "....##...y"),
    _row3("@.........", "..", "..", ".....G...."),
    _row3("...##.....", "..", "..", ".##....##."),
    _row3("..........", "..", "..", "....>....."),
    _row3(".#....##..", "..", ".q", ".##....##."),
    _row3(".#.k..#...", "..", "..", "......t..."),
    _row3("..........", "..", "..", ".........."),
    _row3("", "", "", "", True),
]
PATH3 = [(r, c) for r in (5, 6) for c in range(24, 29)]


def level3():
    def actions(mons):
        a1 = [("vis", "B_%d_11" % r, "Hidden") for r in range(1, 12)] + [("vis", "M_0", "Hidden"), ("feedback", "影低聲回應，四周的霧散開了。")]
        a2 = [a for r, c in PATH3 for a in (("vis", "H_%d_%d" % (r, c), "Hidden"), ("vis", "Path_%d_%d" % (r, c), "HitTestInvisible"))]
        return [a1, a2 + [("feedback", "所想化為道路，浮現在深淵之上。")], [("feedback", "鐘出現了！走到「鐘」上，按空白鍵敲響它。")]]
    map_level(
        "/Game/WBP_Level3", "第三扇門・霧中鐘聲", "找到能喚醒你的聲音。小心「影」會追過來。", (0.006, 0.005, 0.014, 1), (0.006, 0.005, 0.014, 1), MAP3,
        tiles={"#": ("L_Block", "牆", WALL), "F": ("L_Block", "霧", FOG), "f": ("L_Blink", "火", FIRE), "V": ("L_Hazard", "淵", VOID)},
        picks={"m": ("門", PICK), "k": ("口", PICK), "p": ("相", PICK), "q": ("心", PICK), "j": ("金", PICK), "t": ("童", PICK)},
        monsters={"x": ("影", SHADOW, (0, 0)), "y": ("影", SHADOW, (0, 0)), ">": ("影", SHADOW, (80, 0))},
        goal=("鐘", (1.0, 0.7, 0.2, 1)), goal_dim=None,
        sentences=[("無言之影，須" + BLANK + "方答", 8, 1, False), ("心中所" + BLANK + "，化為道路", 1, 22, True),
                   ("敲響" + BLANK + "，就會醒來", 1, 30, False)],
        extra=[("Path_%d_%d" % (r, c), "路", r, c, (0.25, 0.5, 0.75, 1)) for r, c in PATH3],
        actions=actions, answers=["問", "想", "鐘"],
        clear=("恭喜通關第三關！", (spec() or {}).get("level3_clear_sub", "鐘聲響了，夢卻還沒醒。"), "走進門後"),
        floats=[("MonsterInterval", 0.5), ("BlinkInterval", 1.8)],
        msgs=[("MonsterMsg", "影子追上了你，把你拖回夢的深處。"), ("BlinkMsg", "火焰吞沒了你。"), ("HazardMsg", "你墜入了深淵。")])


# ---------------------------------------------------------------- levels 4 and 5: designed by Gemini as data
def spec():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "levels_4_5.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def level_from_spec(d):
    rgba = lambda c: (c[0], c[1], c[2], 1.0)
    lay = {"block": "L_Block", "fill": "L_Fill", "push": "L_Push", "hazard": "L_Hazard", "blink": "L_Blink", "decor": "L_Decor"}
    pre = {"block": "B", "fill": "F", "push": "S", "hazard": "H", "blink": "K"}
    rows, bg = d["rows"], rgba(d["bg"])

    def actions(mons):
        out = []
        for i, b in enumerate(d["blanks"]):
            a = [("vis", "%s_%d_%d" % (pre[d["legend"][rows[r][c]]["layer"]], r, c), "Hidden") for r, c in b.get("hide", [])]
            a += [("vis", "Show_%d_%d" % (i, k), "HitTestInvisible") for k in range(len(b.get("show", [])))]
            gone = {(c * S, r * S) for r, c in b.get("remove_monsters", [])}
            a += [("vis", "M_%d" % k, "Hidden") for k, m in enumerate(mons) if (m[1], m[2]) in gone]
            out.append(a + [("feedback", b["feedback"])])
        return out
    return map_level(
        "/Game/WBP_Level%d" % d["id"], d["title"], d["intro"], bg, bg, rows,
        tiles={k: (lay[v["layer"]], v["char"], rgba(v["color"])) for k, v in d["legend"].items()},
        picks={k: (v, PICK) for k, v in d["pickups"].items()},
        monsters={k: (v["char"], rgba(v["color"]), (v["dir"][0] * S, v["dir"][1] * S)) for k, v in d["monsters"].items()},
        goal=(d["goal"]["char"], rgba(d["goal"]["color"])), goal_dim=(0.10, 0.10, 0.12, 1),
        sentences=[(b["text"], b["row"], b["col"], b.get("vertical", False)) for b in d["blanks"] + d["hints"]],
        extra=[("Show_%d_%d" % (i, k), s["char"], s["row"], s["col"], rgba(s["color"])) for i, b in enumerate(d["blanks"]) for k, s in enumerate(b.get("show", []))],
        actions=actions, answers=[b["answer"] for b in d["blanks"]],
        clear=(d["clear"]["title"], d["clear"]["sub"], d["clear"]["button"]),
        floats=[("MonsterInterval", d["monster_interval"]), ("BlinkInterval", d["blink_interval"])],
        msgs=[("MonsterMsg", d["fail"]["monster"]), ("BlinkMsg", d["fail"]["blink"]), ("HazardMsg", d["fail"]["hazard"])])


def link_next():
    for cur, nxt in [("/Game/WBP_Level1", "/Game/WBP_Level2.WBP_Level2_C"), ("/Game/WBP_Level2", "/Game/WBP_Level3.WBP_Level3_C"),
                     ("/Game/WBP_Level3", "/Game/WBP_Level4.WBP_Level4_C"),
                     ("/Game/WBP_Level4", "/Game/WBP_Level5.WBP_Level5_C"), ("/Game/WBP_Level5", "/Game/WBP_Ending.WBP_Ending_C")]:
        bp = unreal.load_asset(cur)
        set_cdo(bp, "NextLevelClass", nxt)
        EAL.save_loaded_asset(bp, False)
