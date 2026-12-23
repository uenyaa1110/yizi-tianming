"""Saved progress (BP_SaveData, slot "Progress") plus the main menu, level select and ending pages.
Page layout values come from data/ui_spec.json (designed by Gemini)."""
import json
import os
import unreal
from wg_lib import *

SAVE = "/Game/BP_SaveData"
SAVE_C = SAVE + ".BP_SaveData_C"
SLOT = "Progress"
LEVELS = ["門", "燈", "鐘", "晴", "晨"]      # goal of each level; the names come from ui_spec.json


def ui():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ui_spec.json")
    return json.load(open(p, encoding="utf-8"))


def build_save():
    """Created once and then kept, so existing saves stay readable."""
    if EAL.does_asset_exist(SAVE):
        return
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", unreal.SaveGame)
    bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_SaveData", "/Game", unreal.Blueprint, f)
    add_var(bp, "Unlocked", "int", "1")
    compile_save(bp)
    g = add_func(bp, "GetUnlocked", outputs=[("Value", "int")])
    r = g.result()
    g.link(g.entry(), "then", r, "execute")
    g.link(g.get("Unlocked", (100, 150)), "Unlocked", r, "Value")
    g = add_func(bp, "Unlock", inputs=[("Level", "int")])
    e = g.entry()
    gt = g.call(KML, "Greater_IntInt", (100, 150))
    g.link(e, "Level", gt, "A")
    g.link(g.get("Unlocked", (0, 250)), "Unlocked", gt, "B")
    b = g.branch((300, 0))
    g.link(gt, "ReturnValue", b, "Condition")
    s = g.set("Unlocked", (550, 0))
    g.link(e, "Level", s, "Unlocked")
    g.chain(e, b, s)
    compile_save(bp)


def add_load_save(bp):
    """Variable Save + function LoadSave: load the slot, or start a new save with only level 1 open."""
    add_var(bp, "Save", SAVE_C)
    compile_save(bp)
    g = add_func(bp, "LoadSave")
    e = g.entry()
    ex = g.call(GPS, "DoesSaveGameExist", (250, 0), SlotName=SLOT, UserIndex=0)
    b = g.branch((500, 0))
    g.link(ex, "ReturnValue", b, "Condition")
    g.chain(e, ex, b)
    ld = g.call(GPS, "LoadGameFromSlot", (750, -150), SlotName=SLOT, UserIndex=0)
    mk = g.call(GPS, "CreateSaveGameObject", (750, 200), SaveGameClass=SAVE_C)
    for n, pin, y in ((ld, "then", -150), (mk, "else", 200)):
        c, out = g.cast(SAVE_C, (1000, y + 130))
        g.link(n, "ReturnValue", c, "Object")
        s = g.set("Save", (1250, y))
        g.link(c, out, s, "Save")
        g.link(b, pin, n, "execute")
        g.link(n, "then", s, "execute")
    compile_save(bp)


def unlock_next(g, prev, at):
    """After prev: load, unlock LevelNumber + 1, save. Returns the last exec node."""
    cls = C(SAVE_C)
    ld = g.me("LoadSave", at)
    nx = g.call(KML, "Add_IntInt", (at[0] + 100, at[1] + 150), B=1)
    g.link(g.get("LevelNumber", (at[0] - 80, at[1] + 150)), "LevelNumber", nx, "A")
    un = g.call(cls, "Unlock", (at[0] + 250, at[1]))
    sv = g.get("Save", (at[0] + 100, at[1] + 250))
    g.link(sv, "Save", un, "self")
    g.link(nx, "ReturnValue", un, "Level")
    wr = g.call(GPS, "SaveGameToSlot", (at[0] + 500, at[1]), SlotName=SLOT, UserIndex=0)
    g.link(sv, "Save", wr, "SaveGameObject")
    g.chain(prev, ld, un, wr)
    return wr


# ---------------------------------------------------------------- pages
def lines(bp, spec, prefix):
    for i, l in enumerate(spec.get("lines", [])):
        add_image(bp, "%s_%d" % (prefix, i), "Stage", tuple(l["color"]), pos=tuple(l["pos"]), size=tuple(l["size"]), align=(0.5, 0.5))


def label(bp, name, text, d):
    return add_text(bp, name, "Stage", text, d["font"], tuple(d["color"]), pos=tuple(d["pos"]), align=(0.5, 0.5), justify="CENTER")


def button(bp, name, text, pos, d):
    b = add_button(bp, name, "Stage", text, name.replace("Btn", "Txt"), pos=tuple(pos), size=tuple(d["size"]), font=d["font"], bg=tuple(d["bg"]), fg=tuple(d["fg"]))
    flat(b)
    return b


def flat(b):
    """Plain rectangle style: the default button skin is a light grey block that washes out dark colours."""
    box = lambda a: "(DrawAs=Box,Margin=(Left=0.25,Top=0.25,Right=0.25,Bottom=0.25),TintColor=(SpecifiedColor=(R=%s,G=%s,B=%s,A=1.0)),ResourceObject=\"/Script/Engine.Texture2D'/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture'\")" % (a, a, a)
    import build_audio
    snd = build_audio.wave_ref("sfx_click")
    st = "(Normal=%s,Hovered=%s,Pressed=%s,Disabled=%s%s)" % (box("1.0"), box("1.8"), box("0.6"), box("1.0"), ",PressedSlateSound=(ResourceObject=%s)" % snd if snd != "None" else "")
    if not L.set_object_property_from_string(b, "WidgetStyle", st):
        raise RuntimeError("button style failed")


def wipe(bp):
    """Empty a widget blueprint without deleting the asset, so everything that references it stays valid."""
    import re
    for n in re.findall(r"^\[(\S+)\]", L.describe_graph(bp, "EventGraph"), re.M):
        L.remove_node(bp, "EventGraph", n)
    root = L.get_root_widget(bp)
    if root:
        L.remove_widget(bp, root.get_name())
    L.mark_modified(bp, True)


def build_menu():
    """Near-black page with faint characters that slowly float and breathe."""
    from build_ui import button_to, seal
    from build_rpg import level_path
    d = ui()["menu"]
    bp = unreal.load_asset("/Game/WBP_Menu")
    wipe(bp)
    unreal.BlueprintEditorLibrary.remove_function_graph(bp, "FloatWords")
    unreal.BlueprintEditorLibrary.remove_unused_variables(bp)
    L.compile_blueprint(bp)
    make_stage(bp, tuple(d["bg"]))
    n = len(d["scatter"])
    for i, s in enumerate(d["scatter"]):
        label(bp, "Txt_Scatter%d" % i, s["char"], s)
    lines(bp, d, "Img_Line")
    label(bp, "Txt_Title", ui()["game_name"], d["title"])
    label(bp, "Txt_Subtitle", d["subtitle"]["text"], d["subtitle"])
    for k, name, text in (("start", "Btn_Start", "開始遊戲"), ("select", "Btn_Select", "選擇關卡"), ("rpg", "Btn_Rpg", "字境旅程"),
                          ("guide", "Btn_Guide", "遊戲介紹"), ("sound", "Btn_Sound", "音量設定"), ("quit", "Btn_Quit", "關閉遊戲")):
        button(bp, name, text, d["button_pos"][k], d["button"])
    import build_audio as A
    A.music_var(bp)
    add_var(bp, "Floaters", "array:/Script/UMG.TextBlock")
    add_var(bp, "Drifts", "array:vector2d", "", editable=True)      # X = pixels up and down, Y = turns per second
    add_var(bp, "Clock", "float", "0.0")
    seal(bp)
    g = add_func(bp, "FloatWords", inputs=[("Dt", "float")])
    e = g.entry()
    ad = g.call(KML, "Add_DoubleDouble", (100, 200))
    g.link(g.get("Clock", (0, 200)), "Clock", ad, "A"); g.link(e, "Dt", ad, "B")
    st = g.set("Clock", (250, 0)); g.link(ad, "ReturnValue", st, "Clock")
    lp = g.macro("ForEachLoopWithBreak", (500, 0)); g.link(g.get("Floaters", (400, 200)), "Floaters", lp, "Array")
    it = g.call(KAL, "Array_Get", (700, 300)); g.link(g.get("Drifts", (550, 300)), "Drifts", it, "TargetArray"); g.link(lp, "Array Index", it, "Index")
    bk = g.call(KML, "BreakVector2D", (900, 300)); g.link(it, "Item", bk, "InVec")
    turn = g.call(KML, "Multiply_DoubleDouble", (1050, 300)); g.link(g.get("Clock", (900, 420)), "Clock", turn, "A"); g.link(bk, "Y", turn, "B")
    ix = g.call(KML, "Conv_IntToDouble", (900, 520)); g.link(lp, "Array Index", ix, "InInt")
    off = g.call(KML, "Multiply_DoubleDouble", (1050, 520), B=1.7); g.link(ix, "ReturnValue", off, "A")
    ph = g.call(KML, "Add_DoubleDouble", (1200, 400)); g.link(turn, "ReturnValue", ph, "A"); g.link(off, "ReturnValue", ph, "B")
    sn, cs = g.call(KML, "Sin", (1350, 300)), g.call(KML, "Cos", (1350, 500))
    g.link(ph, "ReturnValue", sn, "A"); g.link(ph, "ReturnValue", cs, "A")
    dy = g.call(KML, "Multiply_DoubleDouble", (1500, 300)); g.link(sn, "ReturnValue", dy, "A"); g.link(bk, "X", dy, "B")
    mv = g.call(KML, "MakeVector2D", (1650, 300), X=0.0); g.link(dy, "ReturnValue", mv, "Y")
    tr = g.call(WIDGET, "SetRenderTranslation", (1800, 0)); g.link(lp, "Array Element", tr, "self"); g.link(mv, "ReturnValue", tr, "Translation")
    o1 = g.call(KML, "Multiply_DoubleDouble", (1500, 500), B=0.32); g.link(cs, "ReturnValue", o1, "A")
    o2 = g.call(KML, "Add_DoubleDouble", (1650, 500), B=0.68); g.link(o1, "ReturnValue", o2, "A")
    ro = g.call(WIDGET, "SetRenderOpacity", (2100, 0)); g.link(lp, "Array Element", ro, "self"); g.link(o2, "ReturnValue", ro, "InOpacity")
    g.chain(e, st); g.link(st, "then", lp, "Exec"); g.link(lp, "LoopBody", tr, "execute"); g.chain(tr, ro)
    compile_save(bp)
    g = G(bp, "EventGraph")
    button_to(g, "Btn_Start", 600, widget_path=level_path(1))
    button_to(g, "Btn_Select", 1000, widget_path="/Game/WBP_Select")
    button_to(g, "Btn_Guide", 1400, widget_path="/Game/WBP_Intro", remove_all=False)
    button_to(g, "Btn_Rpg", 2200, widget_path="/Game/WBP_RpgTitle")
    g.chain(g.widget_event("Btn_Quit", pos=(0, 1800)), g.call(KSL, "QuitGame", (300, 1800)))
    ma = g.node("/Script/BlueprintGraph.K2Node_MakeArray", (300, 100))
    for _ in range(n - 1):
        L.add_node_input_pin(bp, "EventGraph", ma)
    for i in range(n):
        w = "Txt_Scatter%d" % i
        g.link(g.get(w, (0, 100 + 40 * i)), w, ma, "[%d]" % i)
    s = g.set("Floaters", (600, 0)); g.link(ma, "Array", s, "Floaters")
    g.chain(g.event("Construct", (0, 0)), s, A.play_music(g, (900, 0)))
    A.open_settings(g, g.widget_event("Btn_Sound", pos=(0, 3000)), (300, 3000))
    fw = g.me("FloatWords", (300, 2600)); tk = g.event("Tick", (0, 2600)); g.link(tk, "InDeltaTime", fw, "Dt"); g.chain(tk, fw)
    compile_save(bp)
    A.set_music(bp, "menu")
    set_cdo(bp, "Drifts", "(" + ",".join("(X=%f,Y=%f)" % (q["drift"], 6.2832 / q["period"]) for q in d["scatter"]) + ")")
    set_cdo(bp, "bIsFocusable", "True")
    EAL.save_loaded_asset(bp, False)


def build_select():
    from build_ui import button_to, seal
    d = ui()["select"]
    if EAL.does_asset_exist("/Game/WBP_Select"):      # emptied in place: deleting it while the menu refers to it crashed the editor
        bp = unreal.load_asset("/Game/WBP_Select")
        wipe(bp)
        for f in ("RefreshCards", "LoadSave"):
            unreal.BlueprintEditorLibrary.remove_function_graph(bp, f)
        unreal.BlueprintEditorLibrary.remove_unused_variables(bp)
        L.compile_blueprint(bp)
    else:
        bp = new_widget_bp("/Game/WBP_Select")
    make_stage(bp, tuple(d["bg"]))
    lines(bp, d, "Img_Line")
    label(bp, "Txt_SelectTitle", "選擇關卡", d["title"])
    c = d["card"]
    names = ui()["level_names"]
    for i, ch in enumerate(LEVELS):
        n, pos = i + 1, d["card_pos"][i]
        nm = names[i]
        button(bp, "Btn_Card%d" % n, "鎖", pos, dict(size=c["size"], font=c["char_font"], bg=d["locked"]["bg"], fg=d["locked"]["fg"])).set_is_enabled(False)
        add_text(bp, "Txt_Name%d" % n, "Stage", nm, c["name_font"], tuple(d["locked"]["name_color"]), pos=(pos[0], pos[1] + c["name_offset_y"]), align=(0.5, 0.5), justify="CENTER")
    button(bp, "Btn_SelectBack", "返回", d["back"]["pos"], d["back"])
    seal(bp)
    add_load_save(bp)
    g = add_func(bp, "RefreshCards")
    e = g.entry()
    ld = g.me("LoadSave", (250, 0))
    un = g.call(C(SAVE_C), "GetUnlocked", (500, 0))
    g.link(g.get("Save", (300, 200)), "Save", un, "self")
    g.chain(e, ld, un)
    prev, x = (un, "then"), 800
    for i, ch in enumerate(LEVELS):
        n = i + 1
        ge = g.call(KML, "GreaterEqual_IntInt", (x - 100, 200), B=n)
        g.link(un, "Value", ge, "A")
        b = g.branch((x, 0))
        g.link(ge, "ReturnValue", b, "Condition")
        en = g.call(WIDGET, "SetIsEnabled", (x + 250, -200), bInIsEnabled=True)
        g.link(g.get("Btn_Card%d" % n, (x + 100, -80)), "Btn_Card%d" % n, en, "self")
        bg = g.call(BTN, "SetBackgroundColor", (x + 500, -200), InBackgroundColor=tuple(c["bg"]))
        g.link(g.get("Btn_Card%d" % n, (x + 350, -80)), "Btn_Card%d" % n, bg, "self")
        tx = g.call(TB, "SetText", (x + 750, -200), InText=ch)
        fc = g.call(TB, "SetColorAndOpacity", (x + 1000, -200), InColorAndOpacity=slate_color(tuple(c["fg"])))
        for k, node in enumerate((tx, fc)):
            g.link(g.get("Txt_Card%d" % n, (x + 600 + 250 * k, -80)), "Txt_Card%d" % n, node, "self")
        nc = g.call(TB, "SetColorAndOpacity", (x + 1250, -200), InColorAndOpacity=slate_color(tuple(c["name_color"])))
        g.link(g.get("Txt_Name%d" % n, (x + 1100, -80)), "Txt_Name%d" % n, nc, "self")
        g.link(prev[0], prev[1], b, "execute")
        g.chain(b, en, bg, tx, fc, nc)
        # levels unlock in order, so the first locked card ends the chain
        prev, x = (nc, "then"), x + 1600
    compile_save(bp)
    g = G(bp, "EventGraph")
    g.chain(g.event("Construct", (0, 0)), g.me("RefreshCards", (300, 0)))
    from build_rpg import level_path
    for n in range(1, 6):
        button_to(g, "Btn_Card%d" % n, 300 + 400 * n, widget_path=level_path(n))
    button_to(g, "Btn_SelectBack", 2800, widget_path="/Game/WBP_Menu")
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)


def build_ending(body):
    from build_ui import button_to, seal
    d = ui()["ending"]
    bp = new_widget_bp("/Game/WBP_Ending", replace=True)
    make_stage(bp, (0.01, 0.01, 0.02, 1))
    lines(bp, d, "Img_Line")
    label(bp, "Txt_EndingTitle", "你醒來了", d["title"])
    label(bp, "Txt_EndingBody", body, d["body"])
    button(bp, "Btn_MainMenu", "返回主選單", d["menu_pos"], d["button"])
    button(bp, "Btn_QuitGame", "關閉遊戲", d["quit_pos"], d["button"])
    seal(bp)
    g = G(bp, "EventGraph")
    button_to(g, "Btn_MainMenu", 600, widget_path="/Game/WBP_Menu")
    g.chain(g.widget_event("Btn_QuitGame", pos=(0, 1000)), g.call(KSL, "QuitGame", (300, 1000)))
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)
