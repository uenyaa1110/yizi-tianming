"""Standalone UI widgets: WBP_Clear, WBP_Fail, WBP_Pause, WBP_Ending, and in-place updates of WBP_Menu."""
import unreal
from wg_lib import *

UWCLASS = "class:/Script/UMG.UserWidget"
UWOBJ = "/Script/UMG.UserWidget"
MID = dict(align=(0.5, 0.5), justify="CENTER")


def go_to_widget(g, x0, y0, widget_path=None, class_src=None, remove_all=True, remove_self=False):
    """Append: [RemoveAllWidgets] -> CreateWidget -> AddToViewport -> SetInputMode UIOnly(focus new). Returns (first, last)."""
    nodes = []
    if remove_all:
        nodes.append(g.call(WLL, "RemoveAllWidgets", (x0, y0)))
    cw = g.create_widget(widget_path, (x0 + 250, y0))
    if class_src is not None:
        g.link(class_src[0], class_src[1], cw, "Class")
    atv = g.call(UW, "AddToViewport", (x0 + 600, y0))
    g.link(cw, "ReturnValue", atv, "self")
    pc = g.call(GPS, "GetPlayerController", (x0 + 600, y0 + 200), PlayerIndex=0)
    im = g.call(WBL, "SetInputMode_UIOnlyEx", (x0 + 900, y0))
    g.link(pc, "ReturnValue", im, "PlayerController")
    g.link(pc, "ReturnValue", cw, "OwningPlayer")
    g.link(cw, "ReturnValue", im, "InWidgetToFocus")
    nodes += [cw, atv, im]
    if remove_self:
        nodes.append(g.call(WIDGET, "RemoveFromParent", (x0 + 1200, y0)))
    g.chain(*nodes)
    return nodes[0], nodes[-1]


def seal(bp):
    L.mark_modified(bp, True)
    compile_save(bp)


def button_to(g, button, y, unpause=False, **target):
    """Button click -> [unpause] -> switch to another widget."""
    ev = g.widget_event(button, pos=(0, y))
    first, _ = go_to_widget(g, 600, y, **target)
    if unpause:
        up = g.call(GPS, "SetGamePaused", (300, y), bPaused=False)
        g.chain(ev, up)
        g.link(up, "then", first, "execute")
    else:
        g.link(ev, "then", first, "execute")


def setup_func(bp, params):
    """Setup(...): params = [(pin, type, target_kind, target_name)] with target_kind 'text' or 'var'."""
    g = add_func(bp, "Setup", inputs=[(p, t) for p, t, _, _ in params])
    e = g.entry()
    nodes = []
    for i, (pin, _t, kind, target) in enumerate(params):
        x = 300 + 300 * i
        if kind == "text":
            n = g.call(TB, "SetText", (x, 0))
            g.link(g.get(target, (x - 150, 150)), target, n, "self")
            g.link(e, pin, n, "InText")
        else:
            n = g.set(target, (x, 0))
            g.link(e, pin, n, target)
        nodes.append(n)
    g.chain(e, *nodes)


def build_clear():
    bp = new_widget_bp("/Game/WBP_Clear", replace=True)
    s = make_stage(bp, (0, 0, 0, 0.93))
    add_text(bp, "Txt_ClearTitle", s, "恭喜通關！", 72, (1, 1, 1, 1), pos=(960, 400), **MID)
    add_text(bp, "Txt_ClearSub", s, "", 32, (0.7, 0.7, 0.75, 1), pos=(960, 510), **MID)
    add_button(bp, "Btn_NextLevel", s, "繼續", "Txt_NextLevel", pos=(960, 660), size=(420, 100), font=44)
    add_var(bp, "NextClass", UWCLASS)
    seal(bp)
    setup_func(bp, [("Title", "text", "text", "Txt_ClearTitle"), ("Subtitle", "text", "text", "Txt_ClearSub"),
                    ("ButtonText", "text", "text", "Txt_NextLevel"), ("Next", UWCLASS, "var", "NextClass")])
    g = G(bp, "EventGraph")
    button_to(g, "Btn_NextLevel", 600, class_src=(g.get("NextClass", (600, 850)), "NextClass"))
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)


def build_fail():
    bp = new_widget_bp("/Game/WBP_Fail", replace=True)
    s = make_stage(bp, (0.02, 0, 0, 0.97))
    add_text(bp, "Txt_FailTitle", s, "夢境破碎了", 80, (0.95, 0.12, 0.08, 1), pos=(960, 360), **MID)
    add_text(bp, "Txt_FailReason", s, "", 34, (0.8, 0.75, 0.75, 1), pos=(960, 480), **MID)
    add_button(bp, "Btn_Retry", s, "重新開始", "Txt_Retry", pos=(960, 640), size=(420, 100), font=44)
    add_button(bp, "Btn_FailMenu", s, "返回主畫面", "Txt_FailMenu", pos=(960, 770), size=(420, 100), font=44)
    add_var(bp, "LevelClass", UWCLASS)
    seal(bp)
    setup_func(bp, [("Reason", "text", "text", "Txt_FailReason"), ("InLevelClass", UWCLASS, "var", "LevelClass")])
    g = G(bp, "EventGraph")
    button_to(g, "Btn_Retry", 600, class_src=(g.get("LevelClass", (600, 850)), "LevelClass"))
    button_to(g, "Btn_FailMenu", 1100, widget_path="/Game/WBP_Menu")
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)


def build_pause():
    bp = new_widget_bp("/Game/WBP_Pause", replace=True)
    s = make_stage(bp, (0, 0, 0, 0.93))
    add_text(bp, "Txt_PauseTitle", s, "暫停", 80, (1, 1, 1, 1), pos=(960, 300), **MID)
    for i, (b, label) in enumerate([("Btn_Resume", "繼續遊戲"), ("Btn_Restart", "重新開始"), ("Btn_PauseMenu", "返回主畫面")]):
        add_button(bp, b, s, label, b.replace("Btn", "Txt"), pos=(960, 480 + 140 * i), size=(420, 100), font=44)
    add_var(bp, "LevelClass", UWCLASS)
    add_var(bp, "LevelWidget", UWOBJ)
    seal(bp)
    setup_func(bp, [("InLevelClass", UWCLASS, "var", "LevelClass"), ("InLevel", UWOBJ, "var", "LevelWidget")])
    # Resume: unpause, give the keyboard back to the level, close
    g = add_func(bp, "Resume")
    e = g.entry()
    up = g.call(GPS, "SetGamePaused", (250, 0), bPaused=False)
    pc = g.call(GPS, "GetPlayerController", (300, 200), PlayerIndex=0)
    im = g.call(WBL, "SetInputMode_UIOnlyEx", (550, 0))
    g.link(pc, "ReturnValue", im, "PlayerController")
    g.link(g.get("LevelWidget", (350, 300)), "LevelWidget", im, "InWidgetToFocus")
    rm = g.call(WIDGET, "RemoveFromParent", (850, 0))
    g.chain(e, up, im, rm)
    compile_save(bp)
    g = G(bp, "EventGraph")
    ev = g.widget_event("Btn_Resume", pos=(0, 300))
    g.chain(ev, g.me("Resume", (300, 300)))
    button_to(g, "Btn_Restart", 600, unpause=True, class_src=(g.get("LevelClass", (600, 850)), "LevelClass"))
    button_to(g, "Btn_PauseMenu", 1100, unpause=True, widget_path="/Game/WBP_Menu")
    # P / Esc also resumes
    if not L.add_function_override(bp, "OnKeyDown"):
        raise RuntimeError("pause OnKeyDown override failed")
    g = G(bp, "OnKeyDown")
    e, r = g.entry(), g.result()
    key = g.call(KIL, "GetKey", (150, 300))
    g.link(e, "InKeyEvent", key, "Input")
    g.link(g.call(WBL, "Handled", (900, 300)), "ReturnValue", r, "ReturnValue")
    prev = (e, "then")
    for i, k in enumerate(["P", "Escape"]):
        eq = g.call(KIL, "EqualEqual_KeyKey", (350, 250 + 300 * i), B=k)
        g.link(key, "ReturnValue", eq, "A")
        b = g.branch((500, 300 * i))
        g.link(eq, "ReturnValue", b, "Condition")
        g.link(prev[0], prev[1], b, "execute")
        n = g.me("Resume", (750, 300 * i))
        g.link(b, "then", n, "execute")
        g.link(n, "then", r, "execute")
        prev = (b, "else")
    g.link(prev[0], prev[1], r, "execute")
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)


ENDING_BODY = ("鐘聲在夢裡輕輕散開，漫長的黑夜終於褪去。\n散落夢中的字句化作微光，照亮窗簾縫隙裡的第一道晨色。\n"
               "你聽見遙遠的日常聲響，緩緩睜開雙眼。\n謝謝你走過這場夢。")


def build_ending(title="你醒來了", body=ENDING_BODY):
    bp = new_widget_bp("/Game/WBP_Ending", replace=True)
    s = make_stage(bp, (0.01, 0.01, 0.02, 1))
    add_text(bp, "Txt_EndingTitle", s, title, 80, (1.0, 0.85, 0.55, 1), pos=(960, 230), **MID)
    add_image(bp, "Img_DawnGlow", s, (0.95, 0.84, 0.56, 0.45), pos=(560, 320), size=(800, 2))
    add_text(bp, "Txt_EndingBody", s, body, 34, (0.75, 0.75, 0.78, 1), pos=(960, 530), **MID)
    add_button(bp, "Btn_MainMenu", s, "返回主選單", "Txt_MainMenu", pos=(790, 820), size=(340, 90), font=36)
    add_button(bp, "Btn_QuitGame", s, "關閉遊戲", "Txt_QuitGame", pos=(1130, 820), size=(340, 90), font=36)
    seal(bp)
    g = G(bp, "EventGraph")
    button_to(g, "Btn_MainMenu", 600, widget_path="/Game/WBP_Menu")
    ev2 = g.widget_event("Btn_QuitGame", pos=(0, 1000))
    g.chain(ev2, g.call(KSL, "QuitGame", (300, 1000)))
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)


def restyle(path):
    """Swap every text of an existing widget to the shared game font (sizes and colours stay)."""
    bp = unreal.load_asset(path)
    for w in L.get_all_widgets(bp):
        if isinstance(w, unreal.TextBlock):
            style_text(w)
    seal(bp)
    return bp


def update_menu():
    """WBP_Menu is edited in place because the level blueprint and every popup reference it."""
    bp = unreal.load_asset("/Game/WBP_Menu")
    if not L.find_widget(bp, "Stage"):
        place(add(bp, unreal.ScaleBox, "Fit", "Root"), fill=True)
        sb = add(bp, unreal.SizeBox, "FitSize", "Fit")
        sb.set_width_override(1920)
        sb.set_height_override(1080)
        add(bp, unreal.CanvasPanel, "Stage", "FitSize")
    for name, y, size in [("Txt_Title", 260, None), ("Btn_Start", 520, (420, 100)), ("Btn_Guide", 660, (420, 100)), ("Btn_Quit", 800, (420, 100))]:
        if L.find_widget(bp, name).get_parent().get_name() != "Stage" and not L.reparent_widget(bp, name, "Stage", -1):
            raise RuntimeError("reparent failed " + name)
        place(L.find_widget(bp, name), pos=(960, y), size=size, align=(0.5, 0.5), auto=size is None)
    restyle("/Game/WBP_Menu")


def relink_menu_start():
    """Point the Start button at WBP_Level1 again after the level was rebuilt."""
    bp = unreal.load_asset("/Game/WBP_Menu")
    if not L.set_pin_default(bp, "EventGraph", "K2Node_CreateWidget_0", "Class", "/Game/WBP_Level1"):
        raise RuntimeError("menu start class failed")
    L.reconstruct_node(bp, "EventGraph", "K2Node_CreateWidget_0")
    compile_save(bp)


def build_pause_stage():
    """Pause menu of the large maps: resume, back to the last stele, start over (deletes this map's save), main menu."""
    from build_progress import flat
    bp = new_widget_bp("/Game/WBP_PauseStage", replace=True)
    s = make_stage(bp, (0.002, 0.002, 0.004, 0.93))
    add_text(bp, "Txt_PauseTitle", s, "暫停", 64, (0.86, 0.80, 0.68, 1), pos=(960, 300), **MID)
    for i, (b, label) in enumerate([("Btn_Resume", "繼續遊戲"), ("Btn_Stele", "回到上個存檔碑"), ("Btn_Restart", "從頭開始"), ("Btn_Sound", "音量設定"), ("Btn_PauseMenu", "返回主畫面")]):
        flat(add_button(bp, b, s, label, b.replace("Btn", "Txt"), pos=(960, 440 + 96 * i), size=(360, 72), font=30, bg=(0.05, 0.045, 0.04, 1), fg=(0.85, 0.78, 0.62, 1)))
    add_var(bp, "LevelClass", UWCLASS)
    add_var(bp, "LevelWidget", UWOBJ)
    add_var(bp, "MapSlot", "string")
    seal(bp)
    setup_func(bp, [("InLevelClass", UWCLASS, "var", "LevelClass"), ("InLevel", UWOBJ, "var", "LevelWidget"), ("InSlot", "string", "var", "MapSlot")])
    g = add_func(bp, "Resume")
    e = g.entry()
    up = g.call(GPS, "SetGamePaused", (250, 0), bPaused=False)
    im = g.call(WBL, "SetInputMode_UIOnlyEx", (550, 0))
    g.link(g.call(GPS, "GetPlayerController", (300, 200), PlayerIndex=0), "ReturnValue", im, "PlayerController")
    g.link(g.get("LevelWidget", (350, 300)), "LevelWidget", im, "InWidgetToFocus")
    g.chain(e, up, im, g.call(WIDGET, "RemoveFromParent", (850, 0)))
    compile_save(bp)
    g = G(bp, "EventGraph")
    g.chain(g.widget_event("Btn_Resume", pos=(0, 300)), g.me("Resume", (300, 300)))
    button_to(g, "Btn_Stele", 600, unpause=True, class_src=(g.get("LevelClass", (600, 850)), "LevelClass"))
    dl = g.call(GPS, "DeleteGameInSlot", (250, 1100), UserIndex=0)
    g.link(g.get("MapSlot", (100, 1250)), "MapSlot", dl, "SlotName")
    up = g.call(GPS, "SetGamePaused", (450, 1100), bPaused=False)
    first, _ = go_to_widget(g, 700, 1100, class_src=(g.get("LevelClass", (700, 1350)), "LevelClass"))
    g.chain(g.widget_event("Btn_Restart", pos=(0, 1100)), dl, up)
    g.link(up, "then", first, "execute")
    button_to(g, "Btn_PauseMenu", 1600, unpause=True, widget_path="/Game/WBP_Menu")
    import build_audio
    build_audio.open_settings(g, g.widget_event("Btn_Sound", pos=(0, 2100)), (300, 2100))
    if not L.add_function_override(bp, "OnKeyDown"):
        raise RuntimeError("pause OnKeyDown override failed")
    g = G(bp, "OnKeyDown")
    e, r = g.entry(), g.result()
    key = g.call(KIL, "GetKey", (150, 300))
    g.link(e, "InKeyEvent", key, "Input")
    g.link(g.call(WBL, "Handled", (900, 300)), "ReturnValue", r, "ReturnValue")
    prev = (e, "then")
    for i, k in enumerate(["P", "Escape"]):
        eq = g.call(KIL, "EqualEqual_KeyKey", (350, 250 + 300 * i), B=k)
        g.link(key, "ReturnValue", eq, "A")
        b = g.branch((500, 300 * i))
        g.link(eq, "ReturnValue", b, "Condition")
        g.link(prev[0], prev[1], b, "execute")
        n = g.me("Resume", (750, 300 * i))
        g.link(b, "then", n, "execute")
        g.link(n, "then", r, "execute")
        prev = (b, "else")
    g.link(prev[0], prev[1], r, "execute")
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)
