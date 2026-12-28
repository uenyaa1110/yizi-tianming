"""WBP_RpgBase: rules of the RPG chapter (large map, backpack, splitting words, NPC quests, hearts, word combat, save steles).
Shares the small graph helpers and some functions with build_base. The child WBP_Rpg (build_rpg.py) supplies map and data.

Panels: Block/Fill solid, Hazard hurts, Push stones, Monster, Pickup (once), Source (endless pickup), Npc, Stele (save), Blank.
Solid and hazard cells are looked up through CellMap/HazardMap (cell key -> widget) because the map has ~1000 cells."""
import json
import os
import re
import unreal
from wg_lib import *
import build_base as B
import build_audio as A
from build_base import (W, P, UWCLASS, HIT, NEAR, YELLOW, WHITE, SOLVED, slot_of, pos_of, set_pos, dist_le, op, and_, or_, branch_on,
                        text_str, str_eq, arr_get, foreach, children, is_visible, set_vis, find, player_pos, open_popup, key_is)

BASE = "/Game/WBP_RpgBase"
SAVE = "/Game/BP_SaveRpg"
SAVE_C = SAVE + ".BP_SaveRpg_C"
SLOT = "RpgProgress"
PROG_C = "/Game/BP_SaveData.BP_SaveData_C"      # unlocked levels of the main game
TBT, TEX, IMGT = "/Script/UMG.TextBlock", "/Script/Engine.Texture2D", "/Script/UMG.Image"
NSLOT, NHEART = 24, 8
INK_DONE, INK_OPEN, INK_SWAP = (0.0, 0.13, 0.03, 1), (0.55, 0.01, 0.005, 1), (0.01, 0.05, 0.42, 1)


def cell_key(g, pos, at):
    """Pure: 1000 * column + row"""
    br = g.call(KML, "BreakVector2D", at)
    g.link(pos[0], pos[1], br, "InVec")
    r = []
    for i, ax in enumerate("XY"):
        d = op(g, "Divide_DoubleDouble", (br, ax), None, (at[0] + 200, at[1] + 120 * i), B=80.0)
        n = g.call(KML, "Round", (at[0] + 380, at[1] + 120 * i))
        g.link(d, "ReturnValue", n, "A")
        r.append(n)
    m = op(g, "Multiply_IntInt", (r[0], "ReturnValue"), None, (at[0] + 540, at[1]), B=1000)
    return (op(g, "Add_IntInt", (m, "ReturnValue"), (r[1], "ReturnValue"), (at[0] + 700, at[1] + 50)), "ReturnValue")


def s2t(g, src, at):
    n = g.call(KTL, "Conv_StringToText", at)
    g.link(src[0], src[1], n, "InString")
    return (n, "ReturnValue")


def cat(g, parts, at):
    """Concatenate literals and (node, pin) strings."""
    cur = None
    for i, p in enumerate(parts):
        if cur is None:
            cur = p
            continue
        n = g.call(KSTR, "Concat_StrStr", (at[0] + 180 * i, at[1]))
        for pin, v in (("A", cur), ("B", p)):
            if isinstance(v, tuple):
                g.link(v[0], v[1], n, pin)
            else:
                g.defaults(n, {pin: v})
        cur = (n, "ReturnValue")
    return cur


def feedback(g, msg, at, snd=""):
    return g.me("ShowFeedback", at, Msg=msg, **({"Snd": snd} if snd else {}))


def say(g, parts, at, snd=""):
    n = g.me("ShowFeedback", at, **({"Snd": snd} if snd else {}))
    t = s2t(g, cat(g, parts, (at[0] - 200, at[1] + 250)), (at[0] - 50, at[1] + 150))
    g.link(t[0], t[1], n, "Msg")
    return n


def getv(g, var, at):
    return (g.get(var, at), var)


def item(g, var, idx, at):
    return (arr_get(g, var, idx, at), "Item")


def lib_exec(g, lib, fn, links, at, **d):
    n = g.call(lib, fn, at, **d)
    for pin, src in links.items():
        g.link(src[0], src[1], n, pin)
    return n


def busy(g, at, names=("bLocked", "bDialog", "bBagOpen")):
    cur = getv(g, names[0], at)
    for i, n in enumerate(names[1:]):
        cur = (or_(g, cur, getv(g, n, (at[0], at[1] + 70 * (i + 1))), (at[0] + 200, at[1] + 60 * i)), "ReturnValue")
    return cur


# ---------------------------------------------------------------- save object
def build_save():
    if EAL.does_asset_exist(SAVE):
        return
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.SaveGame)
    bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_SaveRpg", "/Game", unreal.Blueprint, f)
    fields = [("Vis", "array:bool"), ("Texts", "array:string"), ("Npc", "array:string"), ("Words", "array:string"), ("Pos", "vector2d"), ("MaxHP", "int")]
    for n, t in fields:
        add_var(bp, n, t)
    compile_save(bp)
    g = add_func(bp, "Store", inputs=[("In" + n, t) for n, t in fields])
    e = g.entry()
    nodes = []
    for i, (n, t) in enumerate(fields):
        s = g.set(n, (300 + 250 * i, 0))
        g.link(e, "In" + n, s, n)
        nodes.append(s)
    g.chain(e, *nodes)
    g = add_func(bp, "Fetch", outputs=[("Out" + n, t) for n, t in fields])
    r = g.result()
    g.link(g.entry(), "then", r, "execute")
    for i, (n, t) in enumerate(fields):
        g.link(g.get(n, (100, 100 + 70 * i)), n, r, "Out" + n)
    compile_save(bp)


# ---------------------------------------------------------------- blueprint
def build():
    build_save()
    bp = new_widget_bp(BASE, replace=True)
    V = lambda n, t, d="", e=False: add_var(bp, n, t, d, editable=e)
    for n in ["Player", "Door", "Prompt", "World", "FoundWidget", "DialogBox", "BagBox", "Flash", "Banner"]:
        V(n, W)
    for n in ["Feedback", "RegionText", "BannerText", "DialogName", "DialogText", "BagInfo", "DictText"]:
        V(n, TBT)
    for n in ["RegionImg", "Portrait"]:
        V(n, IMGT)
    for n in ["Block", "Fill", "Push", "Hazard", "Monster", "Pickup", "Source", "Npc", "Stele", "Blank", "Word", "Mood"]:
        V(n + "Panel", P)
    V("SnapPanels", "array:" + P)
    V("Slots", "array:" + TBT); V("SlotButtons", "array:/Script/UMG.Button"); V("TextList", "array:" + TBT); V("Hearts", "array:" + IMGT)
    for n in ["BlankMap"]:
        V(n, "map:string:int", "", True)
    V("RecipeMap", "map:string:string", "", True); V("SplitMap", "map:string:string", "", True)
    V("RegionMap", "map:int:int", "", True); V("CellMap", "map:int:" + W); V("HazardMap", "map:int:" + W)
    for n in ["NpcName", "NpcTalk", "NpcThanks", "NpcAfter", "NpcWant", "NpcGive", "MonsterName", "MonsterWeak", "MonsterDrop", "RegionNames"]:
        V(n, "array:string", "", True)
    for n in ["NpcState", "Words", "SnapTexts", "DialogPages"]:
        V(n, "array:string")
    V("NpcPortrait", "array:int", "", True)
    for n in ["RegionArt", "Portraits"]:
        V(n, "array:" + TEX, "", True)
    for n in ["HeartFull", "HeartEmpty"]:
        V(n, TEX, "", True)
    for n in ["MonsterDirs", "MonsterStart", "StoneStart"]:
        V(n, "array:vector2d", "", True)
    V("SnapVis", "array:bool")
    for n in ["Prologue", "Epilogue"]:
        V(n, "string", "", True)
    for n, d in [("SelectedIndex", "-1"), ("HP", "3"), ("MaxHP", "3"), ("CurRegion", "-1"), ("DialogIdx", "0"), ("SnapIdx", "0"), ("AfterDialog", "0")]:
        V(n, "int", d)
    for n, d in [("ViewW", "1920.0"), ("ViewH", "700.0"), ("WorldW", "1920.0"), ("WorldH", "1080.0"), ("MonsterInterval", "0.6"),
                 ("ChaseRange", "320.0"), ("MoveDelay", "0.11")]:
        V(n, "float", d, True)
    for n in ["MonsterAcc", "LastMoveTime", "Invul", "FlashTime", "BannerTime"]:
        V(n, "float", "0.0")
    V("CamOffset", "vector2d"); V("SavePos", "vector2d"); V("TmpStr", "string"); V("SelfClass", UWCLASS, "", True); V("MenuClass", UWCLASS, "", True)
    V("ClearTitle", "text", "", True); V("ClearSub", "text", "", True); V("MonsterMsg", "text", "", True)
    for n in ["bLocked", "bDialog", "bBagOpen", "HitNear", "HitInv", "HitUnsolved", "TmpBlocked", "TmpMoved", "TmpPrompt"]:
        V(n, "bool", "false")
    V("SaveSlot", "string", SLOT, True); V("LevelNumber", "int", "0", True); A.music_var(bp); V("SfxMap", "map:string:" + A.SBASE, "", True); V("bAnswerReady", "bool", "false"); V("BlankCount", "int", "0", True)
    V("NextLevelClass", UWCLASS, "", True); V("ClearButton", "text", "", True); V("Prog", PROG_C)
    V("WordStart", "array:vector2d", "", True)
    for n in ["WordA", "WordB"]:
        V(n, "string")
    for n in ["BlankSwap", "BlankPush", "BlankBorrow", "WordChars", "EffSolves", "BlankTips"]:
        V(n, "array:string", "", True)
    V("HintOrder", "array:int", "", True); V("MonsterMode", "array:int")
    for n, d in [("EffNew", "0"), ("BlankIdx", "0"), ("HintBlank", "-1"), ("HintStep", "0")]:
        V(n, "int", d)
    for n in ["StepKey", "StepTip", "StepAnswer", "EffKey"]:
        V(n, "array:string", "", True)
    V("SourceCap", "map:string:int", "", True)
    for n, d in [("CurStep", "-1"), ("StepA", "-1"), ("Count", "0"), ("CountA", "0")]:
        V(n, "int", d)
    V("StuckTime", "float", "0.0"); V("AnswerWait", "float", "120.0", True); V("OldPos", "vector2d"); V("StepPrefix", "string")
    V("AnswerText", TBT); V("AnswerButton", "/Script/UMG.Button")
    # walking: held keys, one remembered tap, and the offset at which a step is still being drawn
    V("HeldDirs", "array:vector2d")
    for n in ["Queue", "StepDir", "StepFrom", "Glide", "MarkAt"]:
        V(n, "vector2d")
    V("bQueued", "bool", "false"); V("bBumped", "bool", "false"); V("bExpectKeys", "bool", "false", True)
    V("PressTime", "float", "0.0"); V("LastKeyTime", "float", "0.0", True)
    V("FirstRepeat", "float", "0.18", True); V("GlideSpeed", "float", "760.0", True)
    for n in ["Shoved", "PlayerGlow", "PlayerMark", "HandBox"]:
        V(n, W)
    V("GlowPanel", P); V("Lamps", "array:" + W); V("LampOn", "array:float"); V("HandText", TBT)
    V("LampLines", "array:string", "", True); V("PromptText", TBT)
    V("OldWord", "string"); V("ChaseSign", "float", "1.0"); V("PlayTime", "float", "0.0")
    compile_save(bp)

    for n in ("OnBlankSolved", "OnBlankUndo", "OnBehave", "OnNpcDone"):
        add_func(bp, n, inputs=[("Index", "int")])
    g = add_func(bp, "Sfx", inputs=[("Name", "string")])
    e = g.entry()
    f = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "SfxMap", (0, 200)), "Key": (e, "Name")}, (200, 200))
    b = branch_on(g, f, "ReturnValue", (300, 0))
    p = lib_exec(g, GPS, "PlaySound2D", {"Sound": (f, "Value")}, (600, 0))
    g.chain(e, b, p)
    g = add_func(bp, "ShowFeedback", inputs=[("Msg", "text"), ("Snd", "string")])
    e = g.entry()
    st = g.call(TB, "SetText", (300, 0))
    g.link(g.get("Feedback", (0, 200)), "Feedback", st, "self")
    g.link(e, "Msg", st, "InText")
    sx = g.me("Sfx", (600, 0)); g.link(e, "Snd", sx, "Name")
    g.chain(e, st, sx)
    steps = [B.build_find_near, lambda b: B.build_camera(b, "Glide"), f_forget, B.build_add_to_inventory, B.build_clear_selection, f_lookup, None,
             f_monster_blocked, f_hearts, f_refresh_bag, f_dialog, f_blank_active, f_finish, f_mark_step, f_find_step, f_count, f_moods, None, f_commit, f_enough, None,
             f_try_push, f_region, f_prompt, f_snapshot, None, f_hurt_respawn, None,
             f_danger, f_dialog_advance, f_give, f_toggle_bag, f_pause, None,
             f_chase, f_hint, f_answer, f_answer_button, f_push_word, f_reset, f_talk, f_attack, f_fill, f_save, f_split, f_slot, f_teach, f_touch_lamp, None,
             f_step_monsters, f_move, f_interact, f_init, None, f_walk, f_look, None, f_press, f_click, f_tick, None, f_keys]
    for s in steps:
        compile_save(bp) if s is None else s(bp)
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)


def f_lookup(bp):
    for name, mp in (("IsBlocked", "CellMap"), ("IsHazard", "HazardMap")):
        g = add_func(bp, name, inputs=[("Pos", "vector2d")], outputs=[("Blocked", "bool")])
        e, r = g.entry(), g.result()
        s0 = g.set("TmpBlocked", (250, 0), TmpBlocked=False)
        f = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, mp, (0, 200)), "Key": cell_key(g, (e, "Pos"), (0, 350))}, (900, 250))
        b1 = branch_on(g, f, "ReturnValue", (500, 0))
        s1 = g.set("TmpBlocked", (800, 0))
        g.link(is_visible(g, f, "Value", (1100, 200)), "ReturnValue", s1, "TmpBlocked")
        g.chain(e, s0, b1, s1, r)
        g.link(b1, "else", r, "execute")
        g.link(g.get("TmpBlocked", (1100, 100)), "TmpBlocked", r, "Blocked")


def f_monster_blocked(bp):
    B.any_of(bp, "IsMonsterBlocked", "HitUnsolved", ["PushPanel", "WordPanel", "NpcPanel", "StelePanel", "fn:IsHazard", "fn:IsBlocked"])


def f_try_push(bp):
    B.build_try_push(bp, ["BlockPanel", "PushPanel", "MonsterPanel", "PickupPanel", "SourcePanel", "BlankPanel", "NpcPanel", "StelePanel", "WordPanel"], Snd="splash")


def f_hearts(bp):
    g = add_func(bp, "UpdateHearts")
    e = g.entry()
    lp = foreach(g, getv(g, "Hearts", (0, 200)), (300, 0))
    i = (lp, "Array Index")
    on = branch_on(g, op(g, "Less_IntInt", i, getv(g, "MaxHP", (400, 300)), (550, 250)), "ReturnValue", (600, 0))
    sh, hd = set_vis(g, lp, "Array Element", "HitTestInvisible", (850, 0)), set_vis(g, lp, "Array Element", "Hidden", (850, 200))
    full = branch_on(g, op(g, "Less_IntInt", i, getv(g, "HP", (900, 400)), (1050, 350)), "ReturnValue", (1100, 0))
    g.link(e, "then", lp, "Exec")
    g.link(lp, "LoopBody", on, "execute")
    g.chain(on, sh, full)
    g.link(on, "else", hd, "execute")
    for pin, tex, y in (("then", "HeartFull", -100), ("else", "HeartEmpty", 150)):
        s = lib_exec(g, IMG, "SetBrushFromTexture", {"self": (lp, "Array Element"), "Texture": getv(g, tex, (1200, y + 120))}, (1400, y), bMatchSize=False)
        g.link(full, pin, s, "execute")


def f_refresh_bag(bp):
    g = add_func(bp, "RefreshBag")
    e = g.entry()
    j = lib_exec(g, KSTR, "JoinStringArray", {"SourceArray": getv(g, "Words", (0, 200))}, (200, 200), Separator="　")
    n = lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "Words", (0, 320))}, (200, 320))
    c = g.call(KSTR, "Conv_IntToString", (400, 320))
    g.link(n, "ReturnValue", c, "InInt")
    t = s2t(g, cat(g, ["字典（", (c, "ReturnValue"), "）　", (j, "ReturnValue")], (600, 250)), (1300, 250))
    s1 = lib_exec(g, TB, "SetText", {"self": getv(g, "DictText", (1300, 100)), "InText": t}, (1500, 0))
    sel = getv(g, "SelectedIndex", (0, 600))
    b = branch_on(g, op(g, "GreaterEqual_IntInt", sel, None, (200, 600), B=0), "ReturnValue", (1750, 0))
    ch = (text_str(g, *item(g, "Slots", sel, (400, 700)), (800, 700)), "ReturnValue")
    f = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "SplitMap", (900, 850)), "Key": ch}, (1200, 800))
    b2 = branch_on(g, f, "ReturnValue", (2000, 0))
    nodes = []
    for parts, at in ((["「", ch, "」　可拆成 ", (f, "Value"), "　（按 X 拆字）"], (2300, -200)), (["「", ch, "」　不能再拆了"], (2300, 150)),
                      (["點選或用數字鍵 1-8 選兩個字可合成；點空格可移動位置"], (2000, 500))):
        t = s2t(g, cat(g, parts, (at[0] - 700, at[1] + 1000)), (at[0], at[1] + 1000)) if len(parts) > 1 else None
        n = g.call(TB, "SetText", at)
        g.link(g.get("BagInfo", (at[0] - 150, at[1] + 100)), "BagInfo", n, "self")
        if t:
            g.link(t[0], t[1], n, "InText")
        else:
            g.defaults(n, {"InText": parts[0]})
        nodes.append(n)
    g.chain(e, s1, b, b2, nodes[0])
    g.link(b2, "else", nodes[1], "execute")
    g.link(b, "else", nodes[2], "execute")


def f_dialog(bp):
    g = add_func(bp, "ShowPage")
    e = g.entry()
    t = s2t(g, item(g, "DialogPages", getv(g, "DialogIdx", (0, 200)), (150, 200)), (550, 200))
    st = lib_exec(g, TB, "SetText", {"self": getv(g, "DialogText", (500, 100)), "InText": t}, (750, 0))
    g.chain(e, st, g.me("Sfx", (1000, 0), Name="page"))
    compile_save(bp)
    g = add_func(bp, "StartDialog", inputs=[("Who", "string"), ("Pages", "string"), ("Face", "int")])
    e = g.entry()
    b0 = branch_on(g, op(g, "EqualEqual_StrStr", (e, "Pages"), None, (100, 250), KSTR, B=""), "ReturnValue", (250, 0))
    pa = lib_exec(g, KSTR, "ParseIntoArray", {"SourceString": (e, "Pages")}, (300, 200), Delimiter="|", CullEmptyStrings=True)
    s1 = g.set("DialogPages", (500, 0)); g.link(pa, "ReturnValue", s1, "DialogPages")
    s2 = g.set("DialogIdx", (750, 0), DialogIdx=0)
    s3 = g.set("bDialog", (1000, 0), bDialog=True)
    nm = lib_exec(g, TB, "SetText", {"self": getv(g, "DialogName", (1050, 150)), "InText": s2t(g, (e, "Who"), (1050, 250))}, (1250, 0))
    bf = branch_on(g, op(g, "GreaterEqual_IntInt", (e, "Face"), None, (1300, 300), B=0), "ReturnValue", (1500, 0))
    tx = lib_exec(g, IMG, "SetBrushFromTexture", {"self": getv(g, "Portrait", (1500, 300)), "Texture": item(g, "Portraits", (e, "Face"), (1400, 450))}, (1750, -150), bMatchSize=False)
    sh, hd = set_vis(g, g.get("Portrait", (1900, -50)), "Portrait", "HitTestInvisible", (2000, -150)), set_vis(g, g.get("Portrait", (1700, 250)), "Portrait", "Hidden", (1800, 150))
    vb = set_vis(g, g.get("DialogBox", (2150, 150)), "DialogBox", "HitTestInvisible", (2300, 0))
    pg = g.me("ShowPage", (2550, 0))
    g.chain(e, b0)
    g.link(b0, "else", s1, "execute")
    g.chain(s1, s2, s3, nm, bf, tx, sh, vb, pg)
    g.link(bf, "else", hd, "execute")
    g.link(hd, "then", vb, "execute")


def f_dialog_advance(bp):
    g = add_func(bp, "AdvanceDialog")
    e = g.entry()
    nx = op(g, "Add_IntInt", getv(g, "DialogIdx", (0, 200)), None, (150, 200), B=1)
    s = g.set("DialogIdx", (300, 0)); g.link(nx, "ReturnValue", s, "DialogIdx")
    ln = lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "DialogPages", (300, 300))}, (450, 300))
    b = branch_on(g, op(g, "Less_IntInt", getv(g, "DialogIdx", (400, 200)), (ln, "ReturnValue"), (600, 200)), "ReturnValue", (600, 0))
    pg = g.me("ShowPage", (850, -100))
    off = g.set("bDialog", (850, 100), bDialog=False)
    hd = set_vis(g, g.get("DialogBox", (950, 250)), "DialogBox", "Hidden", (1100, 100))
    b2 = branch_on(g, op(g, "EqualEqual_IntInt", getv(g, "AfterDialog", (1100, 300)), None, (1250, 300), B=1), "ReturnValue", (1350, 100))
    lk = g.set("bLocked", (1600, 100), bLocked=True)
    g.chain(e, s, b, pg)
    g.link(b, "else", off, "execute")
    fin = g.me("FinishLevel", (1700, -50))
    g.chain(off, hd, b2, lk, fin)
    sec = g.call(KML, "FTrunc", (1100, 700)); g.link(g.get("PlayTime", (1000, 700)), "PlayTime", sec, "A")
    parts = []
    for i, fn in enumerate(("Divide_IntInt", "Percent_IntInt")):
        q = op(g, fn, (sec, "ReturnValue"), None, (1250, 700 + 100 * i), B=60)
        s = g.call(KSTR, "Conv_IntToString", (1400, 700 + 100 * i)); g.link(q, "ReturnValue", s, "InInt")
        parts.append((s, "ReturnValue"))
    sub = g.call(KTL, "Conv_TextToString", (1200, 550)); g.link(g.get("ClearSub", (1100, 550)), "ClearSub", sub, "InText")
    txt = s2t(g, cat(g, [(sub, "ReturnValue"), "　　遊玩時間 ", parts[0], " 分 ", parts[1], " 秒"], (1500, 550)), (2300, 550))
    open_popup(g, (fin, "then"), "/Game/WBP_Clear", {"Title": getv(g, "ClearTitle", (1600, 300)), "Subtitle": txt,
                                                     "ButtonText": getv(g, "ClearButton", (1600, 370)), "Next": getv(g, "NextLevelClass", (1600, 440))}, 10, 1950, 100)


def f_hurt_respawn(bp):
    g = add_func(bp, "Respawn")
    e = g.entry()
    h = g.set("HP", (250, 0)); g.link(g.get("MaxHP", (100, 150)), "MaxHP", h, "HP")
    iv = g.set("Invul", (500, 0), Invul=2.5)
    ps = set_pos(g, g.get("Player", (550, 150)), "Player", getv(g, "SavePos", (650, 300)), (800, 0))
    fk = g.me("ForgetKeys", (900, -150)); zg = g.set("Glide", (1000, -150), Glide=(0.0, 0.0)); g.chain(ps, fk, zg)
    prev = (zg, "then")
    x = 1100
    for panel, start in (("MonsterPanel", "MonsterStart"), ("PushPanel", "StoneStart")):
        lp = foreach(g, (children(g, panel, (x - 200, 250)), "ReturnValue"), (x, 0))
        mv = set_pos(g, lp, "Array Element", item(g, start, (lp, "Array Index"), (x + 100, 450)), (x + 350, 100))
        g.link(prev[0], prev[1], lp, "Exec")
        g.link(lp, "LoopBody", mv, "execute")
        prev = (lp, "Completed")
        x += 700
    uh = g.me("UpdateHearts", (x, 0)); cam = g.me("UpdateCamera", (x + 250, 0), Dt=0.0, Speed=0.0)
    fb = feedback(g, "你倒下了……又在碑前醒來。", (x + 500, 0), snd="wake")
    ur, up = g.me("UpdateRegion", (x + 750, 0)), g.me("UpdatePrompt", (x + 1000, 0))
    g.chain(e, h, iv, ps)
    g.link(prev[0], prev[1], uh, "execute")
    g.chain(uh, cam, fb, ur, up)
    compile_save(bp)

    g = add_func(bp, "Hurt", inputs=[("Msg", "text")])
    e = g.entry()
    b = branch_on(g, op(g, "Greater_DoubleDouble", getv(g, "Invul", (0, 200)), None, (150, 200), B=0.0), "ReturnValue", (250, 0))
    h = g.set("HP", (500, 0)); g.link(op(g, "Subtract_IntInt", getv(g, "HP", (250, 250)), None, (400, 250), B=1), "ReturnValue", h, "HP")
    iv = g.set("Invul", (750, 0), Invul=1.5); fl = g.set("FlashTime", (1000, 0), FlashTime=0.6)
    fb = g.me("ShowFeedback", (1250, 0), Snd="hurt"); g.link(e, "Msg", fb, "Msg")
    uh = g.me("UpdateHearts", (1500, 0))
    b2 = branch_on(g, op(g, "LessEqual_IntInt", getv(g, "HP", (1500, 250)), None, (1650, 250), B=0), "ReturnValue", (1750, 0))
    rs = g.me("Respawn", (2000, 0))
    g.chain(e, b)
    g.link(b, "else", h, "execute")
    g.chain(h, iv, fl, fb, uh, b2, rs)


def f_region(bp):
    g = add_func(bp, "UpdateRegion")
    e = g.entry()
    f = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "RegionMap", (0, 200)), "Key": cell_key(g, (player_pos(g, (0, 350)), "ReturnValue"), (450, 350))}, (1300, 250))
    b = branch_on(g, f, "ReturnValue", (300, 0))
    b2 = branch_on(g, op(g, "EqualEqual_IntInt", (f, "Value"), getv(g, "CurRegion", (1300, 400)), (1500, 350)), "ReturnValue", (550, 0))
    s = g.set("CurRegion", (800, 0)); g.link(f, "Value", s, "CurRegion")
    cur = getv(g, "CurRegion", (1700, 500))
    nm = s2t(g, item(g, "RegionNames", cur, (1800, 500)), (2200, 500))
    t1 = lib_exec(g, TB, "SetText", {"self": getv(g, "RegionText", (900, 200)), "InText": nm}, (1100, 0))
    t2 = lib_exec(g, TB, "SetText", {"self": getv(g, "BannerText", (1200, 200)), "InText": nm}, (1400, 0))
    im = lib_exec(g, IMG, "SetBrushFromTexture", {"self": getv(g, "RegionImg", (1500, 200)), "Texture": item(g, "RegionArt", cur, (1800, 700))}, (1700, 0), bMatchSize=False)
    bt = g.set("BannerTime", (2000, 0), BannerTime=3.0)
    g.chain(e, b, b2)
    g.link(b2, "else", s, "execute")
    g.chain(s, t1, t2, im, bt)


def f_prompt(bp):
    g = add_func(bp, "UpdatePrompt")
    e = g.entry()
    pp = (player_pos(g, (0, 500)), "ReturnValue")
    s0 = g.set("TmpPrompt", (250, 0), TmpPrompt=False)
    yes = g.set("TmpPrompt", (3000, -300), TmpPrompt=True)
    end = branch_on(g, g.get("TmpPrompt", (3200, 200)), "TmpPrompt", (3300, 0))
    word = lambda parts, at: lib_exec(g, TB, "SetText", {"self": getv(g, "PromptText", (at[0] - 150, at[1] + 120)), "InText": s2t(g, cat(g, parts, (at[0] - 500, at[1] + 300)), (at[0] - 150, at[1] + 250))}, at)
    t0 = lib_exec(g, TB, "SetText", {"self": getv(g, "PromptText", (250, 150))}, (380, 0), InText="空白鍵")
    g.chain(s0, t0)
    prev, x = [(t0, "then")], 500
    # the player's own cell first: standing on a sentence hides its word, so the tag repeats it
    for panel, rad in (("BlankPanel", HIT), ("PickupPanel", NEAR), ("SourcePanel", NEAR), ("NpcPanel", NEAR), ("StelePanel", NEAR)):
        f = find(g, panel, pp, (x, 0), rad)
        b = branch_on(g, f, "Hit", (x + 250, 0))
        for n, pin in prev:
            g.link(n, pin, f, "execute")
        g.chain(f, b)
        prev = [(b, "else")]
        if panel == "BlankPanel":
            ba = g.me("BlankActive", (x + 400, -150)); g.link(f, "Found", ba, "Cell")
            b2 = branch_on(g, ba, "Active", (x + 600, -150))
            c, out = g.cast(TBT, (x + 400, -700)); g.link(f, "Found", c, "Object")
            g.chain(b, ba, b2, word(["「", (text_str(g, c, out, (x + 550, -700)), "ReturnValue"), "」　空白鍵"], (x + 900, -900)), yes)
            prev.append((b2, "else"))
        else:
            g.link(b, "then", yes, "execute")
        x += 500
    near = dist_le(g, (pos_of(g, g.get("Door", (x, 500)), "Door", (x + 150, 550)), "ReturnValue"), pp, HIT, (x + 550, 550))
    b = branch_on(g, near, "ReturnValue", (x, 0))
    for n, pin in prev:
        g.link(n, pin, b, "execute")
    g.link(b, "then", yes, "execute")
    g.link(b, "else", end, "execute")
    prm = g.get("Prompt", (3400, 300))
    off = op(g, "Add_Vector2DVector2D", pp, None, (3300, 400), B=(36.0, -4.0))
    sp = set_pos(g, prm, "Prompt", (off, "ReturnValue"), (3600, -100))
    g.chain(e, s0)
    g.chain(yes, end, sp, set_vis(g, prm, "Prompt", "HitTestInvisible", (3900, -100)))
    g.link(end, "else", set_vis(g, prm, "Prompt", "Hidden", (3600, 200)), "execute")


def f_danger(bp):
    g = add_func(bp, "CheckDanger")
    e = g.entry()
    f = find(g, "MonsterPanel", (player_pos(g, (0, 400)), "ReturnValue"), (300, 0))
    b = branch_on(g, f, "Hit", (550, 0))
    h = g.me("Hurt", (800, 0)); g.link(g.get("MonsterMsg", (650, 150)), "MonsterMsg", h, "Msg")
    ix = lib_exec(g, PANEL, "GetChildIndex", {"self": getv(g, "MonsterPanel", (550, 350)), "Content": (f, "Found")}, (700, 350))
    b2 = branch_on(g, op(g, "EqualEqual_IntInt", item(g, "MonsterMode", (ix, "ReturnValue"), (850, 350)), None, (1200, 350), B=4), "ReturnValue", (700, 100))
    g.chain(e, f, b, b2)
    g.link(b2, "else", h, "execute")


def f_snapshot(bp):
    """WriteSave / LoadSave: visibility of every map piece + texts + quest state."""
    g = add_func(bp, "WriteSave")
    e = g.entry()
    c1 = lib_exec(g, KAL, "Array_Clear", {"TargetArray": getv(g, "SnapVis", (0, 200))}, (250, 0))
    c2 = lib_exec(g, KAL, "Array_Clear", {"TargetArray": getv(g, "SnapTexts", (250, 200))}, (500, 0))
    lp = foreach(g, getv(g, "SnapPanels", (500, 250)), (750, 0))
    ch = g.call(PANEL, "GetAllChildren", (900, 250)); g.link(lp, "Array Element", ch, "self")
    l2 = foreach(g, (ch, "ReturnValue"), (1050, 0))
    ad = lib_exec(g, KAL, "Array_Add", {"TargetArray": getv(g, "SnapVis", (1200, 200)), "NewItem": (is_visible(g, l2, "Array Element", (1200, 300)), "ReturnValue")}, (1400, 0))
    l3 = foreach(g, getv(g, "TextList", (700, 600)), (1000, 550))
    a2 = lib_exec(g, KAL, "Array_Add", {"TargetArray": getv(g, "SnapTexts", (1200, 750)), "NewItem": (text_str(g, l3, "Array Element", (1200, 850)), "ReturnValue")}, (1500, 550))
    mk = g.call(GPS, "CreateSaveGameObject", (1700, 400), SaveGameClass=SAVE_C)
    cs, out = g.cast(SAVE_C, (1900, 550)); g.link(mk, "ReturnValue", cs, "Object")
    st = lib_exec(g, C(SAVE_C), "Store", {"self": (cs, out), "InVis": getv(g, "SnapVis", (1900, 650)), "InTexts": getv(g, "SnapTexts", (1900, 720)),
                                          "InNpc": getv(g, "NpcState", (1900, 790)), "InWords": getv(g, "Words", (1900, 860)),
                                          "InPos": getv(g, "SavePos", (1900, 930)), "InMaxHP": getv(g, "MaxHP", (1900, 1000))}, (2200, 400))
    wr = lib_exec(g, GPS, "SaveGameToSlot", {"SaveGameObject": (cs, out), "SlotName": getv(g, "SaveSlot", (2350, 600))}, (2500, 400), UserIndex=0)
    ts = g.call(KSTR, "Conv_DoubleToString", (100, 700)); g.link(g.get("PlayTime", (0, 700)), "PlayTime", ts, "InDouble")
    tm = lib_exec(g, KAL, "Array_Set", {"TargetArray": getv(g, "NpcState", (0, 800)), "Index": state_idx(g, getv(g, "BlankCount", (-200, 900)), (-100, 950)),
                                        "Item": (ts, "ReturnValue")}, (120, 0), bSizeToFit=True)
    g.chain(e, tm, c1, c2)
    g.link(c2, "then", lp, "Exec"); g.link(lp, "LoopBody", l2, "Exec"); g.link(l2, "LoopBody", ad, "execute")
    g.link(lp, "Completed", l3, "Exec"); g.link(l3, "LoopBody", a2, "execute"); g.link(l3, "Completed", mk, "execute")
    g.chain(mk, st, wr)

    g = add_func(bp, "LoadSave", outputs=[("Loaded", "bool")])
    e, r = g.entry(), g.result()
    s0 = g.set("TmpMoved", (200, 0), TmpMoved=False)
    ex = lib_exec(g, GPS, "DoesSaveGameExist", {"SlotName": getv(g, "SaveSlot", (300, 200))}, (450, 0), UserIndex=0)
    b = branch_on(g, ex, "ReturnValue", (700, 0))
    ld = lib_exec(g, GPS, "LoadGameFromSlot", {"SlotName": getv(g, "SaveSlot", (800, 200))}, (950, 0), UserIndex=0)
    cs, out = g.cast(SAVE_C, (1150, 200)); g.link(ld, "ReturnValue", cs, "Object")
    fe = lib_exec(g, C(SAVE_C), "Fetch", {"self": (cs, out)}, (1350, 0))
    nodes, x = [], 1650
    for var, pin in (("SnapVis", "OutVis"), ("SnapTexts", "OutTexts"), ("NpcState", "OutNpc"), ("Words", "OutWords"), ("SavePos", "OutPos"), ("MaxHP", "OutMaxHP"), ("HP", "OutMaxHP")):
        n = g.set(var, (x, 0)); g.link(fe, pin, n, var); nodes.append(n); x += 250
    ti = state_idx(g, getv(g, "BlankCount", (x - 200, -500)), (x - 100, -400))
    rz = lib_exec(g, KAL, "Array_Resize", {"TargetArray": getv(g, "NpcState", (x, -250)),
                  "Size": step_idx(g, (lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "StepKey", (x, -600))}, (x + 150, -600)), "ReturnValue"), (x + 200, -500))}, (x, -120))
    td = g.call(KSTR, "Conv_StringToDouble", (x + 500, -200)); g.link(*item(g, "NpcState", ti, (x + 200, -250)), td, "InString")
    pt = g.set("PlayTime", (x + 120, -120)); g.link(td, "ReturnValue", pt, "PlayTime")
    nodes += [rz, pt]
    z = g.set("SnapIdx", (x, 0), SnapIdx=0)
    lp = foreach(g, getv(g, "SnapPanels", (x, 250)), (x + 250, 0))
    ch = g.call(PANEL, "GetAllChildren", (x + 400, 250)); g.link(lp, "Array Element", ch, "self")
    l2 = foreach(g, (ch, "ReturnValue"), (x + 550, 0))
    bv = branch_on(g, *item(g, "SnapVis", getv(g, "SnapIdx", (x + 600, 300)), (x + 700, 300)), (x + 850, 0))
    on, off = set_vis(g, l2, "Array Element", "HitTestInvisible", (x + 1100, -100)), set_vis(g, l2, "Array Element", "Hidden", (x + 1100, 100))
    inc = g.set("SnapIdx", (x + 1400, 0)); g.link(op(g, "Add_IntInt", getv(g, "SnapIdx", (x + 1200, 300)), None, (x + 1350, 300), B=1), "ReturnValue", inc, "SnapIdx")
    l3 = foreach(g, getv(g, "TextList", (x + 300, 700)), (x + 550, 600))
    tx = lib_exec(g, TB, "SetText", {"self": (l3, "Array Element"), "InText": s2t(g, item(g, "SnapTexts", (l3, "Array Index"), (x + 700, 800)), (x + 1100, 800))}, (x + 1300, 600))
    ps = set_pos(g, g.get("Player", (x + 1500, 900)), "Player", getv(g, "SavePos", (x + 1500, 1000)), (x + 1700, 600))
    s1 = g.set("TmpMoved", (x + 2000, 600), TmpMoved=True)
    g.chain(e, s0, ex, b, ld, fe, *nodes, z)
    g.link(z, "then", lp, "Exec"); g.link(lp, "LoopBody", l2, "Exec"); g.link(l2, "LoopBody", bv, "execute")
    g.link(bv, "then", on, "execute"); g.link(bv, "else", off, "execute"); g.link(on, "then", inc, "execute"); g.link(off, "then", inc, "execute")
    g.link(lp, "Completed", l3, "Exec"); g.link(l3, "LoopBody", tx, "execute"); g.link(l3, "Completed", ps, "execute")
    g.chain(ps, s1, r)
    g.link(b, "else", r, "execute")
    g.link(g.get("TmpMoved", (x + 2000, 750)), "TmpMoved", r, "Loaded")


def f_give(bp):
    g = add_func(bp, "GiveItem", inputs=[("Ch", "string")])
    e = g.entry()
    b = branch_on(g, op(g, "EqualEqual_StrStr", (e, "Ch"), None, (100, 200), KSTR, B=""), "ReturnValue", (250, 0))
    a = g.me("AddToInventory", (500, 100)); t = s2t(g, (e, "Ch"), (350, 250)); g.link(t[0], t[1], a, "Item")
    fb = say(g, ["得到「", (e, "Ch"), "」"], (800, 100), snd="pick")
    g.chain(e, b)
    g.link(b, "else", a, "execute")
    g.chain(a, fb)


def f_toggle_bag(bp):
    g = add_func(bp, "ToggleBag")
    e = g.entry()
    b0 = branch_on(g, *busy(g, (0, 200), ("bLocked", "bDialog")), (250, 0))
    foc = g.call(WIDGET, "SetKeyboardFocus", (450, 100))
    b = branch_on(g, g.get("bBagOpen", (500, 250)), "bBagOpen", (650, 100))
    g.chain(e, b0)
    g.link(b0, "else", foc, "execute")
    g.chain(foc, b)
    for pin, val, vis, y in (("then", False, "Hidden", 0), ("else", True, "Visible", 250)):
        s = g.set("bBagOpen", (900, y), bBagOpen=val)
        v = set_vis(g, g.get("BagBox", (950, y + 130)), "BagBox", vis, (1150, y))
        g.link(b, pin, s, "execute")
        g.chain(s, v, g.me("RefreshBag", (1400, y)))


def f_pause(bp):
    g = add_func(bp, "OpenPause")
    e = g.entry()
    no = or_(g, getv(g, "bLocked", (0, 200)), (g.call(GPS, "IsGamePaused", (0, 250)), "ReturnValue"), (200, 200))
    b = branch_on(g, no, "ReturnValue", (300, 0))
    sp = g.call(GPS, "SetGamePaused", (550, 0), bPaused=True)
    fk = g.me("ForgetKeys", (420, 150))         # the key-up event will go to the pause window
    g.chain(e, b)
    g.link(b, "else", fk, "execute"); g.chain(fk, sp)
    open_popup(g, (sp, "then"), "/Game/WBP_PauseStage", {"InLevelClass": getv(g, "SelfClass", (700, 300)), "InLevel": (g.self_ref((700, 400)), "self"),
                                                         "InSlot": getv(g, "SaveSlot", (700, 500))}, 20, 850, 0)


def f_talk(bp):
    g = add_func(bp, "TalkTo", inputs=[("Who", W)])
    e = g.entry()
    ix = lib_exec(g, PANEL, "GetChildIndex", {"self": getv(g, "NpcPanel", (0, 200)), "Content": (e, "Who")}, (150, 200))
    i = (ix, "ReturnValue")

    def talk(arr, at):
        n = g.me("StartDialog", at)
        g.link(*item(g, "NpcName", i, (at[0] - 400, at[1] + 150)), n, "Who")
        g.link(*item(g, arr, i, (at[0] - 400, at[1] + 250)), n, "Pages")
        g.link(*item(g, "NpcPortrait", i, (at[0] - 400, at[1] + 350)), n, "Face")
        return n

    def done(at):
        s = lib_exec(g, KAL, "Array_Set", {"TargetArray": getv(g, "NpcState", (at[0] - 150, at[1] + 150)), "Index": i}, at, bSizeToFit=True)
        g.defaults(s, {"Item": "1"})
        gv = g.me("GiveItem", (at[0] + 300, at[1])); g.link(*item(g, "NpcGive", i, (at[0] + 50, at[1] + 250)), gv, "Ch")
        od = g.me("OnNpcDone", (at[0] + 550, at[1])); g.link(i[0], i[1], od, "Index")
        k = g.call(KSTR, "Conv_IntToString", (at[0] + 500, at[1] + 250)); g.link(i[0], i[1], k, "InInt")
        mk = g.me("MarkStep", (at[0] + 780, at[1])); kk = cat(g, ["n", (k, "ReturnValue")], (at[0] + 600, at[1] + 300)); g.link(kk[0], kk[1], mk, "Key")
        g.chain(s, gv, od, mk)
        return s, mk
    b1 = branch_on(g, str_eq(g, item(g, "NpcState", i, (300, 300)), "1", (700, 300)), "ReturnValue", (500, 0))
    want = item(g, "NpcWant", i, (300, 500))
    b2 = branch_on(g, str_eq(g, want, "", (700, 450)), "ReturnValue", (800, 100))
    g.chain(e, b1, talk("NpcAfter", (1200, -400)))
    g.link(b1, "else", b2, "execute")
    s, od = done((1200, 50))
    g.link(b2, "then", s, "execute")
    g.link(od, "then", talk("NpcTalk", (2300, 50)), "execute")
    # quest: the wanted word must be selected
    sel = getv(g, "SelectedIndex", (800, 800))
    b3 = branch_on(g, op(g, "GreaterEqual_IntInt", sel, None, (950, 800), B=0), "ReturnValue", (1100, 600))
    slot = item(g, "Slots", sel, (1000, 950))
    b4 = branch_on(g, op(g, "EqualEqual_StrStr", (text_str(g, slot[0], slot[1], (1400, 950)), "ReturnValue"), want, (1800, 900), KSTR), "ReturnValue", (1400, 600))
    ask = talk("NpcTalk", (2300, 1200))
    ct = g.call(TB, "SetText", (1700, 600)); g.link(slot[0], slot[1], ct, "self")
    cs = g.me("ClearSelection", (1950, 600))
    s, od = done((2300, 600))
    g.link(b2, "else", b3, "execute")
    g.chain(b3, b4, ct, cs, s)
    g.link(b3, "else", ask, "execute")
    g.link(b4, "else", ask, "execute")
    g.link(od, "then", talk("NpcThanks", (3300, 600)), "execute")


def f_attack(bp):
    g = add_func(bp, "TryAttack", inputs=[("M", W)])
    e = g.entry()
    ix = lib_exec(g, PANEL, "GetChildIndex", {"self": getv(g, "MonsterPanel", (0, 200)), "Content": (e, "M")}, (150, 200))
    i = (ix, "ReturnValue")
    slot = item(g, "Slots", getv(g, "SelectedIndex", (0, 400)), (150, 400))
    s = g.set("TmpStr", (300, 0)); g.link(text_str(g, slot[0], slot[1], (500, 400)), "ReturnValue", s, "TmpStr")
    ch = getv(g, "TmpStr", (700, 300))
    has = lib_exec(g, KSTR, "Contains", {"SearchIn": item(g, "MonsterWeak", i, (500, 550)), "Substring": ch}, (950, 400))
    b = branch_on(g, has, "ReturnValue", (600, 0))
    hd = set_vis(g, e, "M", "Hidden", (900, -100))
    nm = item(g, "MonsterName", i, (900, 700))
    ok = say(g, ["「", ch, "」擊退了", nm, "！"], (1500, -100), snd="repel")
    gv = g.me("GiveItem", (2200, -100)); g.link(*item(g, "MonsterDrop", i, (1900, 200)), gv, "Ch")
    no = say(g, ["「", ch, "」對", nm, "沒有用。"], (1500, 900), snd="fail")
    g.chain(e, s, b, hd, ok, gv)
    g.link(b, "else", no, "execute")


def f_fill(bp):
    """Put the selected word into the sentence. An exchangeable word goes back to the slot and its effect is undone first."""
    g = add_func(bp, "TryFillBlank", inputs=[("Cell", W)])
    e = g.entry()
    c, out = g.cast(TBT, (0, 250)); g.link(e, "Cell", c, "Object")
    ix = lib_exec(g, PANEL, "GetChildIndex", {"self": getv(g, "BlankPanel", (0, 400)), "Content": (e, "Cell")}, (150, 400))
    s0 = g.set("BlankIdx", (250, 0)); g.link(ix, "ReturnValue", s0, "BlankIdx")
    s1 = g.set("OldWord", (500, 0)); g.link(text_str(g, c, out, (200, 250)), "ReturnValue", s1, "OldWord")
    sel = getv(g, "SelectedIndex", (400, 500))
    b1 = branch_on(g, op(g, "GreaterEqual_IntInt", sel, None, (550, 500), B=0), "ReturnValue", (750, 0))
    empty = lambda at: str_eq(g, getv(g, "OldWord", at), BLANK, (at[0] + 200, at[1]))
    b1b = branch_on(g, empty((700, 400)), "ReturnValue", (950, 300))
    slot = item(g, "Slots", sel, (500, 650))
    s2 = g.set("TmpStr", (1000, 0)); g.link(text_str(g, slot[0], slot[1], (900, 650)), "ReturnValue", s2, "TmpStr")
    ch = getv(g, "TmpStr", (1200, 300))

    def effect(word, at):
        si = g.call(KSTR, "Conv_IntToString", at); g.link(g.get("BlankIdx", (at[0] - 150, at[1])), "BlankIdx", si, "InInt")
        return lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "BlankMap", (at[0] + 400, at[1] - 100)), "Key": cat(g, [(si, "ReturnValue"), ":", word], (at[0] + 100, at[1] + 60))}, (at[0] + 700, at[1]))
    f = effect(ch, (1200, 450))
    s3 = g.set("EffNew", (1300, 0)); g.link(f, "Value", s3, "EffNew")
    b2 = branch_on(g, f, "ReturnValue", (1550, 0))
    b3 = branch_on(g, empty((1500, 200)), "ReturnValue", (1850, 0))
    join = g.me("ClearSelection", (3300, 0))
    word = s2t(g, ch, (2000, 250))
    # empty box
    p1 = lib_exec(g, TB, "SetText", {"self": (c, out), "InText": word}, (2150, -200))
    p2 = lib_exec(g, TB, "SetColorAndOpacity", {"self": (c, out)}, (2400, -200), InColorAndOpacity=slate_color(INK_DONE))
    p3 = g.call(TB, "SetText", (2650, -200)); g.link(slot[0], slot[1], p3, "self")
    sw = branch_on(g, str_eq(g, item(g, "BlankSwap", getv(g, "BlankIdx", (2150, -500)), (2250, -500)), "1", (2550, -500)), "ReturnValue", (2400, -350))
    g.chain(b3, p1, sw); g.link(sw, "then", p3, "execute"); g.link(sw, "else", p2, "execute"); g.chain(p2, p3, join)
    # exchange
    un = g.me("OnBlankUndo", (2150, 400)); g.link(effect(getv(g, "OldWord", (1700, 900)), (1700, 800)), "Value", un, "Index")
    q1 = lib_exec(g, TB, "SetText", {"self": (c, out), "InText": word}, (2450, 400))
    q2 = lib_exec(g, TB, "SetText", {"self": slot, "InText": s2t(g, getv(g, "OldWord", (2500, 600)), (2600, 600))}, (2750, 400))
    g.link(b3, "else", un, "execute"); g.chain(un, q1, q2, join)
    g.chain(join, g.me("CommitBlank", (3650, 0)))
    bp0 = branch_on(g, str_eq(g, item(g, "BlankPush", getv(g, "BlankIdx", (500, -300)), (600, -300)), "1", (900, -300)), "ReturnValue", (620, 0))
    g.chain(e, s0, s1, bp0, feedback(g, "這一格太重了，要把地上的字推進去。", (900, -500), snd="fail"))
    g.link(bp0, "else", b1, "execute")
    g.chain(b1, s2, s3, b2, b3)
    # nothing selected on a filled borrow blank: take the word back
    bw = branch_on(g, str_eq(g, item(g, "BlankBorrow", getv(g, "BlankIdx", (700, 1400)), (800, 1400)), "1", (1100, 1400)), "ReturnValue", (1200, 1300))
    ad = g.me("AddToInventory", (1500, 1200)); at_ = s2t(g, getv(g, "OldWord", (1300, 1450)), (1400, 1450)); g.link(at_[0], at_[1], ad, "Item")
    ba = branch_on(g, ad, "Added", (1750, 1200))
    ub = g.me("OnBlankUndo", (2000, 1200)); g.link(effect(getv(g, "OldWord", (1500, 1650)), (1500, 1600)), "Value", ub, "Index")
    tb = lib_exec(g, TB, "SetText", {"self": (c, out)}, (2300, 1200), InText=BLANK)
    tc = lib_exec(g, TB, "SetColorAndOpacity", {"self": (c, out)}, (2550, 1200), InColorAndOpacity=slate_color(INK_SWAP))
    ns = lib_exec(g, KAL, "Array_Set", {"TargetArray": getv(g, "NpcState", (2600, 1400)), "Index": state_idx(g, getv(g, "BlankIdx", (2300, 1500)), (2400, 1500))}, (2800, 1200), bSizeToFit=True)
    g.defaults(ns, {"Item": "0"})
    ok = say(g, ["你把「", getv(g, "OldWord", (2700, 1700)), "」拿了回來，句子空了。"], (3300, 1200), snd="split")
    g.chain(bw, ad, ba, ub, tb, tc, ns, ok, g.me("RefreshBag", (3600, 1200)), g.me("ShowMoods", (3850, 1200)))
    g.link(ba, "else", feedback(g, "背包滿了，拿不回來。", (2000, 1500)), "execute")
    g.link(b1, "else", b1b, "execute")
    g.link(b1b, "then", feedback(g, "先選背包裡的字，再按空白鍵填入。", (1200, 900)), "execute")
    g.link(b1b, "else", bw, "execute")
    g.link(bw, "else", feedback(g, "這個字可以替換：先選背包裡的字，再按空白鍵交換。", (1200, 1100)), "execute")
    g.link(b2, "else", feedback(g, "這個字放進這裡似乎不太對。", (1850, 1200), snd="fail"), "execute")


def f_save(bp):
    g = add_func(bp, "TrySave")
    e = g.entry()
    s = g.set("SavePos", (250, 0)); g.link(player_pos(g, (0, 200)), "ReturnValue", s, "SavePos")
    h = g.set("HP", (500, 0)); g.link(g.get("MaxHP", (350, 150)), "MaxHP", h, "HP")
    g.chain(e, s, h, g.me("UpdateHearts", (750, 0)), g.me("WriteSave", (1000, 0)), feedback(g, "你在碑上刻下名字。（已存檔，心已補滿）", (1250, 0), snd="save"))


def f_split(bp):
    g = add_func(bp, "SplitSelected")
    e = g.entry()
    sel = getv(g, "SelectedIndex", (0, 200))
    b0 = branch_on(g, op(g, "GreaterEqual_IntInt", sel, None, (150, 200), B=0), "ReturnValue", (250, 0))
    slot = item(g, "Slots", sel, (100, 350))
    f = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "SplitMap", (500, 450)), "Key": (text_str(g, slot[0], slot[1], (450, 350)), "ReturnValue")}, (850, 350))
    b1 = branch_on(g, f, "ReturnValue", (500, 0))
    s = g.set("TmpStr", (750, 0)); g.link(f, "Value", s, "TmpStr")     # pure lookups re-read the slot, so remember the parts first
    sp = lib_exec(g, KSTR, "Split", {"SourceString": getv(g, "TmpStr", (900, 250))}, (1050, 250), InStr="+")
    l, r = s2t(g, (sp, "LeftS"), (1250, 200)), s2t(g, (sp, "RightS"), (1250, 350))
    a = g.me("AddToInventory", (1300, 0)); g.link(r[0], r[1], a, "Item")
    b2 = branch_on(g, a, "Added", (1550, 0))
    st = g.call(TB, "SetText", (1800, 0)); g.link(slot[0], slot[1], st, "self"); g.link(l[0], l[1], st, "InText")
    ok = say(g, ["拆成「", (sp, "LeftS"), "」與「", (sp, "RightS"), "」"], (2300, 0), snd="split")
    cs = g.me("ClearSelection", (2600, 0)); rb = g.me("RefreshBag", (2850, 0))
    g.chain(e, b0, b1, s, a, b2, st, ok, cs, rb)
    g.link(b0, "else", feedback(g, "先選一個合成字，再按 X 拆開。", (500, 700)), "execute")
    g.link(b1, "else", feedback(g, "這個字不能再拆了。", (750, 700), snd="fail"), "execute")
    g.link(b2, "else", feedback(g, "背包已滿，沒有位置放拆下的字。", (1800, 700)), "execute")


def f_slot(bp):
    g = add_func(bp, "OnSlotClicked", inputs=[("Index", "int")])
    e = g.entry()
    bl = branch_on(g, *busy(g, (0, 200), ("bLocked", "bDialog")), (150, 0))
    foc = g.call(WIDGET, "SetKeyboardFocus", (350, 100))
    sel = getv(g, "SelectedIndex", (400, 300))
    b1 = branch_on(g, op(g, "Less_IntInt", sel, None, (550, 300), B=0), "ReturnValue", (600, 100))
    new = item(g, "Slots", (e, "Index"), (400, 500)); old = item(g, "Slots", sel, (400, 650))
    ns, os_ = (text_str(g, new[0], new[1], (800, 500)), "ReturnValue"), (text_str(g, old[0], old[1], (800, 650)), "ReturnValue")
    rb = g.me("RefreshBag", (4200, 100))
    # nothing selected: select if not empty
    b2 = branch_on(g, str_eq(g, ns, "", (1200, 450)), "ReturnValue", (850, -200))
    ss = g.set("SelectedIndex", (1100, -200)); g.link(e, "Index", ss, "SelectedIndex")
    ye = g.call(BTN, "SetBackgroundColor", (1400, -200), InBackgroundColor=YELLOW); g.link(*item(g, "SlotButtons", (e, "Index"), (1100, -50)), ye, "self")
    g.link(b1, "then", b2, "execute"); g.link(b2, "else", ss, "execute"); g.chain(ss, ye, g.me("Sfx", (1650, -200), Name="click"), rb)
    # same slot: unselect
    b3 = branch_on(g, op(g, "EqualEqual_IntInt", sel, (e, "Index"), (850, 300)), "ReturnValue", (850, 150))
    clr = g.me("ClearSelection", (3900, 100)); g.link(clr, "then", rb, "execute")
    g.link(b1, "else", b3, "execute"); g.link(b3, "then", clr, "execute")
    # empty target: move
    b4 = branch_on(g, str_eq(g, ns, "", (1200, 600)), "ReturnValue", (1100, 250))
    m0 = g.set("TmpStr", (1350, 200)); g.link(os_[0], os_[1], m0, "TmpStr")
    t = s2t(g, getv(g, "TmpStr", (1400, 350)), (1550, 350))
    m1 = lib_exec(g, TB, "SetText", {"self": new, "InText": t}, (1700, 200)); m2 = g.call(TB, "SetText", (1950, 200)); g.link(old[0], old[1], m2, "self")
    g.link(b3, "else", b4, "execute"); g.chain(b4, m0, m1, m2, clr)
    # combine
    f = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "RecipeMap", (1500, 800)), "Key": cat(g, [os_, "+", ns], (1300, 700))}, (1900, 750))
    b5 = branch_on(g, f, "ReturnValue", (1350, 500))
    c0 = g.set("TmpStr", (1600, 500)); g.link(f, "Value", c0, "TmpStr")
    ch = getv(g, "TmpStr", (2100, 700))
    c1 = lib_exec(g, TB, "SetText", {"self": old, "InText": s2t(g, ch, (2200, 600))}, (2300, 500)); c2 = g.call(TB, "SetText", (2550, 500)); g.link(new[0], new[1], c2, "self")
    kn = lib_exec(g, KAL, "Array_Contains", {"TargetArray": getv(g, "Words", (2500, 750)), "ItemToFind": ch}, (2650, 750))
    b6 = branch_on(g, kn, "ReturnValue", (2800, 500))
    say1 = say(g, ["合成了「", ch, "」"], (3500, 900), snd="combine")
    ad = lib_exec(g, KAL, "Array_Add", {"TargetArray": getv(g, "Words", (2850, 900)), "NewItem": ch}, (3000, 600))
    ln = lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "Words", (3000, 800))}, (3150, 800))
    md = op(g, "Percent_IntInt", (ln, "ReturnValue"), None, (3300, 800), B=4)
    b7 = branch_on(g, and_(g, (op(g, "EqualEqual_IntInt", (md, "ReturnValue"), None, (3450, 750), B=0), "ReturnValue"),
                          (op(g, "Less_IntInt", getv(g, "MaxHP", (3300, 950)), None, (3450, 1000), B=NHEART), "ReturnValue"), (3600, 800)), "ReturnValue", (3250, 600))
    u1 = g.set("MaxHP", (3500, 500)); g.link(op(g, "Add_IntInt", getv(g, "MaxHP", (3300, 1100)), None, (3450, 1100), B=1), "ReturnValue", u1, "MaxHP")
    u2 = g.set("HP", (3750, 500)); g.link(g.get("MaxHP", (3600, 650)), "MaxHP", u2, "HP")
    say2 = say(g, ["合成了「", ch, "」——你認得的字更多了，心的上限提升！"], (4300, 900), snd="combine")
    uh = g.me("UpdateHearts", (4000, 500))
    say3 = say(g, ["新字「", ch, "」寫進了字典"], (3500, 1600), snd="combine")
    bad = feedback(g, "這兩個字合不起來。", (1600, 1200), snd="fail")
    g.link(b4, "else", b5, "execute"); g.link(b5, "else", bad, "execute"); g.link(bad, "then", clr, "execute")
    g.chain(b5, c0, c1, c2, b6, say1, clr)
    g.link(b6, "else", ad, "execute"); g.chain(ad, b7, u1, u2, uh, say2, clr)
    b8 = branch_on(g, and_(g, beginner(g, (3300, 1500)), (op(g, "EqualEqual_IntInt", (ln, "ReturnValue"), None, (3300, 1700), B=1), "ReturnValue"), (3500, 1600)), "ReturnValue", (3400, 1300))
    say4 = say(g, fill_in(LINES["fill"], c=ch), (3900, 1600), snd="combine")          # the very first word: what to do with it
    g.link(b7, "else", b8, "execute"); g.chain(b8, say4, clr)
    g.link(b8, "else", say3, "execute"); g.link(say3, "then", clr, "execute")
    g.chain(e, bl)
    g.link(bl, "else", foc, "execute")
    g.chain(foc, b1)


def f_move(bp):
    g = add_func(bp, "MovePlayer", inputs=[("DeltaX", "float"), ("DeltaY", "float")])
    e = g.entry()
    b0 = branch_on(g, *busy(g, (0, 200)), (300, 0))
    mk = lib_exec(g, KML, "MakeVector2D", {"X": (e, "DeltaX"), "Y": (e, "DeltaY")}, (400, 550))
    t = (op(g, "Add_Vector2DVector2D", (player_pos(g, (150, 400)), "ReturnValue"), (mk, "ReturnValue"), (650, 400)), "ReturnValue")
    ib = g.me("IsBlocked", (550, 0)); g.link(t[0], t[1], ib, "Pos")
    b1 = branch_on(g, ib, "Blocked", (800, 0))
    fn = find(g, "NpcPanel", t, (1050, 0)); b2 = branch_on(g, fn, "Hit", (1300, 0))
    fs = find(g, "StelePanel", t, (1300, 250)); b2b = branch_on(g, fs, "Hit", (1500, 250))
    hz = g.me("IsHazard", (1550, 0)); g.link(t[0], t[1], hz, "Pos")
    b3 = branch_on(g, hz, "Blocked", (1800, 0))
    hu = g.me("Hurt", (2050, -200), Msg="你差點墜了下去！")
    fp = find(g, "PushPanel", t, (2050, 100)); b4 = branch_on(g, fp, "Hit", (2300, 100))
    pu = lib_exec(g, None, "TryPush", {"Stone": (fp, "Found"), "DX": (e, "DeltaX"), "DY": (e, "DeltaY")}, (2550, 100))
    b5 = branch_on(g, pu, "Moved", (2800, 100))
    sp = set_pos(g, g.get("Player", (2900, -100)), "Player", t, (3100, 0))
    r0 = translate(g, "Shoved", None, (420, -150))          # whatever was pushed last is drawn in its cell again
    g.chain(e, b0)
    g.link(b0, "else", r0, "execute")
    g.chain(r0, ib, b1)
    g.link(b1, "else", fn, "execute"); g.chain(fn, b2); g.link(b2, "else", fs, "execute"); g.chain(fs, b2b); g.link(b2b, "else", hz, "execute")
    g.chain(hz, b3, hu, g.me("ForgetKeys", (2300, -200)))   # never keep walking into it
    g.link(b3, "else", fp, "execute"); px = g.me("Sfx", (2950, 100), Name="push")
    fw = find(g, "WordPanel", t, (2300, 500)); b6 = branch_on(g, fw, "Hit", (2550, 500))
    s1 = g.set("Shoved", (2850, 250)); g.link(fp, "Found", s1, "Shoved")
    s2 = g.set("Shoved", (3150, 600)); g.link(fw, "Found", s2, "Shoved")
    s3 = g.set("Shoved", (2850, 800)); g.link(g.get("Player", (2700, 900)), "Player", s3, "Shoved")
    gl = g.set("Glide", (3000, -150)); g.link(op(g, "Subtract_Vector2DVector2D", getv(g, "Glide", (2700, -250)), (mk, "ReturnValue"), (2850, -250)), "ReturnValue", gl, "Glide")
    g.chain(fp, b4, pu, b5, s1, px, gl, sp)
    pw = lib_exec(g, None, "TryPushWord", {"Tile": (fw, "Found"), "DX": (e, "DeltaX"), "DY": (e, "DeltaY")}, (2800, 500))
    b7 = branch_on(g, pw, "Moved", (3050, 500))
    g.link(b4, "else", fw, "execute"); g.chain(fw, b6, pw, b7, s2, px); g.link(b6, "else", s3, "execute"); g.chain(s3, gl)
    g.chain(sp, g.me("Sfx", (3250, 0), Name="step"), g.me("CheckDanger", (3400, 0)), g.me("UpdateRegion", (3650, 0)), g.me("UpdatePrompt", (3900, 0)))


def f_interact(bp):
    g = add_func(bp, "TryInteract")
    e = g.entry()
    bd = branch_on(g, g.get("bDialog", (0, 150)), "bDialog", (150, 0))
    adv = g.me("AdvanceDialog", (400, -200))
    b0 = branch_on(g, *busy(g, (200, 300), ("bLocked", "bBagOpen")), (450, 0))
    pp = (player_pos(g, (300, 600)), "ReturnValue")
    pr = g.me("UpdatePrompt", (6000, 0))
    g.chain(e, bd, adv)
    g.link(bd, "else", b0, "execute")
    # a selected word next to a monster is an attack, but only after the own cell and neighbours one can talk to:
    # otherwise a chasing monster would make it impossible to change a sentence or hand over a word
    bs = branch_on(g, op(g, "GreaterEqual_IntInt", getv(g, "SelectedIndex", (600, 250)), None, (750, 250), B=0), "ReturnValue", (750, 0))
    fm = find(g, "MonsterPanel", pp, (1000, -200), NEAR); bm = branch_on(g, fm, "Hit", (1250, -200))
    at = g.me("TryAttack", (1500, -300)); g.link(fm, "Found", at, "M")
    g.chain(bs, fm, bm, at)
    prev = [(b0, "else")]
    x = 1500
    # words under the player come first: neighbours are only considered when the own cell is empty
    for panel, rad in (("PickupPanel", HIT), ("SourcePanel", HIT), ("BlankPanel", HIT), ("NpcPanel", NEAR), ("attack", 0), ("PickupPanel", NEAR), ("SourcePanel", NEAR), ("StelePanel", NEAR)):
        if panel == "attack":
            for n, pin in prev:
                g.link(n, pin, bs, "execute")
            prev = [(bs, "else"), (bm, "else")]
            continue
        f = find(g, panel, pp, (x, 200), rad); b = branch_on(g, f, "Hit", (x + 250, 200))
        for n, pin in prev:
            g.link(n, pin, f, "execute")
        g.chain(f, b)
        if panel == "NpcPanel":
            n = g.me("TalkTo", (x + 500, 500)); g.link(f, "Found", n, "Who"); g.link(b, "then", n, "execute"); g.link(n, "then", pr, "execute")
        elif panel == "BlankPanel":
            ba = g.me("BlankActive", (x + 350, 600)); g.link(f, "Found", ba, "Cell")
            bq = branch_on(g, ba, "Active", (x + 550, 600))
            n = g.me("TryFillBlank", (x + 750, 700)); g.link(f, "Found", n, "Cell")
            g.chain(b, ba, bq, n, pr)
            blank_else = (bq, "else")
        elif panel == "StelePanel":
            g.chain(b, g.me("TrySave", (x + 500, 500)), pr)
        else:
            c, out = g.cast(TBT, (x + 250, 800)); g.link(f, "Found", c, "Object")
            gt = g.call(TB, "GetText", (x + 450, 800)); g.link(c, out, gt, "self")
            ad = g.me("AddToInventory", (x + 500, 1000)); g.link(gt, "ReturnValue", ad, "Item")
            ba = branch_on(g, ad, "Added", (x + 750, 1000))
            ts = g.call(KTL, "Conv_TextToString", (x + 650, 900)); g.link(gt, "ReturnValue", ts, "InText")
            ok = say(g, ["撿到「" if panel == "PickupPanel" else "採到「", (ts, "ReturnValue"), "」"], (x + 1300, 1000), snd="pick")
            full = feedback(g, "背包滿了，先合成或用掉一些字。", (x + 1000, 1400))
            if panel == "SourcePanel":
                en = g.me("HasEnough", (x + 350, 1000)); g.link(ts, "ReturnValue", en, "Ch")
                be = branch_on(g, en, "Enough", (x + 420, 1150))
                g.chain(b, en, be, say(g, ["背包裡已經有「", (ts, "ReturnValue"), "」了，用掉再來拿。"], (x + 1300, 1800)))
                g.link(be, "else", ad, "execute"); g.chain(ad, ba)
            else:
                g.chain(b, ad, ba)
            if panel == "PickupPanel":
                hd = set_vis(g, f, "Found", "Hidden", (x + 1000, 1000)); g.chain(ba, hd, ok, g.me("TeachCombine", (x + 1500, 1000)), pr)
            else:
                g.chain(ba, ok, g.me("TeachCombine", (x + 1500, 1000)), pr)
            g.link(ba, "else", full, "execute")
        prev = [(b, "else")]
        if panel == "BlankPanel":
            prev.append(blank_else)
        x += 500
    near = dist_le(g, (pos_of(g, g.get("Door", (x, 500)), "Door", (x + 150, 550)), "ReturnValue"), pp, HIT, (x + 550, 550))
    b = branch_on(g, near, "ReturnValue", (x, 200))
    for n, pin in prev:
        g.link(n, pin, b, "execute")
    s = g.set("AfterDialog", (x + 250, 200), AfterDialog=1)
    sd = g.me("StartDialog", (x + 500, 200), Who="", Face=-1); g.link(g.get("Epilogue", (x + 300, 350)), "Epilogue", sd, "Pages")
    g.chain(b, s, sd)
    g.link(b, "else", g.me("TouchLamp", (x + 250, 500)), "execute")


def f_init(bp):
    g = add_func(bp, "InitLevel")
    e = g.entry()
    s0 = g.set("Shoved", (100, -150)); g.link(g.get("Player", (0, -100)), "Player", s0, "Shoved")
    s1 = lib_exec(g, KAL, "Array_Resize", {"TargetArray": getv(g, "LampOn", (100, -300)), "Size": (lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "Lamps", (0, -300))}, (100, -250)), "ReturnValue")}, (250, -150))
    s = g.set("SelectedIndex", (200, 0), SelectedIndex=-1)
    sp = g.set("SavePos", (400, 0)); g.link(player_pos(g, (100, 200)), "ReturnValue", sp, "SavePos")
    ns = lib_exec(g, KAL, "Array_Resize", {"TargetArray": getv(g, "NpcState", (400, 200))}, (650, 0))
    g.link(*step_idx(g, (lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "StepKey", (300, 600))}, (450, 600)), "ReturnValue"), (500, 450)), ns, "Size")
    mm = lib_exec(g, KAL, "Array_Resize", {"TargetArray": getv(g, "MonsterMode", (650, 150)),
                  "Size": (lib_exec(g, PANEL, "GetChildrenCount", {"self": getv(g, "MonsterPanel", (650, 220))}, (780, 220)), "ReturnValue")}, (800, 0))
    g.chain(e, s0, s1, s, sp, ns, mm)
    prev, x = (mm, "then"), 1050
    for panel, mp in (("BlockPanel", "CellMap"), ("FillPanel", "CellMap"), ("HazardPanel", "HazardMap")):
        lp = foreach(g, (children(g, panel, (x - 100, 300)), "ReturnValue"), (x, 0))
        k = cell_key(g, (pos_of(g, lp, "Array Element", (x, 500)), "ReturnValue"), (x, 650))
        ma = lib_exec(g, BML, "Map_Add", {"TargetMap": getv(g, mp, (x + 100, 200)), "Key": k, "Value": (lp, "Array Element")}, (x + 300, 100))
        g.link(prev[0], prev[1], lp, "Exec"); g.link(lp, "LoopBody", ma, "execute")
        prev, x = (lp, "Completed"), x + 700
    ld = g.me("LoadSave", (x, 0)); g.link(prev[0], prev[1], ld, "execute")
    b = branch_on(g, ld, "Loaded", (x + 250, 0))
    pro = g.me("StartDialog", (x + 500, 150), Who="", Face=-1); g.link(g.get("Prologue", (x + 300, 300)), "Prologue", pro, "Pages")
    back = feedback(g, "你在碑前醒來。", (x + 500, -100))
    tail = [g.me("UpdateHearts", (x + 800, 0)), g.me("RefreshBag", (x + 1050, 0)), g.me("UpdateRegion", (x + 1300, 0)),
            g.me("UpdateCamera", (x + 1550, 0), Dt=0.0, Speed=0.0), g.me("UpdatePrompt", (x + 1800, 0)), g.call(WIDGET, "SetKeyboardFocus", (x + 2050, 0))]
    lb = foreach(g, (children(g, "BlankPanel", (x + 500, 600)), "ReturnValue"), (x + 750, 500))
    c, out = g.cast(TBT, (x + 800, 800)); g.link(lb, "Array Element", c, "Object")
    si = g.call(KSTR, "Conv_IntToString", (x + 900, 700)); g.link(lb, "Array Index", si, "InInt")
    fe = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "BlankMap", (x + 1200, 600)), "Key": cat(g, [(si, "ReturnValue"), ":", (text_str(g, c, out, (x + 900, 850)), "ReturnValue")], (x + 1100, 750))}, (x + 1500, 650))
    bf = branch_on(g, fe, "ReturnValue", (x + 1100, 500))
    be = g.me("OnBehave", (x + 1400, 500)); g.link(fe, "Value", be, "Index")
    ms = g.me("MarkStep", (x + 1700, 500)); g.link(*item(g, "EffKey", (fe, "Value"), (x + 1500, 900)), ms, "Key")
    g.link(lb, "LoopBody", bf, "execute"); g.chain(bf, be, ms)
    cw = branch_on(g, str_eq(g, item(g, "BlankSwap", (lb, "Array Index"), (x + 1700, 1000)), "1", (x + 2050, 1000)), "ReturnValue", (x + 1950, 500))
    cc = lib_exec(g, TB, "SetColorAndOpacity", {"self": (c, out)}, (x + 2200, 600), InColorAndOpacity=slate_color(INK_DONE))
    g.chain(ms, cw); g.link(cw, "else", cc, "execute")
    pm = A.play_music(g, (x + 200, -400))
    g.chain(ld, pm, b, back)
    g.link(b, "else", pro, "execute")
    g.link(back, "then", lb, "Exec"); g.link(pro, "then", lb, "Exec")
    ln = foreach(g, getv(g, "NpcState", (x + 700, 1300)), (x + 1000, 1200))       # finished quests
    ni = lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "NpcName", (x + 900, 1450))}, (x + 1050, 1450))
    nb = branch_on(g, and_(g, (op(g, "Less_IntInt", (ln, "Array Index"), (ni, "ReturnValue"), (x + 1200, 1450)), "ReturnValue"), (str_eq(g, (ln, "Array Element"), "1", (x + 1200, 1550)), "ReturnValue"), (x + 1400, 1500)), "ReturnValue", (x + 1300, 1200))
    ns_ = g.call(KSTR, "Conv_IntToString", (x + 1400, 1400)); g.link(ln, "Array Index", ns_, "InInt")
    nm = g.me("MarkStep", (x + 1600, 1200)); kk = cat(g, ["n", (ns_, "ReturnValue")], (x + 1450, 1350)); g.link(kk[0], kk[1], nm, "Key")
    zs = g.set("StuckTime", (x + 1300, 1050), StuckTime=0.0)
    g.link(lb, "Completed", ln, "Exec"); g.link(ln, "LoopBody", nb, "execute"); g.chain(nb, nm)
    g.link(ln, "Completed", zs, "execute"); md = g.me("ShowMoods", (x + 1550, 1050)); g.chain(zs, md); g.link(md, "then", tail[0], "execute")
    g.chain(*tail)


def f_tick(bp):
    g = add_func(bp, "LevelTick", inputs=[("Dt", "float")])
    e = g.entry()
    walk = g.me("StepHeld", (50, -200)); look = g.me("UpdateLook", (150, -200)); g.link(e, "Dt", look, "Dt")
    cam = g.me("UpdateCamera", (250, 0), Speed=9.0); g.link(e, "Dt", cam, "Dt")
    nodes, x = [], 550
    for var, widget, scale in (("Invul", None, 0), ("FlashTime", "Flash", 0.7), ("BannerTime", "Banner", 1.0)):
        sub = op(g, "Subtract_DoubleDouble", getv(g, var, (x - 200, 200)), (e, "Dt"), (x - 50, 200))
        mx = op(g, "FMax", (sub, "ReturnValue"), None, (x + 100, 200), B=0.0)
        s = g.set(var, (x + 150, 0)); g.link(mx, "ReturnValue", s, var); nodes.append(s)
        if widget:
            mu = op(g, "Multiply_DoubleDouble", getv(g, var, (x + 200, 350)), None, (x + 350, 350), B=scale)
            mn = op(g, "FMin", (mu, "ReturnValue"), None, (x + 500, 350), B=1.0)
            nodes.append(lib_exec(g, WIDGET, "SetRenderOpacity", {"self": getv(g, widget, (x + 350, 150)), "InOpacity": (mn, "ReturnValue")}, (x + 450, 0)))
        x += 700
    stop = or_(g, busy(g, (x, 200)), (g.call(GPS, "IsGamePaused", (x, 500)), "ReturnValue"), (x + 450, 300))
    b = branch_on(g, stop, "ReturnValue", (x + 200, 0))
    ad = op(g, "Add_DoubleDouble", getv(g, "MonsterAcc", (x + 400, 200)), (e, "Dt"), (x + 550, 200))
    st = g.set("MonsterAcc", (x + 500, 0)); g.link(ad, "ReturnValue", st, "MonsterAcc")
    b2 = branch_on(g, op(g, "GreaterEqual_DoubleDouble", getv(g, "MonsterAcc", (x + 700, 200)), getv(g, "MonsterInterval", (x + 700, 270)), (x + 850, 200)), "ReturnValue", (x + 750, 0))
    bp0 = branch_on(g, g.call(GPS, "IsGamePaused", (x - 300, 500)), "ReturnValue", (x - 200, -200))
    pt = g.set("PlayTime", (x, -200)); g.link(op(g, "Add_DoubleDouble", getv(g, "PlayTime", (x - 300, 300)), (e, "Dt"), (x - 150, 300)), "ReturnValue", pt, "PlayTime")
    su = g.set("StuckTime", (x + 200, -400)); g.link(op(g, "Add_DoubleDouble", getv(g, "StuckTime", (x, -500)), (e, "Dt"), (x + 100, -500)), "ReturnValue", su, "StuckTime")
    ua = g.me("UpdateAnswerButton", (x + 450, -400))
    g.chain(e, walk, look, cam, *nodes, bp0, b)
    g.link(bp0, "else", pt, "execute")
    g.chain(pt, su, ua, b)
    g.link(b, "else", st, "execute")
    g.chain(st, b2, g.set("MonsterAcc", (x + 1000, 0), MonsterAcc=0.0), g.me("StepMonsters", (x + 1250, 0)))


def f_keys(bp):
    if not L.add_function_override(bp, "OnKeyDown"):
        raise RuntimeError("OnKeyDown override failed")
    g = G(bp, "OnKeyDown")
    e, r = g.entry(), g.result()
    key = g.call(KIL, "GetKey", (150, 300)); g.link(e, "InKeyEvent", key, "Input")
    g.link(g.call(WBL, "Handled", (2000, 300)), "ReturnValue", r, "ReturnValue")
    mv = lambda x, y: dict(DeltaX=float(x), DeltaY=float(y))
    walk = [(("W", "Up"), mv(0, -80)), (("S", "Down"), mv(0, 80)), (("A", "Left"), mv(-80, 0)), (("D", "Right"), mv(80, 0))]
    rows = [(k, "PressDir", a) for k, a in walk]
    rows += [(("SpaceBar", "Enter"), "TryInteract", {}), (("B", "Tab"), "ToggleBag", {}),
            (("X",), "SplitSelected", {}), (("H",), "ShowHint", {}), (("T",), "ShowAnswer", {}), (("R",), "ResetStones", {}), (("P", "Escape"), "OpenPause", {})]
    for i, k in enumerate(["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight"]):
        rows.append(((k, "NumPad" + k), "OnSlotClicked", dict(Index=i)))
    lk = g.set("LastKeyTime", (200, -200)); g.link(g.call(KSL, "GetGameTimeInSeconds", (0, -100)), "ReturnValue", lk, "LastKeyTime")
    rp = g.call(KIL, "InputEvent_IsRepeat", (300, 150)); g.link(e, "InKeyEvent", rp, "Input")
    b0 = branch_on(g, rp, "ReturnValue", (600, -200))       # a held key counts once: walking on is done by StepHeld
    g.chain(e, lk, g.set("bExpectKeys", (400, -200), bExpectKeys=True), b0)
    g.link(b0, "then", r, "execute")

    def table(g, key, rows, prev, r):
        y = 0
        for names, fn, args in rows:
            b = branch_on(g, key_is(g, key, names, y), "ReturnValue", (900, y))
            n = g.me(fn, (1200, y), **args)
            g.link(prev[0], prev[1], b, "execute"); g.link(b, "then", n, "execute"); g.link(n, "then", r, "execute")
            prev, y = (b, "else"), y + 350
        g.link(prev[0], prev[1], r, "execute")
    table(g, key, rows, (b0, "else"), r)
    if not L.add_function_override(bp, "OnKeyUp"):
        raise RuntimeError("OnKeyUp override failed")
    g = G(bp, "OnKeyUp")
    e, r = g.entry(), g.result()
    key = g.call(KIL, "GetKey", (150, 300)); g.link(e, "InKeyEvent", key, "Input")
    g.link(g.call(WBL, "Handled", (2000, 300)), "ReturnValue", r, "ReturnValue")
    ex = g.set("bExpectKeys", (400, -200), bExpectKeys=False)
    g.chain(e, ex)
    table(g, key, [(k, "ReleaseDir", a) for k, a in walk], (ex, "then"), r)
    for name in ("OnMouseButtonDown", "OnMouseButtonDoubleClick"):      # the second of two quick clicks arrives as a double click
        if not L.add_function_override(bp, name):
            raise RuntimeError(name + " override failed")
        g = G(bp, name)
        e, r = g.entry(), g.result()
        foc = g.call(WIDGET, "SetKeyboardFocus", (300, 0))
        g.link(g.call(WBL, "Handled", (300, 250)), "ReturnValue", r, "ReturnValue")
        bt = g.call(KIL, "PointerEvent_GetEffectingButton", (300, 400)); g.link(e, "InMouseEvent" if name.endswith("Click") else "MouseEvent", bt, "Input")
        left = branch_on(g, key_is(g, bt, ("LeftMouseButton",), 450), "ReturnValue", (550, 0))
        g.chain(e, foc, left, g.me("ClickOn", (800, 0)), r); g.link(left, "else", r, "execute")


# ---------------------------------------------------------------- v5: changeable sentences, hints, stone reset, level flow
def state_idx(g, i, at):
    """Index inside NpcState: npcs first, then one entry per blank, then the play time."""
    n = lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "NpcName", at)}, (at[0] + 150, at[1]))
    return (op(g, "Add_IntInt", (n, "ReturnValue"), i, (at[0] + 350, at[1])), "ReturnValue")


def f_chase(bp):
    B.build_chase(bp, "ChaseSign")


def f_blank_active(bp):
    """A blank can be used while it shows the empty box, or always when its word is exchangeable."""
    g = add_func(bp, "BlankActive", inputs=[("Cell", W)], outputs=[("Active", "bool")])
    e, r = g.entry(), g.result()
    c, out = g.cast(TBT, (0, 250)); g.link(e, "Cell", c, "Object")
    ix = lib_exec(g, PANEL, "GetChildIndex", {"self": getv(g, "BlankPanel", (0, 400)), "Content": (e, "Cell")}, (150, 400))
    a = str_eq(g, (text_str(g, c, out, (200, 250)), "ReturnValue"), BLANK, (600, 250))
    b = str_eq(g, item(g, "BlankSwap", (ix, "ReturnValue"), (400, 400)), "1", (800, 400))
    g.link(or_(g, (a, "ReturnValue"), (b, "ReturnValue"), (1000, 300)), "ReturnValue", r, "Active")
    g.link(e, "then", r, "execute")


def f_finish(bp):
    """Main-game levels: open the next level in the level select and forget this level's own save."""
    g = add_func(bp, "FinishLevel")
    e = g.entry()
    b0 = branch_on(g, op(g, "Greater_IntInt", getv(g, "LevelNumber", (0, 200)), None, (150, 200), B=0), "ReturnValue", (250, 0))
    ex = g.call(GPS, "DoesSaveGameExist", (500, 0), SlotName="Progress", UserIndex=0)
    b = branch_on(g, ex, "ReturnValue", (750, 0))
    ld = g.call(GPS, "LoadGameFromSlot", (1000, -150), SlotName="Progress", UserIndex=0)
    mk = g.call(GPS, "CreateSaveGameObject", (1000, 200), SaveGameClass=PROG_C)
    un = lib_exec(g, C(PROG_C), "Unlock", {"self": getv(g, "Prog", (1500, 250)),
                  "Level": (op(g, "Add_IntInt", getv(g, "LevelNumber", (1400, 350)), None, (1550, 350), B=1), "ReturnValue")}, (1750, 0))
    for n, pin, y in ((ld, "then", -150), (mk, "else", 200)):
        c, out = g.cast(PROG_C, (1200, y + 130)); g.link(n, "ReturnValue", c, "Object")
        s = g.set("Prog", (1450, y)); g.link(c, out, s, "Prog")
        g.link(b, pin, n, "execute"); g.link(n, "then", s, "execute"); g.link(s, "then", un, "execute")
    wr = lib_exec(g, GPS, "SaveGameToSlot", {"SaveGameObject": getv(g, "Prog", (1900, 250))}, (2050, 0), SlotName="Progress", UserIndex=0)
    dl = lib_exec(g, GPS, "DeleteGameInSlot", {"SlotName": getv(g, "SaveSlot", (2200, 200))}, (2350, 0), UserIndex=0)
    g.chain(e, g.me("Sfx", (120, 0), Name="clear"), b0, ex, b)
    g.chain(un, wr, dl)


def f_step_monsters(bp):
    """MonsterMode: 0 own pattern, 1 chase, 2 flee, 3 still, 4 asleep (still and harmless)."""
    g = add_func(bp, "StepMonsters")
    e = g.entry()
    lp = foreach(g, (children(g, "MonsterPanel", (250, 250)), "ReturnValue"), (550, 0))
    i = (lp, "Array Index")
    b1 = branch_on(g, is_visible(g, lp, "Array Element", (750, 250)), "ReturnValue", (850, 0))
    mode = item(g, "MonsterMode", i, (700, 700))
    b2 = branch_on(g, op(g, "GreaterEqual_IntInt", mode, None, (1000, 700), B=3), "ReturnValue", (1100, 0))
    b3 = branch_on(g, op(g, "EqualEqual_IntInt", mode, None, (1000, 800), B=2), "ReturnValue", (1350, 0))
    away = g.set("ChaseSign", (1600, -400), ChaseSign=-1.0)
    dr = item(g, "MonsterDirs", i, (1000, 950))
    zero = op(g, "EqualEqual_Vector2DVector2D", dr, None, (1350, 950), B=(0.0, 0.0))
    hunt = or_(g, (zero, "ReturnValue"), (op(g, "EqualEqual_IntInt", mode, None, (1350, 800), B=1), "ReturnValue"), (1550, 900))
    b4 = branch_on(g, hunt, "ReturnValue", (1600, 0))
    near = g.set("ChaseSign", (1850, -200), ChaseSign=1.0)
    ch = g.me("ChaseStep", (2150, -300)); g.link(lp, "Array Element", ch, "M")
    t = op(g, "Add_Vector2DVector2D", (pos_of(g, lp, "Array Element", (1600, 500)), "ReturnValue"), dr, (2050, 500))
    ib = g.me("IsMonsterBlocked", (1900, 100)); g.link(t, "ReturnValue", ib, "Pos")
    b5 = branch_on(g, ib, "Blocked", (2150, 100))
    neg = op(g, "Multiply_Vector2DFloat", dr, None, (2200, 600), B=-1.0)
    turn = lib_exec(g, KAL, "Array_Set", {"TargetArray": getv(g, "MonsterDirs", (2250, 300)), "Index": i, "Item": (neg, "ReturnValue")}, (2450, 0), bSizeToFit=False)
    sp = set_pos(g, lp, "Array Element", (t, "ReturnValue"), (2750, 200))
    g.link(e, "then", lp, "Exec"); g.link(lp, "LoopBody", b1, "execute")
    g.chain(b1, b2)
    op0 = g.set("OldPos", (1200, -500)); g.link(pos_of(g, lp, "Array Element", (900, -600)), "ReturnValue", op0, "OldPos")
    same = op(g, "EqualEqual_Vector2DVector2D", (pos_of(g, lp, "Array Element", (2200, -600)), "ReturnValue"), getv(g, "OldPos", (2300, -500)), (2600, -550))
    idle = branch_on(g, and_(g, (same, "ReturnValue"), (op(g, "Not_PreBool", (zero, "ReturnValue"), None, (2500, -400)), "ReturnValue"), (2800, -500)), "ReturnValue", (2500, -300))
    g.link(b2, "else", op0, "execute"); g.link(op0, "then", b3, "execute"); g.chain(b3, away, ch)
    g.link(ch, "then", idle, "execute"); g.link(idle, "then", ib, "execute")
    g.link(b3, "else", b4, "execute"); g.chain(b4, near, ch)
    g.link(b4, "else", ib, "execute"); g.chain(ib, b5, turn)
    g.link(b5, "else", sp, "execute")
    g.link(lp, "Completed", g.me("CheckDanger", (850, -300)), "execute")


def f_hint(bp):
    """H: one plain sentence about the next step."""
    g = add_func(bp, "ShowHint")
    e = g.entry()
    b0 = branch_on(g, *busy(g, (0, 200)), (250, 0))
    fs = g.me("FindStep", (500, 0))
    b1 = branch_on(g, op(g, "GreaterEqual_IntInt", getv(g, "CurStep", (500, 200)), None, (650, 200), B=0), "ReturnValue", (750, 0))
    sd = g.me("StartDialog", (1250, 0), Who="提示", Face=-1); g.link(*item(g, "StepTip", getv(g, "CurStep", (850, 250)), (950, 250)), sd, "Pages")
    g.chain(e, b0)
    g.link(b0, "else", fs, "execute")
    g.chain(fs, b1, sd)
    g.link(b1, "else", feedback(g, "該做的都做完了，往目標走吧。", (1000, 300)), "execute")


def f_reset(bp):
    """All stones return to their first place, also the used ones; filled cells stay filled, so nothing can get stuck."""
    g = add_func(bp, "ResetStones")
    e = g.entry()
    b0 = branch_on(g, *busy(g, (0, 200)), (250, 0))
    lp = foreach(g, (children(g, "PushPanel", (300, 250)), "ReturnValue"), (550, 0))
    st = item(g, "StoneStart", (lp, "Array Index"), (650, 400))
    sp = set_pos(g, lp, "Array Element", st, (900, 0))
    vs = set_vis(g, lp, "Array Element", "HitTestInvisible", (1200, 0))
    b1 = branch_on(g, dist_le(g, st, (player_pos(g, (1000, 600)), "ReturnValue"), HIT, (1400, 450)), "ReturnValue", (1500, 0))
    mv = set_pos(g, g.get("Player", (1600, 250)), "Player", getv(g, "SavePos", (1600, 350)), (1800, 0))
    fb = feedback(g, "推動過的東西都已歸位。", (900, -300), snd="push")
    g.chain(e, b0)
    g.link(b0, "else", lp, "Exec"); g.link(lp, "LoopBody", sp, "execute")
    g.chain(sp, vs, b1, mv)
    lw = foreach(g, (children(g, "WordPanel", (300, 1050)), "ReturnValue"), (550, 800))
    ws = item(g, "WordStart", (lw, "Array Index"), (650, 1200))
    w1 = set_pos(g, lw, "Array Element", ws, (900, 800))
    w2 = set_vis(g, lw, "Array Element", "HitTestInvisible", (1200, 800))
    w3 = lib_exec(g, TB, "SetText", {"self": tile_text(g, (lw, "Array Element"), (700, 1500)), "InText": s2t(g, item(g, "WordChars", (lw, "Array Index"), (900, 1350)), (1250, 1350))}, (1450, 800))
    b2 = branch_on(g, dist_le(g, ws, (player_pos(g, (1000, 1650)), "ReturnValue"), HIT, (1400, 1500)), "ReturnValue", (1700, 800))
    m2 = set_pos(g, g.get("Player", (1800, 1050)), "Player", getv(g, "SavePos", (1800, 1150)), (2000, 800))
    g.link(lp, "Completed", lw, "Exec"); g.link(lw, "LoopBody", w1, "execute")
    g.chain(w1, w2, w3, b2, m2)
    g.link(lw, "Completed", fb, "execute")
    g.chain(fb, g.me("UpdatePrompt", (1200, -300)))


# ---------------------------------------------------------------- v6: word tiles that are pushed together
def f_commit(bp):
    """Blank BlankIdx now shows the answer of effect EffNew: remember it and change the world."""
    g = add_func(bp, "CommitBlank")
    e = g.entry()
    st = lib_exec(g, KAL, "Array_Set", {"TargetArray": getv(g, "NpcState", (100, 200)), "Index": state_idx(g, getv(g, "BlankIdx", (-200, 400)), (-100, 300)),
                                        "Item": item(g, "EffSolves", getv(g, "EffNew", (-200, 550)), (0, 550))}, (350, 0), bSizeToFit=True)
    od = g.me("OnBlankSolved", (650, 0)); g.link(g.get("EffNew", (500, 150)), "EffNew", od, "Index")
    be = g.me("OnBehave", (900, 0)); g.link(g.get("EffNew", (750, 150)), "EffNew", be, "Index")
    ms = g.me("MarkStep", (1150, 0)); g.link(*item(g, "EffKey", getv(g, "EffNew", (900, 250)), (1000, 250)), ms, "Key")
    g.chain(e, g.me("Sfx", (150, 0), Name="fill"), st, od, be, ms, g.me("ShowMoods", (1400, 0)))


def tile_text(g, src, at):
    """The TextBlock inside a tile (Border > TextBlock). Returns (node, pin)."""
    c, out = g.cast(P, at); g.link(src[0], src[1], c, "Object")
    ch = g.call(PANEL, "GetChildAt", (at[0] + 200, at[1]), Index=0); g.link(c, out, ch, "self")
    c2, out2 = g.cast(TBT, (at[0] + 400, at[1])); g.link(ch, "ReturnValue", c2, "Object")
    return (c2, out2)


def f_push_word(bp):
    g = add_func(bp, "TryPushWord", inputs=[("Tile", W), ("DX", "float"), ("DY", "float")], outputs=[("Moved", "bool")])
    e, r = g.entry(), g.result()
    s0 = g.set("TmpMoved", (250, 0), TmpMoved=False)
    s1 = g.set("WordA", (500, 0)); tt = tile_text(g, (e, "Tile"), (0, 700)); g.link(text_str(g, tt[0], tt[1], (650, 700)), "ReturnValue", s1, "WordA")
    mk = lib_exec(g, KML, "MakeVector2D", {"X": (e, "DX"), "Y": (e, "DY")}, (0, 400))
    t = (op(g, "Add_Vector2DVector2D", (pos_of(g, e, "Tile", (0, 550)), "ReturnValue"), (mk, "ReturnValue"), (450, 450)), "ReturnValue")
    yes = g.set("TmpMoved", (6500, -400), TmpMoved=True)
    g.chain(e, s0, s1)
    prev, x = (s1, "then"), 800
    # another tile: combine
    f = find(g, "WordPanel", t, (x, 0)); b = branch_on(g, f, "Hit", (x + 250, 0))
    g.link(prev[0], prev[1], f, "execute"); g.chain(f, b)
    ot = tile_text(g, (f, "Found"), (x, 900))
    sb = g.set("WordB", (x + 500, -600)); g.link(text_str(g, ot[0], ot[1], (x + 650, 900)), "ReturnValue", sb, "WordB")
    mf = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "RecipeMap", (x + 700, -350)), "Key": cat(g, [getv(g, "WordA", (x + 400, -250)), "+", getv(g, "WordB", (x + 400, -200))], (x + 550, -250))}, (x + 950, -300))
    b2 = branch_on(g, mf, "ReturnValue", (x + 800, -600))
    sc = g.set("TmpStr", (x + 1100, -700)); g.link(mf, "Value", sc, "TmpStr")
    new = getv(g, "TmpStr", (x + 1200, -450))
    st = lib_exec(g, TB, "SetText", {"self": ot, "InText": s2t(g, new, (x + 1250, -500))}, (x + 1400, -700))
    hd = set_vis(g, e, "Tile", "Hidden", (x + 1650, -700))
    kn = lib_exec(g, KAL, "Array_Contains", {"TargetArray": getv(g, "Words", (x + 1700, -400)), "ItemToFind": new}, (x + 1850, -400))
    b3 = branch_on(g, kn, "ReturnValue", (x + 1900, -700))
    ad = lib_exec(g, KAL, "Array_Add", {"TargetArray": getv(g, "Words", (x + 2000, -300)), "NewItem": new}, (x + 2150, -500))
    ok = say(g, ["兩個字撞在一起，成了「", new, "」"], (x + 2700, -700), snd="combine")
    no = say(g, ["「", getv(g, "WordA", (x + 700, -1100)), "」和「", getv(g, "WordB", (x + 700, -1050)), "」合不起來。"], (x + 1700, -1200), snd="fail")
    g.chain(b, sb, b2, sc, st, hd, b3, ok, yes)
    g.link(b3, "else", ad, "execute"); g.link(ad, "then", ok, "execute")
    g.link(b2, "else", no, "execute"); g.link(no, "then", r, "execute")
    prev, x = (b, "else"), x + 500
    # a blank: only the heavy kind takes tiles
    f = find(g, "BlankPanel", t, (x, 0)); b = branch_on(g, f, "Hit", (x + 250, 0))
    g.link(prev[0], prev[1], f, "execute"); g.chain(f, b)
    c, out = g.cast(TBT, (x + 100, 1300)); g.link(f, "Found", c, "Object")
    ix = lib_exec(g, PANEL, "GetChildIndex", {"self": getv(g, "BlankPanel", (x, 1450)), "Content": (f, "Found")}, (x + 150, 1450))
    si = g.set("BlankIdx", (x + 500, 400)); g.link(ix, "ReturnValue", si, "BlankIdx")
    cond = and_(g, (str_eq(g, item(g, "BlankPush", getv(g, "BlankIdx", (x + 400, 1600)), (x + 500, 1600)), "1", (x + 850, 1600)), "ReturnValue"),
                (str_eq(g, (text_str(g, c, out, (x + 350, 1300)), "ReturnValue"), BLANK, (x + 850, 1300)), "ReturnValue"), (x + 1050, 1450))
    b2 = branch_on(g, cond, "ReturnValue", (x + 750, 400))
    ks = g.call(KSTR, "Conv_IntToString", (x + 900, 800)); g.link(g.get("BlankIdx", (x + 800, 800)), "BlankIdx", ks, "InInt")
    mf = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "BlankMap", (x + 1000, 700)), "Key": cat(g, [(ks, "ReturnValue"), ":", getv(g, "WordA", (x + 900, 900))], (x + 1050, 850))}, (x + 1450, 750))
    b3 = branch_on(g, mf, "ReturnValue", (x + 1000, 400))
    en = g.set("EffNew", (x + 1250, 400)); g.link(mf, "Value", en, "EffNew")
    st = lib_exec(g, TB, "SetText", {"self": (c, out), "InText": s2t(g, getv(g, "WordA", (x + 1350, 600)), (x + 1450, 600))}, (x + 1650, 400))
    cl = lib_exec(g, TB, "SetColorAndOpacity", {"self": (c, out)}, (x + 1900, 400), InColorAndOpacity=slate_color(INK_DONE))
    hd = set_vis(g, e, "Tile", "Hidden", (x + 2150, 400))
    no = say(g, ["「", getv(g, "WordA", (x + 1100, 1100)), "」放進這裡似乎不太對。"], (x + 1700, 1000), snd="fail")
    g.chain(b, si, b2, b3, en, st, cl, hd, g.me("CommitBlank", (x + 2400, 400)), yes)
    g.link(b3, "else", no, "execute"); g.link(no, "then", r, "execute"); g.link(b2, "else", r, "execute")
    prev, x = (b, "else"), x + 500
    for fn in ("IsBlocked", "IsHazard"):
        n = g.me(fn, (x, 0)); g.link(t[0], t[1], n, "Pos"); b = branch_on(g, n, "Blocked", (x + 250, 0))
        g.link(prev[0], prev[1], n, "execute"); g.chain(n, b); g.link(b, "then", r, "execute")
        prev, x = (b, "else"), x + 500
    for panel in ("PushPanel", "MonsterPanel", "PickupPanel", "SourcePanel", "NpcPanel", "StelePanel"):
        f = find(g, panel, t, (x, 0)); b = branch_on(g, f, "Hit", (x + 250, 0))
        g.link(prev[0], prev[1], f, "execute"); g.chain(f, b); g.link(b, "then", r, "execute")
        prev, x = (b, "else"), x + 500
    sp = set_pos(g, e, "Tile", t, (x, 0))
    g.link(prev[0], prev[1], sp, "execute"); g.link(sp, "then", yes, "execute")
    g.link(yes, "then", r, "execute")
    g.link(g.get("TmpMoved", (6500, -250)), "TmpMoved", r, "Moved")


# ---------------------------------------------------------------- v7: steps, plain hints, timed answers, pick-up limit, moods
def step_idx(g, j, at):
    """Index of step j inside NpcState: npcs, blanks, play time, steps."""
    a = state_idx(g, getv(g, "BlankCount", (at[0] - 200, at[1])), at)
    b = op(g, "Add_IntInt", a, None, (at[0] + 500, at[1]), B=1)
    return (op(g, "Add_IntInt", (b, "ReturnValue"), j, (at[0] + 650, at[1])), "ReturnValue")


def set_state(g, idx, val, at):
    n = lib_exec(g, KAL, "Array_Set", {"TargetArray": getv(g, "NpcState", (at[0] - 150, at[1] + 150)), "Index": idx}, at, bSizeToFit=True)
    return g.defaults(n, {"Item": val})


def f_mark_step(bp):
    """Something was achieved: the first open step with this key is done. Later steps of the same sentence are open again."""
    g = add_func(bp, "MarkStep", inputs=[("Key", "string")])
    e = g.entry()
    s0 = g.set("StepA", (250, 0), StepA=-1)
    lp = foreach(g, getv(g, "StepKey", (250, 250)), (500, 0)); j = (lp, "Array Index")
    b1 = branch_on(g, op(g, "EqualEqual_StrStr", (lp, "Array Element"), (e, "Key"), (600, 250), KSTR), "ReturnValue", (800, 0))
    b2 = branch_on(g, str_eq(g, item(g, "NpcState", step_idx(g, j, (300, 500)), (1150, 500)), "1", (1500, 500)), "ReturnValue", (1050, 0))
    b3 = branch_on(g, op(g, "Less_IntInt", getv(g, "StepA", (1100, 200)), None, (1250, 200), B=0), "ReturnValue", (1300, -200))
    s1 = g.set("StepA", (1550, -200)); g.link(j[0], j[1], s1, "StepA")
    s2 = g.set("StepA", (1300, 100)); g.link(j[0], j[1], s2, "StepA")
    st = set_state(g, step_idx(g, j, (900, 700)), "1", (1650, 100))
    z = g.set("StuckTime", (1950, 100), StuckTime=0.0)
    g.chain(e, s0); g.link(s0, "then", lp, "Exec"); g.link(lp, "LoopBody", b1, "execute")
    g.chain(b1, b2, b3, s1); g.link(b2, "else", s2, "execute"); g.chain(s2, st, z); g.link(z, "then", lp, "Break")
    b4 = branch_on(g, op(g, "GreaterEqual_IntInt", getv(g, "StepA", (700, 1000)), None, (850, 1000), B=0), "ReturnValue", (900, 900))
    pf = g.call(KSTR, "GetSubstring", (900, 1150), StartIndex=0, Length=2); g.link(e, "Key", pf, "SourceString")
    s3 = g.set("StepPrefix", (1150, 900)); g.link(pf, "ReturnValue", s3, "StepPrefix")
    l2 = foreach(g, getv(g, "StepKey", (1150, 1100)), (1450, 900)); k = (l2, "Array Index")
    sw = g.call(KSTR, "StartsWith", (1550, 1150)); g.link(l2, "Array Element", sw, "SourceString"); g.link(g.get("StepPrefix", (1400, 1250)), "StepPrefix", sw, "InPrefix")
    b5 = branch_on(g, and_(g, (op(g, "Greater_IntInt", k, getv(g, "StepA", (1500, 1350)), (1650, 1350)), "ReturnValue"), (sw, "ReturnValue"), (1800, 1200)), "ReturnValue", (1800, 900))
    un = set_state(g, step_idx(g, k, (1500, 1500)), "0", (2250, 900))
    g.link(lp, "Completed", b4, "execute"); g.chain(b4, s3); g.link(s3, "then", l2, "Exec"); g.link(l2, "LoopBody", b5, "execute"); g.chain(b5, un)


def f_find_step(bp):
    """CurStep = first step that is not done, -1 when everything is."""
    g = add_func(bp, "FindStep")
    e = g.entry()
    s0 = g.set("CurStep", (250, 0), CurStep=-1)
    lp = foreach(g, getv(g, "StepKey", (250, 250)), (500, 0)); j = (lp, "Array Index")
    b = branch_on(g, str_eq(g, item(g, "NpcState", step_idx(g, j, (300, 450)), (1150, 450)), "1", (1500, 450)), "ReturnValue", (850, 0))
    s1 = g.set("CurStep", (1150, 0)); g.link(j[0], j[1], s1, "CurStep")
    g.chain(e, s0); g.link(s0, "then", lp, "Exec"); g.link(lp, "LoopBody", b, "execute"); g.link(b, "else", s1, "execute"); g.link(s1, "then", lp, "Break")


def f_answer(bp):
    """T: the full answer of the current step, once the player has been on it for AnswerWait seconds."""
    g = add_func(bp, "ShowAnswer")
    e = g.entry()
    b0 = branch_on(g, *busy(g, (0, 200)), (250, 0))
    foc = g.call(WIDGET, "SetKeyboardFocus", (450, 0))
    fs = g.me("FindStep", (650, 0))
    b1 = branch_on(g, op(g, "GreaterEqual_IntInt", getv(g, "CurStep", (650, 200)), None, (800, 200), B=0), "ReturnValue", (900, 0))
    b2 = branch_on(g, op(g, "GreaterEqual_DoubleDouble", getv(g, "StuckTime", (900, 250)), getv(g, "AnswerWait", (900, 320)), (1050, 250)), "ReturnValue", (1200, 0))
    sd = g.me("StartDialog", (1700, 0), Who="解答", Face=-1); g.link(*item(g, "StepAnswer", getv(g, "CurStep", (1300, 250)), (1400, 250)), sd, "Pages")
    g.chain(e, b0); g.link(b0, "else", foc, "execute"); g.chain(foc, fs, b1, b2, sd)
    g.link(b1, "else", feedback(g, "該做的都做完了，往目標走吧。", (1200, 500)), "execute")
    g.link(b2, "else", feedback(g, "再想一下，同一題卡住兩分鐘後就能看解答。", (1450, 500)), "execute")


def f_answer_button(bp):
    """Small dim countdown that turns into a bright button."""
    g = add_func(bp, "UpdateAnswerButton")
    e = g.entry()
    b = branch_on(g, op(g, "GreaterEqual_DoubleDouble", getv(g, "StuckTime", (0, 250)), getv(g, "AnswerWait", (0, 320)), (150, 250)), "ReturnValue", (300, 0))
    left = op(g, "Subtract_DoubleDouble", getv(g, "AnswerWait", (200, 500)), getv(g, "StuckTime", (200, 570)), (350, 500))
    sec = g.call(KML, "FCeil", (500, 500)); g.link(left, "ReturnValue", sec, "A")
    parts = []
    for i, fn in enumerate(("Divide_IntInt", "Percent_IntInt")):
        q = op(g, fn, (sec, "ReturnValue"), None, (650, 500 + 100 * i), B=60)
        s = g.call(KSTR, "Conv_IntToString", (800, 500 + 100 * i)); g.link(q, "ReturnValue", s, "InInt")
        parts.append((s, "ReturnValue"))
    pad = lib_exec(g, KSTR, "LeftPad", {"SourceString": parts[1]}, (950, 600), ChCount=2)
    zero = g.call(KSTR, "Replace", (1050, 600), From=" ", To="0"); g.link(pad, "ReturnValue", zero, "SourceString")
    txt = s2t(g, cat(g, ["T 解答 ", parts[0], ":", (zero, "ReturnValue")], (1150, 500)), (1700, 500))
    t1 = lib_exec(g, TB, "SetText", {"self": getv(g, "AnswerText", (400, -150))}, (650, -200), InText="T 看解答")
    c1 = lib_exec(g, BTN, "SetBackgroundColor", {"self": getv(g, "AnswerButton", (700, -100))}, (950, -200), InBackgroundColor=(0.75, 0.45, 0.06, 1.0))
    k1 = lib_exec(g, TB, "SetColorAndOpacity", {"self": getv(g, "AnswerText", (1000, -100))}, (1250, -200), InColorAndOpacity=slate_color((0.01, 0.008, 0.005, 1)))
    t2 = lib_exec(g, TB, "SetText", {"self": getv(g, "AnswerText", (400, 150)), "InText": txt}, (650, 100))
    c2 = lib_exec(g, BTN, "SetBackgroundColor", {"self": getv(g, "AnswerButton", (700, 200))}, (950, 100), InBackgroundColor=(0.015, 0.014, 0.013, 1.0))
    k2 = lib_exec(g, TB, "SetColorAndOpacity", {"self": getv(g, "AnswerText", (1000, 200))}, (1250, 100), InColorAndOpacity=slate_color((0.16, 0.14, 0.11, 1)))
    rb = branch_on(g, g.get("bAnswerReady", (1400, -100)), "bAnswerReady", (1500, -200))
    rs = g.set("bAnswerReady", (1750, -200), bAnswerReady=True)
    g.chain(e, b, t1, c1, k1, rb); g.link(rb, "else", rs, "execute"); g.chain(rs, g.me("Sfx", (2000, -200), Name="ready"))
    g.link(b, "else", t2, "execute"); g.chain(t2, c2, k2, g.set("bAnswerReady", (1500, 100), bAnswerReady=False))


def f_count(bp):
    """How many slots of the backpack hold Ch."""
    g = add_func(bp, "CountWord", inputs=[("Ch", "string")], outputs=[("N", "int")])
    e, r = g.entry(), g.result()
    s0 = g.set("Count", (250, 0), Count=0)
    lp = foreach(g, getv(g, "Slots", (250, 250)), (500, 0))
    b = branch_on(g, op(g, "EqualEqual_StrStr", (text_str(g, lp, "Array Element", (500, 300)), "ReturnValue"), (e, "Ch"), (900, 250), KSTR), "ReturnValue", (850, 0))
    s1 = g.set("Count", (1150, 0)); g.link(op(g, "Add_IntInt", getv(g, "Count", (900, 400)), None, (1050, 400), B=1), "ReturnValue", s1, "Count")
    g.chain(e, s0); g.link(s0, "then", lp, "Exec"); g.link(lp, "LoopBody", b, "execute"); g.chain(b, s1)
    g.link(lp, "Completed", r, "execute"); g.link(g.get("Count", (1000, -150)), "Count", r, "N")


def f_enough(bp):
    """An endless source gives a word only while fewer than SourceCap copies are carried, whole or as its two parts."""
    g = add_func(bp, "HasEnough", inputs=[("Ch", "string")], outputs=[("Enough", "bool")])
    e, r = g.entry(), g.result()
    c0 = g.me("CountWord", (250, 0)); g.link(e, "Ch", c0, "Ch")
    s0 = g.set("CountA", (500, 0)); g.link(c0, "N", s0, "CountA")
    f = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "SplitMap", (400, 300)), "Key": (e, "Ch")}, (600, 300))
    b = branch_on(g, f, "ReturnValue", (750, 0))
    sp = lib_exec(g, KSTR, "Split", {"SourceString": (f, "Value")}, (850, 300), InStr="+")
    c1 = g.me("CountWord", (1050, 0)); g.link(sp, "LeftS", c1, "Ch")
    s1 = g.set("StepA", (1300, 0)); g.link(c1, "N", s1, "StepA")
    c2 = g.me("CountWord", (1550, 0)); g.link(sp, "RightS", c2, "Ch")
    twin = op(g, "EqualEqual_StrStr", (sp, "LeftS"), (sp, "RightS"), (1400, 400), KSTR)
    half = op(g, "Divide_IntInt", (c2, "N"), None, (1600, 400), B=2)
    low = op(g, "Min", getv(g, "StepA", (1500, 550)), (c2, "N"), (1700, 550))
    pair = g.call(KML, "SelectInt", (1850, 450)); g.link(half, "ReturnValue", pair, "A"); g.link(low, "ReturnValue", pair, "B"); g.link(twin, "ReturnValue", pair, "bPickA")
    s2 = g.set("CountA", (2000, 0)); g.link(op(g, "Add_IntInt", getv(g, "CountA", (1850, 200)), (pair, "ReturnValue"), (1950, 250)), "ReturnValue", s2, "CountA")
    cap = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "SourceCap", (2000, 400)), "Key": (e, "Ch")}, (2200, 400))
    lim = op(g, "Max", (cap, "Value"), None, (2400, 400), B=1)
    g.link(op(g, "GreaterEqual_IntInt", getv(g, "CountA", (2300, 200)), (lim, "ReturnValue"), (2550, 250)), "ReturnValue", r, "Enough")
    g.chain(e, c0, s0, b, c1, s1, c2, s2, r)
    g.link(b, "else", r, "execute")


def f_moods(bp):
    """Sleeping monsters are faint, so nobody mistakes them for stuck ones."""
    g = add_func(bp, "ShowMoods")
    e = g.entry()
    lp = foreach(g, (children(g, "MonsterPanel", (0, 250)), "ReturnValue"), (300, 0))
    zz = op(g, "EqualEqual_IntInt", item(g, "MonsterMode", (lp, "Array Index"), (350, 350)), None, (700, 350), B=4)
    sel = g.call(KML, "SelectFloat", (900, 350), A=0.3, B=1.0); g.link(zz, "ReturnValue", sel, "bPickA")
    ro = lib_exec(g, WIDGET, "SetRenderOpacity", {"self": (lp, "Array Element"), "InOpacity": (sel, "ReturnValue")}, (700, 0))
    ch = g.call(PANEL, "GetAllChildren", (700, 600)); g.link(g.get("MoodPanel", (550, 600)), "MoodPanel", ch, "self")
    ge = g.call(KAL, "Array_Get", (900, 600)); g.link(ch, "ReturnValue", ge, "TargetArray"); g.link(lp, "Array Index", ge, "Index")
    ps = set_pos(g, ge, "Item", (op(g, "Add_Vector2DVector2D", (pos_of(g, lp, "Array Element", (900, 800)), "ReturnValue"), None, (1300, 750), B=(44.0, -14.0)), "ReturnValue"), (1100, 0))
    b = branch_on(g, zz, "ReturnValue", (1400, 0))
    g.link(e, "then", lp, "Exec"); g.link(lp, "LoopBody", ro, "execute")
    g.chain(ro, ps, b, set_vis(g, ge, "Item", "HitTestInvisible", (1650, -100)))
    g.link(b, "else", set_vis(g, ge, "Item", "Hidden", (1650, 100)), "execute")


# ---------------------------------------------------------------- v10: smooth walking, a player one can see, lamps, the word in hand
FEEL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "feel.json"), encoding="utf-8"))      # designed by Gemini (T017)


def translate(g, var, src, at):
    """Draw widget variable `var` at an offset from its cell (None = exactly in its cell)."""
    n = g.call(WIDGET, "SetRenderTranslation", at)
    g.link(g.get(var, (at[0] - 150, at[1] + 120)), var, n, "self")
    if src:
        g.link(src[0], src[1], n, "Translation")
    else:
        g.defaults(n, {"Translation": (0.0, 0.0)})
    return n


def now(g, at):
    return (g.call(KSL, "GetGameTimeInSeconds", at), "ReturnValue")


def since(g, var, at):
    return (op(g, "Subtract_DoubleDouble", now(g, at), getv(g, var, (at[0], at[1] + 80)), (at[0] + 200, at[1])), "ReturnValue")


def f_forget(bp):
    g = add_func(bp, "ForgetKeys")
    g.chain(g.entry(), lib_exec(g, KAL, "Array_Clear", {"TargetArray": getv(g, "HeldDirs", (0, 150))}, (250, 0)), g.set("bQueued", (500, 0), bQueued=False))


def f_walk(bp):
    """StepHeld: one step when the last one is over. A tap made too early waits in Queue instead of getting lost."""
    g = add_func(bp, "StepHeld")
    e = g.entry()
    # a held key repeats at least once a second; silence means that its key-up went to another window
    lost = and_(g, getv(g, "bExpectKeys", (0, 300)), (op(g, "Greater_DoubleDouble", since(g, "LastKeyTime", (0, 400)), None, (350, 400), B=1.3), "ReturnValue"), (500, 300))
    b0 = branch_on(g, lost, "ReturnValue", (200, 0))
    b1 = branch_on(g, *busy(g, (400, 600)), (600, 0))
    turn = and_(g, getv(g, "bQueued", (700, 550)), getv(g, "bBumped", (700, 620)), (900, 550))        # after bumping into a wall a new key need not wait
    b2 = branch_on(g, or_(g, (op(g, "GreaterEqual_DoubleDouble", since(g, "LastMoveTime", (700, 300)), getv(g, "MoveDelay", (900, 420)), (1050, 300)), "ReturnValue"), (turn, "ReturnValue"), (1100, 400)), "ReturnValue", (850, 0))
    b3 = branch_on(g, *getv(g, "bQueued", (1050, 150)), (1100, 0))
    held = lambda at: (lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "HeldDirs", at)}, (at[0] + 150, at[1])), "ReturnValue")
    last = lib_exec(g, KAL, "Array_LastIndex", {"TargetArray": getv(g, "HeldDirs", (1300, 700))}, (1450, 700))
    go_on = and_(g, (op(g, "Greater_IntInt", held((1100, 400)), None, (1400, 400), B=0), "ReturnValue"),
                 (op(g, "GreaterEqual_DoubleDouble", since(g, "PressTime", (1100, 500)), getv(g, "FirstRepeat", (1300, 600)), (1450, 500)), "ReturnValue"), (1600, 400))
    b4 = branch_on(g, go_on, "ReturnValue", (1350, 200))
    s1 = g.set("StepDir", (1600, -100)); g.link(g.get("Queue", (1450, -50)), "Queue", s1, "StepDir")
    s2 = g.set("StepDir", (1600, 200)); g.link(*item(g, "HeldDirs", (last, "ReturnValue"), (1600, 700)), s2, "StepDir")
    q = g.set("bQueued", (1900, 0), bQueued=False)
    lm = g.set("LastMoveTime", (2150, 0)); g.link(op(g, "FMax", (op(g, "Add_DoubleDouble", getv(g, "LastMoveTime", (1700, 350)), getv(g, "MoveDelay", (1700, 420)), (1850, 350)), "ReturnValue"),
           (op(g, "Subtract_DoubleDouble", now(g, (1700, 500)), None, (1850, 500), B=0.02), "ReturnValue"), (2000, 350)), "ReturnValue", lm, "LastMoveTime")      # an even pace at any frame rate
    sf = g.set("StepFrom", (2400, 0)); g.link(player_pos(g, (2250, 200)), "ReturnValue", sf, "StepFrom")

    def walk(src, at):
        k = g.call(KML, "BreakVector2D", (at[0] - 200, at[1] + 200)); g.link(src[0], src[1], k, "InVec")
        return lib_exec(g, None, "MovePlayer", {"DeltaX": (k, "X"), "DeltaY": (k, "Y")}, at)
    m1 = walk(getv(g, "StepDir", (2350, 350)), (2650, 0))
    # against a wall with a second key held: slide along the wall
    bu = g.set("bBumped", (2800, -150)); g.link(op(g, "EqualEqual_Vector2DVector2D", (player_pos(g, (2700, 400)), "ReturnValue"), getv(g, "StepFrom", (2700, 550)), (2900, 450)), "ReturnValue", bu, "bBumped")
    stuck = and_(g, getv(g, "bBumped", (2950, 400)),
                 (op(g, "Greater_IntInt", held((2700, 650)), None, (3000, 650), B=1), "ReturnValue"), (3150, 500))
    b5 = branch_on(g, stuck, "ReturnValue", (2950, 0))
    first = g.call(KAL, "Array_Get", (3000, 800), Index=0); g.link(g.get("HeldDirs", (2850, 800)), "HeldDirs", first, "TargetArray")
    m2 = walk((first, "Item"), (3300, 0))
    g.chain(e, b0, g.me("ForgetKeys", (400, -200)))
    g.link(b0, "else", b1, "execute"); g.link(b1, "then", g.set("bQueued", (850, -200), bQueued=False), "execute")
    g.link(b1, "else", b2, "execute"); g.chain(b2, b3, s1, q, lm, sf, m1, bu, b5, m2)
    g.link(b3, "else", b4, "execute"); g.chain(b4, s2, q)


def f_press(bp):
    for name in ("ReleaseDir", "PressDir"):
        g = add_func(bp, name, inputs=[("DeltaX", "float"), ("DeltaY", "float")])
        e = g.entry()
        mk = lib_exec(g, KML, "MakeVector2D", {"X": (e, "DeltaX"), "Y": (e, "DeltaY")}, (100, 250))
        rm = lib_exec(g, KAL, "Array_RemoveItem", {"TargetArray": getv(g, "HeldDirs", (150, 150)), "Item": (mk, "ReturnValue")}, (300, 0))
        g.chain(e, rm)
        if name == "PressDir":
            ad = lib_exec(g, KAL, "Array_Add", {"TargetArray": getv(g, "HeldDirs", (450, 150)), "NewItem": (mk, "ReturnValue")}, (600, 0))
            qu = g.set("Queue", (850, 0)); g.link(mk, "ReturnValue", qu, "Queue")
            pt = g.set("PressTime", (1300, 0)); g.link(*now(g, (1150, 200)), pt, "PressTime")
            g.chain(rm, ad, qu, g.set("bQueued", (1100, 0), bQueued=True), pt, g.me("StepHeld", (1550, 0)))


def f_click(bp):
    """A click anywhere turns the page while somebody talks; otherwise it does nothing."""
    g = add_func(bp, "ClickOn")
    g.chain(g.entry(), branch_on(g, *getv(g, "bDialog", (0, 150)), (250, 0)), g.me("AdvanceDialog", (500, 0)))


def f_look(bp):
    """Everything that is only drawn: sliding steps, the mark above the player, lamps, the word in hand."""
    F = FEEL
    g = add_func(bp, "UpdateLook", inputs=[("Dt", "float")])
    e = g.entry()
    gi = g.call(KML, "Vector2DInterpTo_Constant", (100, 200), Target=(0.0, 0.0))
    for pin, src in (("Current", getv(g, "Glide", (0, 200))), ("DeltaTime", (e, "Dt")), ("InterpSpeed", getv(g, "GlideSpeed", (0, 350)))):
        g.link(src[0], src[1], gi, pin)
    s = g.set("Glide", (300, 0)); g.link(gi, "ReturnValue", s, "Glide")
    gd = getv(g, "Glide", (400, 300))
    pp = (player_pos(g, (600, 500)), "ReturnValue")
    nodes = [translate(g, n, gd, (600 + 250 * i, 0)) for i, n in enumerate(("Shoved", "Player", "Prompt", "PlayerGlow"))]
    nodes.append(set_pos(g, g.get("PlayerGlow", (1500, 200)), "PlayerGlow", (op(g, "Add_Vector2DVector2D", pp, None, (1500, 350), B=(36.0, 36.0)), "ReturnValue"), (1650, 0)))
    nodes.append(set_pos(g, g.get("PlayerMark", (1850, 200)), "PlayerMark", (op(g, "Add_Vector2DVector2D", pp, None, (1850, 350), B=(36.0, -float(F["player"]["marker_gap"]))), "ReturnValue"), (2000, 0)))
    t = op(g, "Multiply_DoubleDouble", now(g, (1900, 600)), None, (2050, 600), B=6.2832 / F["player"]["bob_period"])
    si = g.call(KML, "Sin", (2200, 600)); g.link(t, "ReturnValue", si, "A")
    mv = g.call(KML, "MakeVector2D", (2450, 600), X=0.0); g.link(op(g, "Multiply_DoubleDouble", (si, "ReturnValue"), None, (2300, 600), B=float(F["player"]["bob_px"])), "ReturnValue", mv, "Y")
    nodes.append(translate(g, "PlayerMark", (op(g, "Add_Vector2DVector2D", (mv, "ReturnValue"), gd, (2600, 600)), "ReturnValue"), (2350, 0)))
    so = g.call(KML, "SelectFloat", (2550, 300), A=0.0, B=1.0); g.link(g.get("TmpPrompt", (2400, 300)), "TmpPrompt", so, "bPickA")     # the "press space" tag takes its place
    nodes.append(lib_exec(g, WIDGET, "SetRenderOpacity", {"self": getv(g, "PlayerMark", (2550, 150)), "InOpacity": (so, "ReturnValue")}, (2700, 0)))
    g.chain(e, s, *nodes)
    # the word in hand
    sel = getv(g, "SelectedIndex", (2900, 300))
    b = branch_on(g, op(g, "GreaterEqual_IntInt", sel, None, (3000, 250), B=0), "ReturnValue", (3000, 0))
    g.chain(nodes[-1], b)
    lp = foreach(g, getv(g, "Lamps", (4000, 200)), (4100, 0))
    full = (text_str(g, *item(g, "Slots", sel, (3000, 500)), (3300, 500)), "ReturnValue")
    for pin, y, op_ in (("then", -150, 1.0), ("else", 150, float(F["hand"]["empty_opacity"]))):
        tx = lib_exec(g, TB, "SetText", {"self": getv(g, "HandText", (3300, y + 100))}, (3400, y))
        if pin == "then":
            g.link(*s2t(g, full, (3600, 500)), tx, "InText")
        else:
            g.defaults(tx, {"InText": ""})
        ro = lib_exec(g, WIDGET, "SetRenderOpacity", {"self": getv(g, "HandBox", (3600, y + 100))}, (3700, y), InOpacity=op_)
        g.link(b, pin, tx, "execute"); g.chain(tx, ro); g.link(ro, "then", lp, "Exec")
    # lamps grow brighter while the player comes closer
    lm, i, x = F["lamp"], (lp, "Array Index"), 4400
    vis = (is_visible(g, lp, "Array Element", (x, 200)), "ReturnValue")
    d = lib_exec(g, KML, "Distance2D", {"V1": (pos_of(g, lp, "Array Element", (x, 350)), "ReturnValue"), "V2": pp}, (x + 300, 350))
    near = lib_exec(g, KML, "MapRangeClamped", {"Value": (d, "ReturnValue")}, (x + 500, 350), InRangeA=float(lm["near_radius"]), InRangeB=float(lm["far_radius"]), OutRangeA=1.0, OutRangeB=0.0)
    ft = lib_exec(g, KML, "FInterpTo", {"Current": item(g, "LampOn", i, (x + 300, 600)), "Target": (near, "ReturnValue"), "DeltaTime": (e, "Dt")}, (x + 700, 450), InterpSpeed=float(lm["fade_speed"]))
    st = lib_exec(g, KAL, "Array_Set", {"TargetArray": getv(g, "LampOn", (x, -150)), "Index": i, "Item": (ft, "ReturnValue")}, (x + 300, 0), bSizeToFit=True)
    on = item(g, "LampOn", i, (x + 900, 600))
    mix = lambda a, b_, at: (lib_exec(g, KML, "Lerp", {"Alpha": on}, at, A=float(a), B=float(b_)), "ReturnValue")
    k = g.call(KML, "SelectFloat", (x + 1300, 300), B=0.0); g.link(*mix(lm["idle_opacity"], lm["near_opacity"], (x + 1100, 450)), k, "A"); g.link(vis[0], vis[1], k, "bPickA")
    ch = lib_exec(g, PANEL, "GetChildAt", {"self": getv(g, "GlowPanel", (x + 900, 150)), "Index": i}, (x + 1050, 150))
    ro = lib_exec(g, WIDGET, "SetRenderOpacity", {"self": (ch, "ReturnValue"), "InOpacity": (k, "ReturnValue")}, (x + 1450, 0))
    sz = mix(1.0, lm["char_scale"], (x + 1300, 650))
    sc = lib_exec(g, WIDGET, "SetRenderScale", {"self": (lp, "Array Element"), "Scale": (lib_exec(g, KML, "MakeVector2D", {"X": sz, "Y": sz}, (x + 1500, 650)), "ReturnValue")}, (x + 1750, 0))
    g.link(lp, "LoopBody", st, "execute"); g.chain(st, ro, sc)


# ---------------------------------------------------------------- v11: the first combination is explained when it is needed; lamps answer
LINES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "lines.json"), encoding="utf-8"))    # written by Codex (T020)


def fill_in(text, **words):
    """'a {x} b' -> parts for say()."""
    return [words[p[1:-1]] if p.startswith("{") else p for p in re.split(r"(\{\w\})", text) if p]


def beginner(g, at):
    """Level 1 and the separate chapter are where people start."""
    return (op(g, "LessEqual_IntInt", getv(g, "LevelNumber", at), None, (at[0] + 150, at[1]), B=1), "ReturnValue")


def f_teach(bp):
    """The first two words that fit together lie in slots 1 and 2 and nothing was ever combined: say which keys to press."""
    g = add_func(bp, "TeachCombine")
    e = g.entry()
    n = lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "Words", (0, 300))}, (150, 300))
    b0 = branch_on(g, and_(g, beginner(g, (0, 150)), (op(g, "EqualEqual_IntInt", (n, "ReturnValue"), None, (300, 300), B=0), "ReturnValue"), (450, 200)), "ReturnValue", (300, 0))
    w = []
    for i in (0, 1):
        s = g.call(KAL, "Array_Get", (400, 500 + 200 * i), Index=i); g.link(g.get("Slots", (250, 500 + 200 * i)), "Slots", s, "TargetArray")
        w.append((text_str(g, s, "Item", (600, 500 + 200 * i)), "ReturnValue"))
    f = lib_exec(g, BML, "Map_Find", {"TargetMap": getv(g, "RecipeMap", (900, 300)), "Key": cat(g, [w[0], "+", w[1]], (900, 500))}, (1300, 300))
    g.chain(e, b0, branch_on(g, f, "ReturnValue", (700, 0)), say(g, fill_in(LINES["combine"], a=w[0], b=w[1]), (1700, 0)))


def f_touch_lamp(bp):
    """Space beside a lamp: a quiet line, so nobody keeps trying to pick it up."""
    g = add_func(bp, "TouchLamp")
    e = g.entry()
    at = (op(g, "Add_Vector2DVector2D", (player_pos(g, (0, 300)), "ReturnValue"), None, (150, 300), B=(36.0, 36.0)), "ReturnValue")
    f = find(g, "GlowPanel", at, (300, 0), NEAR)
    b = branch_on(g, f, "Hit", (600, 0))
    ix = lib_exec(g, PANEL, "GetChildIndex", {"self": getv(g, "GlowPanel", (600, 300)), "Content": (f, "Found")}, (750, 300))
    lamp = item(g, "Lamps", (ix, "ReturnValue"), (900, 300))
    b1 = branch_on(g, is_visible(g, lamp[0], lamp[1], (1200, 300)), "ReturnValue", (900, 0))
    b2 = branch_on(g, op(g, "EqualEqual_ObjectObject", lamp, getv(g, "Door", (1200, 450)), (1350, 400)), "ReturnValue", (1200, 0))
    k = op(g, "Percent_IntInt", (ix, "ReturnValue"), (lib_exec(g, KAL, "Array_Length", {"TargetArray": getv(g, "LampLines", (900, 650))}, (1050, 650)), "ReturnValue"), (1250, 600))
    g.chain(e, f, b, b1, b2, feedback(g, "站到「燈」上，再按空白鍵。", (1500, -150)))
    g.link(b2, "else", say(g, [item(g, "LampLines", (k, "ReturnValue"), (1400, 600))], (1900, 100)), "execute")
