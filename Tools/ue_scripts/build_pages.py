"""Finish WBP_Intro and WBP_HowToPlay (existing assets made by the user) and point L_Game at WBP_Menu."""
import unreal
from wg_lib import *
from build_ui import go_to_widget

def intro_body():
    from build_progress import ui
    return ui()["intro_body"]


def make_variable(bp, name):
    w = L.find_widget(bp, name)
    L.set_object_property_from_string(w, "bIsVariable", "True")
    L.mark_modified(bp, True)


def finish_intro():
    bp = unreal.load_asset("/Game/WBP_Intro")
    for old, new in [("Button_47", "Btn_Next"), ("TextBlock_0", "Txt_Next"), ("TextBlock_1", "Txt_IntroTitle"), ("Image_0", "Img_IntroBG")]:
        if L.find_widget(bp, old):
            if not L.rename_widget(bp, old, new):
                raise RuntimeError("rename failed " + old)
    guide = unreal.load_asset("/Game/WBP_HowToPlay")
    gc = L.find_widget(guide, "Txt_GuideContent")
    root = L.get_root_widget(bp).get_name()
    body = L.find_widget(bp, "Txt_IntroBody") or add(bp, unreal.TextBlock, "Txt_IntroBody", root)
    body.set_text(intro_body())
    body.set_editor_property("font", gc.get_editor_property("font"))
    body.set_editor_property("color_and_opacity", gc.get_editor_property("color_and_opacity"))
    body.set_editor_property("auto_wrap_text", True)
    gslot = gc.slot
    place(body, pos=(gslot.get_position().x, gslot.get_position().y - 120), size=(1000, 400), auto=False)
    make_variable(bp, "Btn_Next")
    compile_save(bp)
    g = G(bp, "EventGraph")
    ev = g.widget_event("Btn_Next", pos=(0, 600))
    first, _ = go_to_widget(g, 300, 600, "/Game/WBP_HowToPlay", remove_all=False, remove_self=True)
    g.link(ev, "then", first, "execute")
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)
    return bp


def finish_howtoplay():
    bp = unreal.load_asset("/Game/WBP_HowToPlay")
    make_variable(bp, "Btn_Back")
    compile_save(bp)
    g = G(bp, "EventGraph")
    ev = g.widget_event("Btn_Back", pos=(0, 600))
    rm = g.call(WIDGET, "RemoveFromParent", (300, 600))
    g.link(ev, "then", rm, "execute")
    set_cdo(bp, "bIsFocusable", "True")
    compile_save(bp)
    return bp


def point_level_to_menu():
    lb = L.get_level_blueprint()
    g = G(lb, "EventGraph")
    if not L.set_pin_default(lb, "EventGraph", "K2Node_CreateWidget_0", "Class", "/Game/WBP_Menu"):
        raise RuntimeError("level create widget class failed")
    L.reconstruct_node(lb, "EventGraph", "K2Node_CreateWidget_0")
    r = L.compile_blueprint(lb)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    return r


GUIDE_BODY = "\n".join([
    "【移動】WASD 或方向鍵",
    "【撿字】站上去或走到旁邊，按「空白鍵」",
    "【合成】依序點兩個字（滑鼠或數字鍵）",
    "【拆字】選一個合成字，按 X 拆成兩半",
    "【填空】選好字，站到紙條上的「□」按「空白鍵」",
    "【改句】有底線的字可以換掉，做法和填空一樣",
    "【借字】有些句子的字能拿回來：不選字，按「空白鍵」",
    "【推動】「石」和木塊上的字能推，推錯了按 R 歸位",
    "【小心】碰到怪物會失去一顆心，記得到「碑」存檔",
    "【求助】H 看提示，同一題卡兩分鐘後可按 T 看解答",
    "【其他】B 背包　　P 暫停"])


def refresh_guides():
    """v2: shared font everywhere, new rules in the how-to-play page, text no longer glued to the card edge."""
    from build_ui import restyle
    bp = restyle("/Game/WBP_HowToPlay")
    w = L.find_widget(bp, "Txt_GuideContent")
    w.set_text(GUIDE_BODY)
    place(w, pos=(520, 300), auto=True)
    L.mark_modified(bp, True)
    compile_save(bp)
    bp = restyle("/Game/WBP_Intro")
    L.find_widget(bp, "Txt_IntroBody").set_text(intro_body())
    place(L.find_widget(bp, "Txt_IntroBody"), pos=(520, 320), size=(950, 420), auto=False)
    L.mark_modified(bp, True)
    compile_save(bp)


def dark_pages():
    """Same look as the backpack and the dialogue box."""
    from build_progress import flat
    gold, ink = (0.86, 0.80, 0.68, 1), (0.74, 0.70, 0.62, 1)
    for page, img, title, body, btn, label in (("Intro", "Img_IntroBG", "Txt_IntroTitle", "Txt_IntroBody", "Btn_Next", "Txt_Next"),
                                               ("HowToPlay", "Img_GuideBG", "Txt_GuideTitle", "Txt_GuideContent", "Btn_Back", "TextBlock_20")):
        bp = unreal.load_asset("/Game/WBP_" + page)
        w = L.find_widget(bp, img)
        w.set_color_and_opacity(unreal.LinearColor(1, 1, 1, 1))
        w.set_brush_from_texture(unreal.load_asset("/Game/Art/bag_panel"), False)
        style_text(L.find_widget(bp, title), color=gold)
        style_text(L.find_widget(bp, body), color=ink)
        b = L.find_widget(bp, btn)
        b.set_background_color(unreal.LinearColor(0.05, 0.045, 0.04, 1))
        flat(b)
        style_text(L.find_widget(bp, label), size=26, color=(0.85, 0.78, 0.62, 1))
        place(b, pos=(1215, 805), size=(240, 72))
        w = L.find_widget(bp, body)
        place(w, pos=(600 if page == "Intro" else 560, w.slot.get_position().y))
        L.mark_modified(bp, True)
        compile_save(bp)
