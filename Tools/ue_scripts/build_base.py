"""WBP_LevelBase (v2): shared level logic. Child levels inherit it, provide a layout, register their widgets in
Construct, and override OnBlankSolved(Index).

Every cell is 80x80 and every widget position is its cell's top-left corner inside the World canvas.
Panels (all optional except where noted; only *visible* children count):
  BlockPanel   solid cells (walls, trees, fog)
  FillPanel    solid cells that a pushed stone can fill (water)
  PushPanel    stones the player pushes
  HazardPanel  touching = fail (abyss); a pushed stone can fill it
  BlinkPanel   touching = fail, whole panel toggles on/off (flames)
  MonsterPanel monsters; MonsterDirs[i] = step per beat, (0,0) = chases the player
  PickupPanel  TextBlocks picked up with Space (same or adjacent cell)
  BlankPanel   "□" TextBlocks; stand on one and press Space. Blank i is solved by BlankAnswers[i]
Door = the goal widget: shown once every blank is solved; stand on it and press Space.
"""
import json
import os
import unreal
from wg_lib import *
import build_progress

BASE = "/Game/WBP_LevelBase"
UWCLASS = "class:/Script/UMG.UserWidget"
W = "/Script/UMG.Widget"
P = "/Script/UMG.PanelWidget"
PAIRS = [("日", "月", "明"), ("人", "木", "休"), ("女", "子", "好"), ("門", "口", "問"), ("相", "心", "想"),
         ("火", "火", "炎"), ("木", "喬", "橋"), ("金", "童", "鐘"), ("木", "木", "林")]
_spec = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "levels_4_5.json")
if os.path.exists(_spec):
    for _l in json.load(open(_spec, encoding="utf-8"))["levels"]:
        PAIRS += [tuple(x) for x in _l["recipes"] if tuple(x) not in PAIRS and (x[1], x[0], x[2]) not in PAIRS]
RECIPES = []
for _a, _b, _c in PAIRS:
    RECIPES.append((_a + "+" + _b, _c))
    if _a != _b:
        RECIPES.append((_b + "+" + _a, _c))
YELLOW = (1.0, 0.75, 0.1, 1.0)
WHITE = (1.0, 1.0, 1.0, 1.0)
SOLVED = (0.3, 1.0, 0.45, 1.0)
HIT = 40.0      # same cell
NEAR = 90.0     # same or orthogonally adjacent cell


# ---- small graph helpers -------------------------------------------------
def slot_of(g, src, pin, at):
    s = g.call(WLL, "SlotAsCanvasSlot", at)
    g.link(src, pin, s, "Widget")
    return s


def pos_of(g, src, pin, at):
    s = slot_of(g, src, pin, at)
    p = g.call(CPS, "GetPosition", (at[0] + 220, at[1]))
    g.link(s, "ReturnValue", p, "self")
    return p


def set_pos(g, src, pin, val, at):
    s = slot_of(g, src, pin, (at[0] - 200, at[1] + 150))
    n = g.call(CPS, "SetPosition", at)
    g.link(s, "ReturnValue", n, "self")
    g.link(val[0], val[1], n, "InPosition")
    return n


def dist_le(g, a, b, radius, at):
    d = g.call(KML, "Distance2D", at)
    g.link(a[0], a[1], d, "V1")
    g.link(b[0], b[1], d, "V2")
    le = g.call(KML, "LessEqual_DoubleDouble", (at[0] + 200, at[1]), B=float(radius))
    g.link(d, "ReturnValue", le, "A")
    return le


def op(g, fn, a, b, at, lib=None, **d):
    n = g.call(lib or KML, fn, at, **d)
    g.link(a[0], a[1], n, "A")
    if b is not None:
        g.link(b[0], b[1], n, "B")
    return n


def and_(g, a, b, at):
    return op(g, "BooleanAND", a, b, at)


def or_(g, a, b, at):
    return op(g, "BooleanOR", a, b, at)


def branch_on(g, src, pin, at):
    b = g.branch(at)
    g.link(src, pin, b, "Condition")
    return b


def text_str(g, src, pin, at):
    t = g.call(TB, "GetText", at)
    g.link(src, pin, t, "self")
    s = g.call(KTL, "Conv_TextToString", (at[0] + 200, at[1]))
    g.link(t, "ReturnValue", s, "InText")
    return s


def str_eq(g, a, literal, at):
    n = g.call(KSTR, "EqualEqual_StrStr", at, B=literal)
    g.link(a[0], a[1], n, "A")
    return n


def arr_get(g, var, idx, at):
    v = g.get(var, at)
    n = g.call(KAL, "Array_Get", (at[0] + 180, at[1]))
    g.link(v, var, n, "TargetArray")
    g.link(idx[0], idx[1], n, "Index")
    return n  # pin "Item"


def foreach(g, array_src, at):
    m = g.macro("ForEachLoopWithBreak", at)
    g.link(array_src[0], array_src[1], m, "Array")
    return m


def children(g, var, at):
    v = g.get(var, at)
    c = g.call(PANEL, "GetAllChildren", (at[0] + 180, at[1]))
    g.link(v, var, c, "self")
    return c


def is_visible(g, src, pin, at):
    n = g.call(WIDGET, "IsVisible", at)
    g.link(src, pin, n, "self")
    return n


def set_vis(g, src, pin, vis, at):
    n = g.call(WIDGET, "SetVisibility", at, InVisibility=vis)
    g.link(src, pin, n, "self")
    return n


def feedback(g, msg, at):
    return g.me("ShowFeedback", at, Msg=msg)


def find(g, panel, pos, at, radius=HIT):
    """exec node: pins Hit, Found"""
    n = g.me("FindNear", at, Radius=float(radius))
    g.link(g.get(panel, (at[0] - 150, at[1] + 120)), panel, n, "Panel")
    g.link(pos[0], pos[1], n, "Pos")
    return n


def player_pos(g, at):
    return pos_of(g, g.get("Player", (at[0] - 180, at[1])), "Player", at)


def open_popup(g, prev, path, setup, z, x, y):
    """Create popup, call its Setup(...), show it and give it focus. setup: {pin: (node, pin)}"""
    cw = g.create_widget(path, (x, y))
    cls = unreal.load_asset(path).generated_class()
    su = g.call(cls, "Setup", (x + 350, y))
    g.link(cw, "ReturnValue", su, "self")
    for pin, src in setup.items():
        g.link(src[0], src[1], su, pin)
    atv = g.call(UW, "AddToViewport", (x + 650, y), ZOrder=z)
    g.link(cw, "ReturnValue", atv, "self")
    pc = g.call(GPS, "GetPlayerController", (x + 650, y + 250), PlayerIndex=0)
    im = g.call(WBL, "SetInputMode_UIOnlyEx", (x + 950, y))
    g.link(pc, "ReturnValue", im, "PlayerController")
    g.link(pc, "ReturnValue", cw, "OwningPlayer")
    g.link(cw, "ReturnValue", im, "InWidgetToFocus")
    g.link(prev[0], prev[1], cw, "execute")
    g.chain(cw, su, atv, im)
    return im


# ---- build ---------------------------------------------------------------
def build():
    bp = new_widget_bp(BASE, replace=True)
    for n in ["Player", "Door", "Prompt", "World"]:
        add_var(bp, n, W)
    add_var(bp, "Feedback", "/Script/UMG.TextBlock")
    for n in ["BlockPanel", "FillPanel", "PushPanel", "HazardPanel", "BlinkPanel", "MonsterPanel", "PickupPanel", "BlankPanel"]:
        add_var(bp, n, P)
    add_var(bp, "Slots", "array:/Script/UMG.TextBlock")
    add_var(bp, "SlotButtons", "array:/Script/UMG.Button")
    add_var(bp, "BlankAnswers", "array:string", "", editable=True)
    add_var(bp, "MonsterDirs", "array:vector2d", "", editable=True)
    add_var(bp, "RecipeMap", "map:string:string", "(" + ",".join('("%s","%s")' % kv for kv in RECIPES) + ")", editable=True)
    add_var(bp, "SelectedIndex", "int", "-1")
    add_var(bp, "LevelNumber", "int", "1", editable=True)
    for n, d in [("MinX", "550.0"), ("MaxX", "1430.0"), ("MinY", "260.0"), ("MaxY", "660.0"),
                 ("ViewW", "1920.0"), ("ViewH", "1080.0"), ("WorldW", "1920.0"), ("WorldH", "1080.0"),
                 ("MonsterInterval", "0.55"), ("BlinkInterval", "1.3"), ("ChaseRange", "320.0"), ("MoveDelay", "0.11")]:
        add_var(bp, n, "float", d, editable=True)
    for n in ["MonsterAcc", "BlinkAcc", "LastMoveTime"]:
        add_var(bp, n, "float", "0.0")
    add_var(bp, "CamOffset", "vector2d")
    for n in ["ClearTitle", "ClearSub", "ClearButtonText", "HazardMsg", "BlinkMsg", "MonsterMsg"]:
        add_var(bp, n, "text", "", editable=True)
    add_var(bp, "NextLevelClass", UWCLASS, "", editable=True)
    add_var(bp, "SelfClass", UWCLASS, "", editable=True)
    add_var(bp, "FoundWidget", W)
    for n in ["bLocked", "HitNear", "HitInv", "HitPick", "HitUnsolved", "TmpBlocked", "TmpMoved", "TmpPrompt"]:
        add_var(bp, n, "bool", "false")
    compile_save(bp)

    add_func(bp, "OnBlankSolved", inputs=[("Index", "int")])   # empty hook, overridden by each level
    g = add_func(bp, "ShowFeedback", inputs=[("Msg", "text")])
    e = g.entry()
    fb = g.get("Feedback", (0, 200))
    st = g.call(TB, "SetText", (300, 0))
    g.link(fb, "Feedback", st, "self")
    g.link(e, "Msg", st, "InText")
    g.chain(e, st)

    build_progress.add_load_save(bp)
    steps = [build_find_near, build_camera, build_add_to_inventory, build_clear_selection, None,
             build_is_blocked, build_check_all_solved, build_enter_door, build_fail, build_open_pause, None,
             build_monster_blocked, build_try_push, build_check_danger, build_prompt, None,
             build_init, build_move, build_fill, build_chase, None,
             build_key_move, build_interact, build_slot_clicked, build_step_monsters, None,
             build_tick, build_overrides]
    for s in steps:
        if s is None:
            compile_save(bp)
        else:
            s(bp)
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)
    return bp


def build_find_near(bp):
    g = add_func(bp, "FindNear", inputs=[("Panel", P), ("Pos", "vector2d"), ("Radius", "float")],
                 outputs=[("Hit", "bool"), ("Found", W)])
    e, r = g.entry(), g.result()
    s0 = g.set("HitNear", (300, 0), HitNear=False)
    iv = g.call(KSL, "IsValid", (350, 200))
    g.link(e, "Panel", iv, "Object")
    br = branch_on(g, iv, "ReturnValue", (550, 0))
    ch = g.call(PANEL, "GetAllChildren", (600, 250))
    g.link(e, "Panel", ch, "self")
    lp = foreach(g, (ch, "ReturnValue"), (850, 0))
    vis = is_visible(g, lp, "Array Element", (1100, 250))
    p = pos_of(g, lp, "Array Element", (1100, 400))
    near = dist_le(g, (p, "ReturnValue"), (e, "Pos"), 0, (1550, 400))
    g.link(e, "Radius", near, "B")
    b1 = branch_on(g, near, "ReturnValue", (1300, 0))
    b2 = branch_on(g, vis, "ReturnValue", (1550, 0))
    s1 = g.set("HitNear", (1800, 0), HitNear=True)
    s2 = g.set("FoundWidget", (2050, 0))
    g.link(lp, "Array Element", s2, "FoundWidget")
    g.chain(e, s0, br)
    g.link(br, "then", lp, "Exec")
    g.link(lp, "LoopBody", b1, "execute")
    g.chain(b1, b2, s1, s2)
    g.link(s2, "then", lp, "Break")
    g.link(lp, "Completed", r, "execute")
    g.link(br, "else", r, "execute")
    g.link(g.get("HitNear", (1700, -150)), "HitNear", r, "Hit")
    g.link(g.get("FoundWidget", (1700, -250)), "FoundWidget", r, "Found")


def build_camera(bp, glide=None):
    """Speed 0 = jump straight to the player. glide = name of the offset at which the player is drawn while sliding."""
    g = add_func(bp, "UpdateCamera", inputs=[("Dt", "float"), ("Speed", "float")])
    e = g.entry()
    brk = g.call(KML, "BreakVector2D", (200, 300))
    at = (player_pos(g, (0, 300)), "ReturnValue")
    if glide:
        at = (op(g, "Add_Vector2DVector2D", at, (g.get(glide, (0, 420)), glide), (100, 380)), "ReturnValue")
    g.link(at[0], at[1], brk, "InVec")
    outs = []
    for axis, view, world, y in [("X", "ViewW", "WorldW", 300), ("Y", "ViewH", "WorldH", 700)]:
        half = op(g, "Multiply_DoubleDouble", (g.get(view, (200, y + 120)), view), None, (400, y + 120), B=0.5)
        off = op(g, "Subtract_DoubleDouble", (half, "ReturnValue"), (brk, axis), (600, y))
        off2 = op(g, "Subtract_DoubleDouble", (off, "ReturnValue"), None, (800, y), B=36.0)
        lo = op(g, "Subtract_DoubleDouble", (g.get(view, (400, y + 220)), view), (g.get(world, (400, y + 280)), world), (600, y + 220))
        cl = g.call(KML, "FClamp", (1000, y), Max=0.0)
        g.link(off2, "ReturnValue", cl, "Value")
        g.link(lo, "ReturnValue", cl, "Min")
        outs.append(cl)
    mk = g.call(KML, "MakeVector2D", (1250, 400))
    g.link(outs[0], "ReturnValue", mk, "X")
    g.link(outs[1], "ReturnValue", mk, "Y")
    it = g.call(KML, "Vector2DInterpTo", (1450, 300))
    g.link(g.get("CamOffset", (1250, 250)), "CamOffset", it, "Current")
    g.link(mk, "ReturnValue", it, "Target")
    g.link(e, "Dt", it, "DeltaTime")
    g.link(e, "Speed", it, "InterpSpeed")
    s = g.set("CamOffset", (1700, 0))
    g.link(it, "ReturnValue", s, "CamOffset")
    rt = g.call(WIDGET, "SetRenderTranslation", (2000, 0))
    g.link(g.get("World", (1800, 150)), "World", rt, "self")
    g.link(g.get("CamOffset", (1800, 220)), "CamOffset", rt, "Translation")
    g.chain(e, s, rt)


def build_add_to_inventory(bp):
    g = add_func(bp, "AddToInventory", inputs=[("Item", "text")], outputs=[("Added", "bool")])
    e, r = g.entry(), g.result()
    s0 = g.set("HitInv", (300, 0), HitInv=False)
    lp = foreach(g, (g.get("Slots", (300, 250)), "Slots"), (550, 0))
    gt = g.call(TB, "GetText", (800, 250))
    g.link(lp, "Array Element", gt, "self")
    em = g.call(KTL, "TextIsEmpty", (1000, 250))
    g.link(gt, "ReturnValue", em, "InText")
    b = branch_on(g, em, "ReturnValue", (850, 0))
    st = g.call(TB, "SetText", (1100, 0))
    g.link(lp, "Array Element", st, "self")
    g.link(e, "Item", st, "InText")
    s1 = g.set("HitInv", (1350, 0), HitInv=True)
    g.chain(e, s0)
    g.link(s0, "then", lp, "Exec")
    g.link(lp, "LoopBody", b, "execute")
    g.chain(b, st, s1)
    g.link(s1, "then", lp, "Break")
    g.link(lp, "Completed", r, "execute")
    g.link(g.get("HitInv", (1500, -150)), "HitInv", r, "Added")


def build_clear_selection(bp):
    g = add_func(bp, "ClearSelection")
    e = g.entry()
    sel = g.get("SelectedIndex", (0, 250))
    ge = op(g, "GreaterEqual_IntInt", (sel, "SelectedIndex"), None, (200, 250), B=0)
    b = branch_on(g, ge, "ReturnValue", (300, 0))
    btn = arr_get(g, "SlotButtons", (sel, "SelectedIndex"), (400, 250))
    bc = g.call(BTN, "SetBackgroundColor", (600, 0), InBackgroundColor=WHITE)
    g.link(btn, "Item", bc, "self")
    s = g.set("SelectedIndex", (900, 0), SelectedIndex=-1)
    g.chain(e, b, bc, s)


def any_of(bp, name, var, tests):
    """Function name(Pos)->Blocked that is true when any test exec node reports a hit."""
    g = add_func(bp, name, inputs=[("Pos", "vector2d")], outputs=[("Blocked", "bool")])
    e, r = g.entry(), g.result()
    s1 = g.set(var, (300 + 600 * len(tests), 300), **{var: True})
    s0 = g.set(var, (300, 0), **{var: False})
    prev = (s0, "then")
    x = 600
    for kind in tests:
        if kind.startswith("fn:"):
            n, pin = g.me(kind[3:], (x, 0)), "Blocked"
            g.link(e, "Pos", n, "Pos")
        else:
            n, pin = find(g, kind, (e, "Pos"), (x, 0)), "Hit"
        g.link(prev[0], prev[1], n, "execute")
        b = branch_on(g, n, pin, (x + 300, 0))
        g.link(n, "then", b, "execute")
        g.link(b, "then", s1, "execute")
        prev = (b, "else")
        x += 600
    g.chain(e, s0)
    g.link(prev[0], prev[1], r, "execute")
    g.link(s1, "then", r, "execute")
    g.link(g.get(var, (x, -150)), var, r, "Blocked")


def build_is_blocked(bp):
    any_of(bp, "IsBlocked", "TmpBlocked", ["BlockPanel", "FillPanel"])


def build_monster_blocked(bp):
    # HitUnsolved is a scratch flag here; IsBlocked already owns TmpBlocked
    any_of(bp, "IsMonsterBlocked", "HitUnsolved", ["PushPanel", "HazardPanel", "fn:IsBlocked"])


def build_check_all_solved(bp):
    g = add_func(bp, "CheckAllSolved")
    e = g.entry()
    s0 = g.set("HitUnsolved", (250, 0), HitUnsolved=False)
    ch = children(g, "BlankPanel", (250, 250))
    lp = foreach(g, (ch, "ReturnValue"), (500, 0))
    c, out = g.cast("/Script/UMG.TextBlock", (700, 250))
    g.link(lp, "Array Element", c, "Object")
    eq = str_eq(g, (text_str(g, c, out, (900, 250)), "ReturnValue"), BLANK, (1300, 250))
    b = branch_on(g, eq, "ReturnValue", (800, 0))
    s1 = g.set("HitUnsolved", (1100, 0), HitUnsolved=True)
    b2 = branch_on(g, g.get("HitUnsolved", (700, -150)), "HitUnsolved", (900, -250))
    sv = set_vis(g, g.get("Door", (1000, -100)), "Door", "HitTestInvisible", (1200, -250))
    g.chain(e, s0)
    g.link(s0, "then", lp, "Exec")
    g.link(lp, "LoopBody", b, "execute")
    g.chain(b, s1)
    g.link(s1, "then", lp, "Break")
    g.link(lp, "Completed", b2, "execute")
    g.link(b2, "else", sv, "execute")


def build_enter_door(bp):
    g = add_func(bp, "EnterDoor")
    e = g.entry()
    s00 = g.set("bLocked", (250, 0), bLocked=True)
    s0 = build_progress.unlock_next(g, s00, (250, -400))
    g.chain(e, s00)
    src = {pin: (g.get(var, (600, y)), var) for var, pin, y in
           [("ClearTitle", "Title", 250), ("ClearSub", "Subtitle", 320), ("ClearButtonText", "ButtonText", 390), ("NextLevelClass", "Next", 460)]}
    open_popup(g, (s0, "then"), "/Game/WBP_Clear", src, 10, 500, 0)


def build_fail(bp):
    g = add_func(bp, "Fail", inputs=[("Reason", "text")])
    e = g.entry()
    b = branch_on(g, g.get("bLocked", (100, 200)), "bLocked", (250, 0))
    s0 = g.set("bLocked", (500, 0), bLocked=True)
    g.chain(e, b)
    g.link(b, "else", s0, "execute")
    open_popup(g, (s0, "then"), "/Game/WBP_Fail", {"Reason": (e, "Reason"), "InLevelClass": (g.get("SelfClass", (600, 300)), "SelfClass")}, 10, 750, 0)


def build_open_pause(bp):
    g = add_func(bp, "OpenPause")
    e = g.entry()
    paused = g.call(GPS, "IsGamePaused", (0, 250))
    no = or_(g, (g.get("bLocked", (0, 200)), "bLocked"), (paused, "ReturnValue"), (200, 200))
    b = branch_on(g, no, "ReturnValue", (300, 0))
    sp = g.call(GPS, "SetGamePaused", (550, 0), bPaused=True)
    g.chain(e, b)
    g.link(b, "else", sp, "execute")
    me = g.self_ref((700, 400))
    open_popup(g, (sp, "then"), "/Game/WBP_Pause", {"InLevelClass": (g.get("SelfClass", (700, 300)), "SelfClass"), "InLevel": (me, "self")}, 20, 850, 0)


def build_try_push(bp, stops=("BlockPanel", "PushPanel", "MonsterPanel", "PickupPanel", "BlankPanel"), **extra):
    """Push Stone by (DX,DY). Into water/abyss: both vanish and the cell becomes walkable."""
    g = add_func(bp, "TryPush", inputs=[("Stone", W), ("DX", "float"), ("DY", "float")], outputs=[("Moved", "bool")])
    e, r = g.entry(), g.result()
    s0 = g.set("TmpMoved", (250, 0), TmpMoved=False)
    mk = g.call(KML, "MakeVector2D", (0, 400))
    g.link(e, "DX", mk, "X")
    g.link(e, "DY", mk, "Y")
    tgt = op(g, "Add_Vector2DVector2D", (pos_of(g, e, "Stone", (0, 550)), "ReturnValue"), (mk, "ReturnValue"), (450, 450))
    t = (tgt, "ReturnValue")
    s_ok = g.set("TmpMoved", (3000, -300), TmpMoved=True)
    prev = (s0, "then")
    x = 550
    for panel, msg in [("FillPanel", "石沉入水中，成了踏腳處。"), ("HazardPanel", "石填平了深淵的一角。")]:
        f = find(g, panel, t, (x, 0))
        b = branch_on(g, f, "Hit", (x + 300, 0))
        h1 = set_vis(g, f, "Found", "Hidden", (x + 300, -300))
        h2 = set_vis(g, e, "Stone", "Hidden", (x + 550, -300))
        fb = g.me("ShowFeedback", (x + 800, -300), Msg=msg, **extra)
        g.link(prev[0], prev[1], f, "execute")
        g.chain(f, b, h1, h2, fb, s_ok)
        prev = (b, "else")
        x += 600
    for panel in stops:
        f = find(g, panel, t, (x, 0))
        b = branch_on(g, f, "Hit", (x + 300, 0))
        g.link(prev[0], prev[1], f, "execute")
        g.chain(f, b)
        g.link(b, "then", r, "execute")
        prev = (b, "else")
        x += 600
    sp = set_pos(g, e, "Stone", t, (x, 0))
    g.link(prev[0], prev[1], sp, "execute")
    g.link(sp, "then", s_ok, "execute")
    g.chain(e, s0)
    g.link(s_ok, "then", r, "execute")
    g.link(g.get("TmpMoved", (x, -150)), "TmpMoved", r, "Moved")


def build_check_danger(bp):
    g = add_func(bp, "CheckDanger")
    e = g.entry()
    pp = (player_pos(g, (0, 500)), "ReturnValue")
    b0 = branch_on(g, g.get("bLocked", (100, 150)), "bLocked", (250, 0))
    g.chain(e, b0)
    prev = (b0, "else")
    x = 500
    for panel, msg in [("MonsterPanel", "MonsterMsg"), ("HazardPanel", "HazardMsg"), ("BlinkPanel", "BlinkMsg")]:
        f = find(g, panel, pp, (x, 0))
        cond = (f, "Hit")
        if panel == "BlinkPanel":
            cond = (and_(g, cond, (is_visible(g, g.get(panel, (x, 350)), panel, (x + 150, 350)), "ReturnValue"), (x + 300, 300)), "ReturnValue")
        b = branch_on(g, cond[0], cond[1], (x + 450, 0))
        fl = g.me("Fail", (x + 700, -250))
        g.link(g.get(msg, (x + 550, -150)), msg, fl, "Reason")
        g.link(prev[0], prev[1], f, "execute")
        g.chain(f, b, fl)
        prev = (b, "else")
        x += 750


def build_prompt(bp):
    """Show the small "空白鍵" bubble whenever Space would do something."""
    g = add_func(bp, "UpdatePrompt")
    e = g.entry()
    ppn = player_pos(g, (0, 500))
    pp = (ppn, "ReturnValue")
    s0 = g.set("TmpPrompt", (250, 0), TmpPrompt=False)
    yes = g.set("TmpPrompt", (2000, -300), TmpPrompt=True)
    f1 = find(g, "PickupPanel", pp, (500, 0), NEAR)
    b1 = branch_on(g, f1, "Hit", (750, 0))
    f2 = find(g, "BlankPanel", pp, (1000, 0))
    b2 = branch_on(g, f2, "Hit", (1250, 0))
    c, out = g.cast("/Script/UMG.TextBlock", (1250, 250))
    g.link(f2, "Found", c, "Object")
    b2b = branch_on(g, str_eq(g, (text_str(g, c, out, (1450, 250)), "ReturnValue"), BLANK, (1850, 250)), "ReturnValue", (1500, -150))
    door = g.get("Door", (1500, 500))
    near = dist_le(g, (pos_of(g, door, "Door", (1650, 550)), "ReturnValue"), pp, HIT, (2050, 550))
    b3 = branch_on(g, and_(g, (is_visible(g, door, "Door", (1650, 450)), "ReturnValue"), (near, "ReturnValue"), (2450, 450)), "ReturnValue", (1750, 0))
    b4 = branch_on(g, g.get("TmpPrompt", (2300, 200)), "TmpPrompt", (2500, 0))
    prm = g.get("Prompt", (2600, 300))
    off = op(g, "Add_Vector2DVector2D", pp, None, (2500, 400), B=(36.0, -4.0))
    sp = set_pos(g, prm, "Prompt", (off, "ReturnValue"), (2800, -100))
    show = set_vis(g, prm, "Prompt", "HitTestInvisible", (3100, -100))
    hide = set_vis(g, prm, "Prompt", "Hidden", (2800, 200))
    g.chain(e, s0, f1, b1, yes, b4, sp, show)
    g.link(b1, "else", f2, "execute")
    g.chain(f2, b2, b2b)
    g.link(b2b, "then", yes, "execute")
    g.link(b2b, "else", b3, "execute")
    g.link(b2, "else", b3, "execute")
    g.link(b3, "then", yes, "execute")
    g.link(b3, "else", b4, "execute")
    g.link(b4, "else", hide, "execute")


def build_init(bp):
    g = add_func(bp, "InitLevel")
    e = g.entry()
    s = g.set("SelectedIndex", (250, 0), SelectedIndex=-1)
    foc = g.call(WIDGET, "SetKeyboardFocus", (500, 0))
    cam = g.me("UpdateCamera", (750, 0), Dt=0.0, Speed=0.0)
    pr = g.me("UpdatePrompt", (1000, 0))
    g.chain(e, s, foc, cam, pr)


def build_move(bp):
    g = add_func(bp, "MovePlayer", inputs=[("DeltaX", "float"), ("DeltaY", "float")])
    e = g.entry()
    b0 = branch_on(g, g.get("bLocked", (100, 200)), "bLocked", (300, 0))
    mk = g.call(KML, "MakeVector2D", (400, 550))
    g.link(e, "DeltaX", mk, "X")
    g.link(e, "DeltaY", mk, "Y")
    raw = op(g, "Add_Vector2DVector2D", (player_pos(g, (150, 400)), "ReturnValue"), (mk, "ReturnValue"), (650, 400))
    t = (raw, "ReturnValue")
    # the goal may sit in a wall gap outside the bounds, so it is always enterable
    door = g.get("Door", (650, 700))
    near = dist_le(g, t, (pos_of(g, door, "Door", (850, 800)), "ReturnValue"), HIT, (1300, 800))
    b1 = branch_on(g, and_(g, (is_visible(g, door, "Door", (850, 700)), "ReturnValue"), (near, "ReturnValue"), (1700, 700)), "ReturnValue", (600, 0))
    brk = g.call(KML, "BreakVector2D", (700, 1000))
    g.link(raw, "ReturnValue", brk, "InVec")
    rng = []
    for axis, lo, hi, y in [("X", "MinX", "MaxX", 1000), ("Y", "MinY", "MaxY", 1250)]:
        n = g.call(KML, "InRange_FloatFloat", (1100, y), InclusiveMin=True, InclusiveMax=True)
        g.link(brk, axis, n, "Value")
        g.link(g.get(lo, (900, y + 100)), lo, n, "Min")
        g.link(g.get(hi, (900, y + 160)), hi, n, "Max")
        rng.append(n)
    b2 = branch_on(g, and_(g, (rng[0], "ReturnValue"), (rng[1], "ReturnValue"), (1400, 1100)), "ReturnValue", (900, 100))
    ib = g.me("IsBlocked", (1200, 100))
    g.link(t[0], t[1], ib, "Pos")
    b3 = branch_on(g, ib, "Blocked", (1450, 100))
    fp = find(g, "PushPanel", t, (1700, 100))
    b4 = branch_on(g, fp, "Hit", (1950, 100))
    push = g.me("TryPush", (2200, 100))
    g.link(fp, "Found", push, "Stone")
    g.link(e, "DeltaX", push, "DX")
    g.link(e, "DeltaY", push, "DY")
    b5 = branch_on(g, push, "Moved", (2450, 100))
    sp = set_pos(g, g.get("Player", (2300, -100)), "Player", t, (2700, -150))
    dg = g.me("CheckDanger", (2950, -150))
    pr = g.me("UpdatePrompt", (3200, -150))
    g.chain(e, b0)
    g.link(b0, "else", b1, "execute")
    g.link(b1, "then", sp, "execute")
    g.link(b1, "else", b2, "execute")
    g.chain(b2, ib, b3)
    g.link(b3, "else", fp, "execute")
    g.chain(fp, b4, push, b5, sp, dg, pr)
    g.link(b4, "else", sp, "execute")


def build_key_move(bp):
    """Keyboard entry point: limits walking speed while a key is held."""
    g = add_func(bp, "KeyMove", inputs=[("DeltaX", "float"), ("DeltaY", "float")])
    e = g.entry()
    now = g.call(KSL, "GetGameTimeInSeconds", (0, 250))
    el = op(g, "Subtract_DoubleDouble", (now, "ReturnValue"), (g.get("LastMoveTime", (0, 350)), "LastMoveTime"), (250, 250))
    ok = op(g, "GreaterEqual_DoubleDouble", (el, "ReturnValue"), (g.get("MoveDelay", (250, 400)), "MoveDelay"), (450, 250))
    b = branch_on(g, ok, "ReturnValue", (400, 0))
    s = g.set("LastMoveTime", (650, 0))
    g.link(now, "ReturnValue", s, "LastMoveTime")
    mv = g.me("MovePlayer", (900, 0))
    g.link(e, "DeltaX", mv, "DeltaX")
    g.link(e, "DeltaY", mv, "DeltaY")
    g.chain(e, b, s, mv)


def build_fill(bp):
    g = add_func(bp, "TryFillBlank")
    e = g.entry()
    sel = g.get("SelectedIndex", (100, 250))
    ch = children(g, "BlankPanel", (300, 250))
    lp = foreach(g, (ch, "ReturnValue"), (600, 0))
    c, out = g.cast("/Script/UMG.TextBlock", (800, 300))
    g.link(lp, "Array Element", c, "Object")
    vis = is_visible(g, lp, "Array Element", (1000, 300))
    bpos = pos_of(g, lp, "Array Element", (1000, 400))
    near = dist_le(g, (bpos, "ReturnValue"), (player_pos(g, (1000, 500)), "ReturnValue"), HIT, (1450, 450))
    isblank = str_eq(g, (text_str(g, c, out, (1000, 600)), "ReturnValue"), BLANK, (1450, 600))
    cond = and_(g, (and_(g, (vis, "ReturnValue"), (near, "ReturnValue"), (1850, 350)), "ReturnValue"), (isblank, "ReturnValue"), (2050, 450))
    b1 = branch_on(g, cond, "ReturnValue", (900, 0))
    b0 = branch_on(g, op(g, "Less_IntInt", (sel, "SelectedIndex"), None, (300, 450), B=0), "ReturnValue", (1100, 0))
    none = feedback(g, "先點選背包裡的字（或按 1-4），再按空白鍵填入。", (1300, 200))
    slot_t = arr_get(g, "Slots", (sel, "SelectedIndex"), (1100, -400))
    sel_s = text_str(g, slot_t, "Item", (1450, -400))
    ans = arr_get(g, "BlankAnswers", (lp, "Array Index"), (1100, -250))
    eq = op(g, "EqualEqual_StrStr", (sel_s, "ReturnValue"), (ans, "Item"), (1850, -350), KSTR)
    b2 = branch_on(g, eq, "ReturnValue", (1300, 0))
    ans_t = g.call(KTL, "Conv_StringToText", (1500, -150))
    g.link(ans, "Item", ans_t, "InString")
    st_blank = g.call(TB, "SetText", (1600, 0))
    g.link(c, out, st_blank, "self")
    g.link(ans_t, "ReturnValue", st_blank, "InText")
    col = g.call(TB, "SetColorAndOpacity", (1850, 0), InColorAndOpacity=slate_color(SOLVED))
    g.link(c, out, col, "self")
    st_slot = g.call(TB, "SetText", (2100, 0))
    g.link(slot_t, "Item", st_slot, "self")
    clr = g.me("ClearSelection", (2400, 0))
    solved = g.me("OnBlankSolved", (2650, 0))
    g.link(lp, "Array Index", solved, "Index")
    chk = g.me("CheckAllSolved", (2900, 0))
    wrong = feedback(g, "這個字放進這裡似乎不太對。", (1600, 350))
    g.link(e, "then", lp, "Exec")
    g.link(lp, "LoopBody", b1, "execute")
    g.chain(b1, b0, none)
    g.link(none, "then", lp, "Break")
    g.link(b0, "else", b2, "execute")
    g.chain(b2, st_blank, col, st_slot, clr, solved, chk)
    g.link(chk, "then", lp, "Break")
    g.link(b2, "else", wrong, "execute")
    g.link(wrong, "then", lp, "Break")


def build_interact(bp):
    g = add_func(bp, "TryInteract")
    e = g.entry()
    b0 = branch_on(g, g.get("bLocked", (0, 150)), "bLocked", (150, 0))
    pp = (player_pos(g, (300, 500)), "ReturnValue")
    fp = find(g, "PickupPanel", pp, (400, 0), NEAR)
    b1 = branch_on(g, fp, "Hit", (650, 0))
    c, out = g.cast("/Script/UMG.TextBlock", (650, 250))
    g.link(fp, "Found", c, "Object")
    gt = g.call(TB, "GetText", (850, 250))
    g.link(c, out, gt, "self")
    inv = g.me("AddToInventory", (900, -200))
    g.link(gt, "ReturnValue", inv, "Item")
    b2 = branch_on(g, inv, "Added", (1150, -200))
    hide = set_vis(g, fp, "Found", "Hidden", (1400, -200))
    full = feedback(g, "背包已滿，先合成或使用手上的字。", (1400, 50))
    door = g.get("Door", (900, 500))
    near = dist_le(g, (pos_of(g, door, "Door", (1050, 600)), "ReturnValue"), pp, HIT, (1450, 600))
    b3 = branch_on(g, and_(g, (is_visible(g, door, "Door", (1050, 500)), "ReturnValue"), (near, "ReturnValue"), (1850, 500)), "ReturnValue", (900, 200))
    enter = g.me("EnterDoor", (1700, 250))
    fill = g.me("TryFillBlank", (1700, 400))
    pr = g.me("UpdatePrompt", (2000, 0))
    g.chain(e, b0)
    g.link(b0, "else", fp, "execute")
    g.chain(fp, b1, inv, b2, hide, pr)
    g.link(b2, "else", full, "execute")
    g.link(b1, "else", b3, "execute")
    g.chain(b3, enter)
    b4 = branch_on(g, near, "ReturnValue", (1300, 400))
    todo = feedback(g, "還有「□」沒有填上。", (1700, 600))
    g.link(b3, "else", b4, "execute")
    g.chain(b4, todo)
    g.link(b4, "else", fill, "execute")
    g.link(fill, "then", pr, "execute")


def build_slot_clicked(bp):
    g = add_func(bp, "OnSlotClicked", inputs=[("Index", "int")])
    e = g.entry()
    bl = branch_on(g, g.get("bLocked", (0, 150)), "bLocked", (100, 0))
    foc = g.call(WIDGET, "SetKeyboardFocus", (300, 0))
    slot_t = arr_get(g, "Slots", (e, "Index"), (250, 250))
    gt = g.call(TB, "GetText", (650, 250))
    g.link(slot_t, "Item", gt, "self")
    em = g.call(KTL, "TextIsEmpty", (850, 250))
    g.link(gt, "ReturnValue", em, "InText")
    b0 = branch_on(g, em, "ReturnValue", (550, 0))
    sel = g.get("SelectedIndex", (700, 450))
    b1 = branch_on(g, op(g, "Less_IntInt", (sel, "SelectedIndex"), None, (900, 450), B=0), "ReturnValue", (800, 0))
    s_sel = g.set("SelectedIndex", (1100, -300))
    g.link(e, "Index", s_sel, "SelectedIndex")
    btn = arr_get(g, "SlotButtons", (e, "Index"), (1100, -450))
    yel = g.call(BTN, "SetBackgroundColor", (1400, -300), InBackgroundColor=YELLOW)
    g.link(btn, "Item", yel, "self")
    b2 = branch_on(g, op(g, "EqualEqual_IntInt", (sel, "SelectedIndex"), (e, "Index"), (1100, 450)), "ReturnValue", (1100, 0))
    clr_same = g.me("ClearSelection", (1400, -100))
    first_t = arr_get(g, "Slots", (sel, "SelectedIndex"), (1300, 600))
    k1 = op(g, "Concat_StrStr", (text_str(g, first_t, "Item", (1700, 600)), "ReturnValue"), None, (2100, 600), KSTR, B="+")
    k2 = op(g, "Concat_StrStr", (k1, "ReturnValue"), (text_str(g, slot_t, "Item", (1700, 750)), "ReturnValue"), (2300, 650), KSTR)
    fnd = g.call(BML, "Map_Find", (2500, 500))
    g.link(g.get("RecipeMap", (2300, 450)), "RecipeMap", fnd, "TargetMap")
    g.link(k2, "ReturnValue", fnd, "Key")
    b3 = branch_on(g, fnd, "ReturnValue", (1400, 150))
    vt = g.call(KTL, "Conv_StringToText", (1700, 350))
    g.link(fnd, "Value", vt, "InString")
    st1 = g.call(TB, "SetText", (2000, 150))
    g.link(first_t, "Item", st1, "self")
    g.link(vt, "ReturnValue", st1, "InText")
    st2 = g.call(TB, "SetText", (2300, 150))
    g.link(slot_t, "Item", st2, "self")
    m1 = g.call(KSTR, "Concat_StrStr", (2700, 300), A="合成出「")
    g.link(fnd, "Value", m1, "B")
    m2 = op(g, "Concat_StrStr", (m1, "ReturnValue"), None, (2900, 300), KSTR, B="」")
    mt = g.call(KTL, "Conv_StringToText", (3100, 300))
    g.link(m2, "ReturnValue", mt, "InString")
    ok = g.me("ShowFeedback", (1700, 150))
    g.link(mt, "ReturnValue", ok, "Msg")
    clr_ok = g.me("ClearSelection", (2600, 150))
    bad = feedback(g, "這兩個字合不起來。", (1700, 0))
    clr_bad = g.me("ClearSelection", (2000, 0))
    g.chain(e, bl)
    g.link(bl, "else", foc, "execute")
    g.chain(foc, b0)
    g.link(b0, "else", b1, "execute")
    g.chain(b1, s_sel, yel)
    g.link(b1, "else", b2, "execute")
    g.chain(b2, clr_same)
    g.link(b2, "else", b3, "execute")
    # Map_Find is pure and re-reads the slots: show the message before the slots change, and write the
    # combined character (st1) last-but-one so st2 only ever clears the second slot
    g.chain(b3, ok, st1, st2, clr_ok)
    g.link(b3, "else", bad, "execute")
    g.chain(bad, clr_bad)


def build_chase(bp, sign_var=None):
    """One greedy step toward the player: longer axis first, then the other one."""
    g = add_func(bp, "ChaseStep", inputs=[("M", W)])
    e = g.entry()
    mp = pos_of(g, e, "M", (0, 300))
    pp = player_pos(g, (0, 500))
    rng = dist_le(g, (mp, "ReturnValue"), (pp, "ReturnValue"), 0, (450, 600))
    g.link(g.get("ChaseRange", (450, 750)), "ChaseRange", rng, "B")
    b0 = branch_on(g, rng, "ReturnValue", (300, 0))
    d = op(g, "Subtract_Vector2DVector2D", (pp, "ReturnValue"), (mp, "ReturnValue"), (450, 400))
    bk = g.call(KML, "BreakVector2D", (650, 400))
    g.link(d, "ReturnValue", bk, "InVec")
    step, mag = {}, {}
    for ax, y in [("X", 400), ("Y", 600)]:
        sg = op(g, "SignOfFloat", (bk, ax), None, (850, y))
        step[ax] = op(g, "Multiply_DoubleDouble", (sg, "ReturnValue"), None, (1050, y), B=80.0)
        if sign_var:
            step[ax] = op(g, "Multiply_DoubleDouble", (step[ax], "ReturnValue"), (g.get(sign_var, (1050, y + 40)), sign_var), (1200, y))
        mag[ax] = op(g, "Abs", (bk, ax), None, (850, y + 90))
    xfirst = op(g, "GreaterEqual_DoubleDouble", (mag["X"], "ReturnValue"), (mag["Y"], "ReturnValue"), (1050, 800))
    notx = op(g, "Not_PreBool", (xfirst, "ReturnValue"), None, (1250, 850))
    prev = (b0, "then")
    x = 1500
    for flag in (xfirst, notx):     # first try, second try
        fx = g.call(KML, "SelectFloat", (x, 300), B=0.0)
        g.link(step["X"], "ReturnValue", fx, "A")
        g.link(flag, "ReturnValue", fx, "bPickA")
        fy = g.call(KML, "SelectFloat", (x, 500), A=0.0)
        g.link(step["Y"], "ReturnValue", fy, "B")
        g.link(flag, "ReturnValue", fy, "bPickA")
        mk = g.call(KML, "MakeVector2D", (x + 200, 400))
        g.link(fx, "ReturnValue", mk, "X")
        g.link(fy, "ReturnValue", mk, "Y")
        t = op(g, "Add_Vector2DVector2D", (mp, "ReturnValue"), (mk, "ReturnValue"), (x + 400, 350))
        ib = g.me("IsMonsterBlocked", (x + 300, 0))
        g.link(t, "ReturnValue", ib, "Pos")
        b = branch_on(g, ib, "Blocked", (x + 550, 0))
        sp = set_pos(g, e, "M", (t, "ReturnValue"), (x + 800, -200))
        g.link(prev[0], prev[1], ib, "execute")
        g.chain(ib, b)
        g.link(b, "else", sp, "execute")
        prev = (b, "then")
        x += 1100
    g.chain(e, b0)


def build_step_monsters(bp):
    g = add_func(bp, "StepMonsters")
    e = g.entry()
    iv = g.call(KSL, "IsValid", (0, 200))
    g.link(g.get("MonsterPanel", (-150, 200)), "MonsterPanel", iv, "Object")
    b0 = branch_on(g, iv, "ReturnValue", (250, 0))
    ch = children(g, "MonsterPanel", (250, 250))
    lp = foreach(g, (ch, "ReturnValue"), (550, 0))
    b1 = branch_on(g, is_visible(g, lp, "Array Element", (750, 250)), "ReturnValue", (850, 0))
    dr = arr_get(g, "MonsterDirs", (lp, "Array Index"), (750, 400))
    zero = op(g, "EqualEqual_Vector2DVector2D", (dr, "Item"), None, (1150, 400), B=(0.0, 0.0))
    b2 = branch_on(g, zero, "ReturnValue", (1100, 0))
    chase = g.me("ChaseStep", (1400, -250))
    g.link(lp, "Array Element", chase, "M")
    t = op(g, "Add_Vector2DVector2D", (pos_of(g, lp, "Array Element", (950, 600)), "ReturnValue"), (dr, "Item"), (1400, 500))
    ib = g.me("IsMonsterBlocked", (1400, 0))
    g.link(t, "ReturnValue", ib, "Pos")
    b3 = branch_on(g, ib, "Blocked", (1650, 0))
    neg = op(g, "Multiply_Vector2DFloat", (dr, "Item"), None, (1650, 400), B=-1.0)
    turn = g.call(KAL, "Array_Set", (1950, -100), bSizeToFit=False)
    g.link(g.get("MonsterDirs", (1750, 150)), "MonsterDirs", turn, "TargetArray")
    g.link(lp, "Array Index", turn, "Index")
    g.link(neg, "ReturnValue", turn, "Item")
    sp = set_pos(g, lp, "Array Element", (t, "ReturnValue"), (2250, 100))
    dg = g.me("CheckDanger", (850, -300))
    g.chain(e, b0)
    g.link(b0, "then", lp, "Exec")
    g.link(lp, "LoopBody", b1, "execute")
    g.chain(b1, b2, chase)
    g.link(b2, "else", ib, "execute")
    g.chain(ib, b3, turn)
    g.link(b3, "else", sp, "execute")
    g.link(lp, "Completed", dg, "execute")


def build_tick(bp):
    # A child widget only ticks when it implements Tick itself (the compiler ignores the parent's Tick),
    # so each level has its own Event Tick that calls this.
    g = add_func(bp, "LevelTick", inputs=[("Dt", "float")])
    ev = g.entry()
    cam = g.me("UpdateCamera", (300, 1000), Speed=7.0)
    g.link(ev, "Dt", cam, "Dt")
    stop = or_(g, (g.get("bLocked", (300, 1250)), "bLocked"), (g.call(GPS, "IsGamePaused", (300, 1320)), "ReturnValue"), (500, 1250))
    b = branch_on(g, stop, "ReturnValue", (600, 1000))
    g.chain(ev, cam, b)
    sq = g.seq(2, (850, 1000))
    g.link(b, "else", sq, "execute")

    def beat(pin, acc, interval, y):
        s = op(g, "Add_DoubleDouble", (g.get(acc, (850, y + 150)), acc), (ev, "Dt"), (1050, y + 150))
        st = g.set(acc, (1250, y))
        g.link(s, "ReturnValue", st, acc)
        ge = op(g, "GreaterEqual_DoubleDouble", (g.get(acc, (1300, y + 150)), acc), (g.get(interval, (1300, y + 220)), interval), (1500, y + 150))
        bb = branch_on(g, ge, "ReturnValue", (1550, y))
        z = g.set(acc, (1800, y), **{acc: 0.0})
        g.link(sq, pin, st, "execute")
        g.chain(st, bb, z)
        return z

    z1 = beat("then_0", "MonsterAcc", "MonsterInterval", 1000)
    sm = g.me("StepMonsters", (2100, 1000))
    g.chain(z1, sm)
    z2 = beat("then_1", "BlinkAcc", "BlinkInterval", 1500)
    pn = g.get("BlinkPanel", (1900, 1700))
    iv = g.call(KSL, "IsValid", (2050, 1700))
    g.link(pn, "BlinkPanel", iv, "Object")
    b1 = branch_on(g, iv, "ReturnValue", (2100, 1500))
    b2 = branch_on(g, is_visible(g, pn, "BlinkPanel", (2250, 1700)), "ReturnValue", (2350, 1500))
    off = set_vis(g, pn, "BlinkPanel", "Hidden", (2650, 1400))
    on = set_vis(g, pn, "BlinkPanel", "HitTestInvisible", (2650, 1600))
    dg = g.me("CheckDanger", (2950, 1600))
    g.chain(z2, b1, b2, off)
    g.link(b2, "else", on, "execute")
    g.chain(on, dg)


def key_is(g, key, names, y):
    res = None
    for i, k in enumerate(names):
        n = g.call(KIL, "EqualEqual_KeyKey", (400, y + 120 + 90 * i), B=k)
        g.link(key, "ReturnValue", n, "A")
        res = n if res is None else or_(g, (res, "ReturnValue"), (n, "ReturnValue"), (650, y + 120))
    return res


def build_overrides(bp):
    if not L.add_function_override(bp, "OnKeyDown"):
        raise RuntimeError("OnKeyDown override failed")
    g = G(bp, "OnKeyDown")
    e, r = g.entry(), g.result()
    key = g.call(KIL, "GetKey", (150, 300))
    g.link(e, "InKeyEvent", key, "Input")
    handled = g.call(WBL, "Handled", (2000, 300))
    g.link(handled, "ReturnValue", r, "ReturnValue")
    rows = [(("W", "Up"), "KeyMove", dict(DeltaX=0.0, DeltaY=-80.0)), (("S", "Down"), "KeyMove", dict(DeltaX=0.0, DeltaY=80.0)),
            (("A", "Left"), "KeyMove", dict(DeltaX=-80.0, DeltaY=0.0)), (("D", "Right"), "KeyMove", dict(DeltaX=80.0, DeltaY=0.0)),
            (("SpaceBar",), "TryInteract", {}), (("P", "Escape"), "OpenPause", {})]
    for i, k in enumerate(["One", "Two", "Three", "Four"]):
        rows.append(((k, "NumPad" + k), "OnSlotClicked", dict(Index=i)))
    prev, y = (e, "then"), 0
    for names, fn, args in rows:
        b = branch_on(g, key_is(g, key, names, y), "ReturnValue", (900, y))
        g.link(prev[0], prev[1], b, "execute")
        n = g.me(fn, (1200, y), **args)
        g.link(b, "then", n, "execute")
        g.link(n, "then", r, "execute")
        prev = (b, "else")
        y += 350
    g.link(prev[0], prev[1], r, "execute")

    if not L.add_function_override(bp, "OnMouseButtonDown"):
        raise RuntimeError("OnMouseButtonDown override failed")
    g = G(bp, "OnMouseButtonDown")
    e, r = g.entry(), g.result()
    foc = g.call(WIDGET, "SetKeyboardFocus", (300, 0))
    h = g.call(WBL, "Handled", (300, 250))
    g.link(h, "ReturnValue", r, "ReturnValue")
    g.link(e, "then", foc, "execute")
    g.link(foc, "then", r, "execute")
