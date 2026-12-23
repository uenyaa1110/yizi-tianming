"""Sound: imports SourceArt/Audio, builds the volume classes, BP_SaveSettings, BP_GameInstance (owns the music, so it keeps
playing while pages change) and the volume page WBP_Settings."""
import os
import unreal
from wg_lib import *

SND = "/Game/Audio/"
SBASE = "/Script/Engine.SoundBase"
ACOMP = "/Script/Engine.AudioComponent"
GI, GI_C = "/Game/BP_GameInstance", "/Game/BP_GameInstance.BP_GameInstance_C"
SET, SET_C = "/Game/BP_SaveSettings", "/Game/BP_SaveSettings.BP_SaveSettings_C"
SLOT = "Settings"
SFX = ["step", "pick", "combine", "split", "fail", "fill", "push", "splash", "hurt", "wake", "save", "page", "click", "repel", "ready", "clear"]
MUSIC = {"menu": "menu", "rpg": "fog", 1: "room", 2: "river", 3: "fog", 4: "rain", 5: "tower"}


def wave_ref(name):
    return "\"/Script/Engine.SoundWave'%s%s.%s'\"" % (SND, name, name) if EAL.does_asset_exist(SND + name) else "None"


def import_sounds():
    """(Re)import every wav; music loops and belongs to SC_Music, everything else to SC_Sfx."""
    at = unreal.AssetToolsHelpers.get_asset_tools()
    for n, cls, f in (("SC_Music", unreal.SoundClass, unreal.SoundClassFactory()), ("SC_Sfx", unreal.SoundClass, unreal.SoundClassFactory()), ("SMX_Main", unreal.SoundMix, unreal.SoundMixFactory())):
        if not EAL.does_asset_exist(SND + n):
            at.create_asset(n, SND[:-1], cls, f)
            EAL.save_asset(SND + n, False)
    folder = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "SourceArt", "Audio")
    done = []
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".wav"):
            continue
        t = unreal.AssetImportTask()
        t.filename, t.destination_path, t.destination_name = os.path.join(folder, f), SND[:-1], f[:-4]
        t.automated, t.save, t.replace_existing = True, True, True
        t.factory = unreal.SoundFactory()
        t.factory.set_editor_property("auto_create_cue", False)
        at.import_asset_tasks([t])
        w = unreal.load_asset(SND + f[:-4])
        w.set_editor_property("looping", f.startswith("bgm_"))
        w.set_editor_property("sound_class_object", unreal.load_asset(SND + ("SC_Music" if f.startswith("bgm_") else "SC_Sfx")))
        EAL.save_loaded_asset(w, False)
        done.append("%s %.1fs" % (f[:-4], w.get_editor_property("duration")))
    return done


def new_bp(path, parent):
    f = unreal.BlueprintFactory()
    f.set_editor_property("parent_class", parent)
    folder, name = path.rsplit("/", 1)
    return unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, unreal.Blueprint, f)


def build_core():
    """Both blueprints are created once and kept."""
    if not EAL.does_asset_exist(SET):
        bp = new_bp(SET, unreal.SaveGame)
        add_var(bp, "Music", "float", "0.6")
        add_var(bp, "Sfx", "float", "0.8")
        compile_save(bp)
        g = add_func(bp, "Store", inputs=[("M", "float"), ("S", "float")])
        a, b = g.set("Music", (300, 0)), g.set("Sfx", (550, 0))
        g.link(g.entry(), "M", a, "Music"); g.link(g.entry(), "S", b, "Sfx")
        g.chain(g.entry(), a, b)
        g = add_func(bp, "Fetch", outputs=[("M", "float"), ("S", "float")])
        r = g.result()
        g.link(g.entry(), "then", r, "execute")
        g.link(g.get("Music", (100, 150)), "Music", r, "M"); g.link(g.get("Sfx", (100, 250)), "Sfx", r, "S")
        compile_save(bp)
    if EAL.does_asset_exist(GI):
        return
    bp = new_bp(GI, unreal.GameInstance)
    add_var(bp, "Comp", ACOMP); add_var(bp, "Track", SBASE); add_var(bp, "bReady", "bool", "false")
    add_var(bp, "MusicVol", "float", "0.6"); add_var(bp, "SfxVol", "float", "0.8"); add_var(bp, "Store", SET_C)
    add_var(bp, "Mix", "/Script/Engine.SoundMix", "", True)
    add_var(bp, "MusicClass", "/Script/Engine.SoundClass", "", True); add_var(bp, "SfxClass", "/Script/Engine.SoundClass", "", True)
    compile_save(bp)
    g = add_func(bp, "Apply")
    prev = g.entry()
    for i, (c, v) in enumerate((("MusicClass", "MusicVol"), ("SfxClass", "SfxVol"))):
        n = g.call(GPS, "SetSoundMixClassOverride", (300 + 350 * i, 0), Pitch=1.0, FadeInTime=0.0, bApplyToChildren=True)
        g.link(g.get("Mix", (150 + 350 * i, 150)), "Mix", n, "InSoundMixModifier")
        g.link(g.get(c, (150 + 350 * i, 220)), c, n, "InSoundClass")
        g.link(g.get(v, (150 + 350 * i, 290)), v, n, "Volume")
        g.link(prev, "then", n, "execute")
        prev = n
    p = g.call(GPS, "PushSoundMixModifier", (1050, 0)); g.link(g.get("Mix", (900, 150)), "Mix", p, "InSoundMixModifier")
    g.link(prev, "then", p, "execute")
    compile_save(bp)
    # Boot: load the volumes once
    g = add_func(bp, "Boot")
    e = g.entry()
    b0 = g.branch((200, 0)); g.link(g.get("bReady", (50, 150)), "bReady", b0, "Condition")
    s0 = g.set("bReady", (450, 100), bReady=True)
    ex = g.call(GPS, "DoesSaveGameExist", (700, 100), SlotName=SLOT, UserIndex=0)
    b = g.branch((950, 100)); g.link(ex, "ReturnValue", b, "Condition")
    ld = g.call(GPS, "LoadGameFromSlot", (1200, 0), SlotName=SLOT, UserIndex=0)
    c, out = g.cast(SET_C, (1400, 200)); g.link(ld, "ReturnValue", c, "Object")
    fe = g.call(C(SET_C), "Fetch", (1550, 0)); g.link(c, out, fe, "self")
    m, s = g.set("MusicVol", (1800, 0)), g.set("SfxVol", (2050, 0)); g.link(fe, "M", m, "MusicVol"); g.link(fe, "S", s, "SfxVol")
    ap = g.me("Apply", (2350, 100))
    g.chain(e, b0); g.link(b0, "else", s0, "execute"); g.chain(s0, ex, b, ld, fe, m, s, ap); g.link(b, "else", ap, "execute")
    compile_save(bp)
    # PlayMusic: keeps going when the same track is asked for again
    g = add_func(bp, "PlayMusic", inputs=[("NewTrack", SBASE)])
    e = g.entry()
    bo = g.me("Boot", (200, 0))
    iv = g.call(KSL, "IsValid", (200, 200)); g.link(g.get("Comp", (50, 200)), "Comp", iv, "Object")
    b1 = g.branch((450, 0)); g.link(iv, "ReturnValue", b1, "Condition")
    eq = g.call(KML, "EqualEqual_ObjectObject", (450, 250)); g.link(g.get("Track", (300, 300)), "Track", eq, "A"); g.link(e, "NewTrack", eq, "B")
    b2 = g.branch((700, -100)); g.link(eq, "ReturnValue", b2, "Condition")
    AC = C(ACOMP)
    fo = g.call(AC, "FadeOut", (950, 0), FadeOutDuration=1.5, FadeVolumeLevel=0.0); g.link(g.get("Comp", (800, 150)), "Comp", fo, "self")
    st = g.set("Track", (1250, 100)); g.link(e, "NewTrack", st, "Track")
    cr = g.call(GPS, "CreateSound2D", (1500, 100), VolumeMultiplier=1.0, PitchMultiplier=1.0, StartTime=0.0, bPersistAcrossLevelTransition=True, bAutoDestroy=True)
    g.link(e, "NewTrack", cr, "Sound")
    sc = g.set("Comp", (1800, 100)); g.link(cr, "ReturnValue", sc, "Comp")
    iv2 = g.call(KSL, "IsValid", (1900, 300)); g.link(g.get("Comp", (1750, 300)), "Comp", iv2, "Object")
    b3 = g.branch((2050, 100)); g.link(iv2, "ReturnValue", b3, "Condition")
    fi = g.call(AC, "FadeIn", (2300, 100), FadeInDuration=2.0, FadeVolumeLevel=1.0, StartTime=0.0); g.link(g.get("Comp", (2150, 250)), "Comp", fi, "self")
    g.chain(e, bo, b1, b2); g.link(b2, "else", fo, "execute"); g.chain(fo, st, cr, sc, b3, fi); g.link(b1, "else", st, "execute")
    # SetVolumes: apply and remember
    g = add_func(bp, "SetVolumes", inputs=[("M", "float"), ("S", "float")])
    e = g.entry()
    a, b = g.set("MusicVol", (250, 0)), g.set("SfxVol", (500, 0)); g.link(e, "M", a, "MusicVol"); g.link(e, "S", b, "SfxVol")
    mk = g.call(GPS, "CreateSaveGameObject", (1000, 0), SaveGameClass=SET_C)
    c, out = g.cast(SET_C, (1200, 200)); g.link(mk, "ReturnValue", c, "Object")
    so = g.call(C(SET_C), "Store", (1350, 0)); g.link(c, out, so, "self"); g.link(e, "M", so, "M"); g.link(e, "S", so, "S")
    wr = g.call(GPS, "SaveGameToSlot", (1650, 0), SlotName=SLOT, UserIndex=0); g.link(c, out, wr, "SaveGameObject")
    g.chain(e, a, b, g.me("Apply", (750, 0)), mk, so, wr)
    g = add_func(bp, "GetVolumes", outputs=[("M", "float"), ("S", "float")])
    r = g.result(); bo = g.me("Boot", (150, 0))
    g.chain(g.entry(), bo, r)
    g.link(g.get("MusicVol", (200, 150)), "MusicVol", r, "M"); g.link(g.get("SfxVol", (200, 250)), "SfxVol", r, "S")
    compile_save(bp)
    for v, cls, a in (("Mix", "SoundMix", "SMX_Main"), ("MusicClass", "SoundClass", "SC_Music"), ("SfxClass", "SoundClass", "SC_Sfx")):
        set_cdo(bp, v, "/Script/Engine.%s'%s%s.%s'" % (cls, SND, a, a))
    EAL.save_loaded_asset(bp, False)


def use_game_instance():
    """Editor memory now; Config/DefaultEngine.ini holds it for the next start and for packaging."""
    unreal.get_default_object(unreal.GameMapsSettings).set_editor_property("game_instance_class", unreal.SoftClassPath(GI_C))


def game_instance(g, at):
    """Pure: the running BP_GameInstance. Returns (node, pin)."""
    n = g.call(GPS, "GetGameInstance", at)
    c, out = g.cast(GI_C, (at[0] + 200, at[1])); g.link(n, "ReturnValue", c, "Object")
    return c, out


def music_var(bp):
    add_var(bp, "Music", SBASE, "", True)


def play_music(g, at):
    """Exec node: ask the game instance for this widget's Music."""
    n = g.call(C(GI_C), "PlayMusic", at)
    c, out = game_instance(g, (at[0] - 450, at[1] + 200))
    g.link(c, out, n, "self"); g.link(g.get("Music", (at[0] - 200, at[1] + 320)), "Music", n, "NewTrack")
    return n


def set_music(bp, key):
    ref = wave_ref("bgm_" + MUSIC[key])
    if ref != "None":
        set_cdo(bp, "Music", ref.strip('"'))


# ---------------------------------------------------------------- volume page
def build_settings():
    from build_progress import flat, wipe
    from build_ui import seal, UWOBJ, MID
    path = "/Game/WBP_Settings"
    if EAL.does_asset_exist(path):
        return
    bp = new_widget_bp(path)
    s = make_stage(bp, (0.002, 0.002, 0.004, 0.9))
    gold = (0.86, 0.80, 0.68, 1)
    add_text(bp, "Txt_SetTitle", s, "音量設定", 56, gold, pos=(960, 330), **MID)
    for i, (n, label) in enumerate((("Music", "音樂"), ("Sfx", "音效"))):
        y = 470 + 110 * i
        add_text(bp, "Txt_" + n, s, label, 34, gold, pos=(690, y), **MID)
        w = add(bp, unreal.Slider, "Sld_" + n, s)
        place(w, pos=(990, y), size=(460, 40), align=(0.5, 0.5))
        w.set_editor_property("slider_bar_color", unreal.LinearColor(0.10, 0.085, 0.06, 1))
        w.set_editor_property("slider_handle_color", unreal.LinearColor(0.85, 0.62, 0.25, 1))
        big_handle(w)
        add_text(bp, "Txt_%sNum" % n, s, "", 30, gold, pos=(1280, y), **MID)
    flat(add_button(bp, "Btn_SetClose", s, "完成", "Txt_SetClose", pos=(960, 730), size=(260, 66), font=30, bg=(0.05, 0.045, 0.04, 1), fg=(0.85, 0.78, 0.62, 1)))
    add_var(bp, "Back", UWOBJ); add_var(bp, "MusicV", "float", "0.6"); add_var(bp, "SfxV", "float", "0.8"); add_var(bp, "Test", SBASE, "", True)
    seal(bp)
    SL = C("/Script/UMG.Slider")
    g = add_func(bp, "Setup", inputs=[("InBack", UWOBJ)])
    b = g.set("Back", (300, 0)); g.link(g.entry(), "InBack", b, "Back"); g.chain(g.entry(), b)
    g = add_func(bp, "ShowNumbers")
    prev = g.entry()
    for i, n in enumerate(("Music", "Sfx")):
        v = n + "V"
        mu = g.call(KML, "Multiply_DoubleDouble", (150, 200 + 250 * i), B=100.0); g.link(g.get(v, (0, 200 + 250 * i)), v, mu, "A")
        ro = g.call(KML, "Round", (320, 200 + 250 * i)); g.link(mu, "ReturnValue", ro, "A")
        tx = g.call(KTL, "Conv_IntToText", (480, 200 + 250 * i)); g.link(ro, "ReturnValue", tx, "Value")
        st = g.call(TB, "SetText", (650 + 300 * i, 0)); g.link(g.get("Txt_%sNum" % n, (500 + 300 * i, 120)), "Txt_%sNum" % n, st, "self"); g.link(tx, "ReturnValue", st, "InText")
        g.link(prev, "then", st, "execute"); prev = st
    g = add_func(bp, "Close")
    fo = g.call(WIDGET, "SetKeyboardFocus", (300, 0)); g.link(g.get("Back", (150, 150)), "Back", fo, "self")
    g.chain(g.entry(), fo, g.call(WIDGET, "RemoveFromParent", (600, 0)))
    compile_save(bp)
    g = add_func(bp, "Changed")
    n = g.call(C(GI_C), "SetVolumes", (400, 0)); c, out = game_instance(g, (0, 200)); g.link(c, out, n, "self")
    g.link(g.get("MusicV", (200, 300)), "MusicV", n, "M"); g.link(g.get("SfxV", (200, 370)), "SfxV", n, "S")
    g.chain(g.entry(), n, g.me("ShowNumbers", (700, 0)))
    compile_save(bp)
    g = G(bp, "EventGraph")
    ev = g.event("Construct", (0, 0))
    gv = g.call(C(GI_C), "GetVolumes", (300, 0)); c, out = game_instance(g, (0, 200)); g.link(c, out, gv, "self")
    a, b = g.set("MusicV", (600, 0)), g.set("SfxV", (850, 0)); g.link(gv, "M", a, "MusicV"); g.link(gv, "S", b, "SfxV")
    x = [ev, gv, a, b]
    for i, n in enumerate(("Music", "Sfx")):
        sv = g.call(SL, "SetValue", (1100 + 300 * i, 0)); g.link(g.get("Sld_" + n, (950 + 300 * i, 150)), "Sld_" + n, sv, "self"); g.link(gv, "MS"[i], sv, "InValue")
        x.append(sv)
    g.chain(*x, g.me("ShowNumbers", (1750, 0)))
    for i, n in enumerate(("Music", "Sfx")):
        ev = g.widget_event("Sld_" + n, "OnValueChanged", (0, 700 + 400 * i))
        s1 = g.set(n + "V", (300, 700 + 400 * i)); g.link(ev, "Value", s1, n + "V")
        g.chain(ev, s1, g.me("Changed", (600, 700 + 400 * i)))
    ev = g.widget_event("Sld_Sfx", "OnMouseCaptureEnd", (0, 1500))
    ps = g.call(GPS, "PlaySound2D", (300, 1500)); g.link(g.get("Test", (150, 1650)), "Test", ps, "Sound"); g.chain(ev, ps)
    g.chain(g.widget_event("Btn_SetClose", pos=(0, 1900)), g.me("Close", (300, 1900)))
    if not L.add_function_override(bp, "OnKeyDown"):
        raise RuntimeError("settings OnKeyDown override failed")
    g = G(bp, "OnKeyDown")
    e, r = g.entry(), g.result()
    key = g.call(KIL, "GetKey", (150, 300)); g.link(e, "InKeyEvent", key, "Input")
    g.link(g.call(WBL, "Handled", (900, 300)), "ReturnValue", r, "ReturnValue")
    eq = g.call(KIL, "EqualEqual_KeyKey", (350, 250), B="Escape"); g.link(key, "ReturnValue", eq, "A")
    b = g.branch((500, 0)); g.link(eq, "ReturnValue", b, "Condition")
    n = g.me("Close", (750, 0)); g.chain(e, b, n); g.link(n, "then", r, "execute"); g.link(b, "else", r, "execute")
    set_cdo(bp, "bIsFocusable", "True")
    ref = wave_ref("sfx_pick")
    if ref != "None":
        set_cdo(bp, "Test", ref.strip('"'))
    compile_save(bp)


def big_handle(w):
    """The default thumb is only 8 pixels wide."""
    th = "(DrawAs=Image,ImageSize=(X=24,Y=40),TintColor=(SpecifiedColor=(R=1,G=1,B=1,A=1)),ResourceObject=\"/Script/Engine.Texture2D'/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture'\")"
    if not L.set_object_property_from_string(w, "WidgetStyle", "(NormalThumbImage=%s,HoveredThumbImage=%s,DisabledThumbImage=%s,BarThickness=8.0)" % (th, th, th)):
        raise RuntimeError("slider style failed")


def open_settings(g, ev, at):
    """After exec node ev: show the volume page on top of this widget."""
    cw = g.create_widget("/Game/WBP_Settings", at)
    pc = g.call(GPS, "GetPlayerController", (at[0], at[1] + 250), PlayerIndex=0); g.link(pc, "ReturnValue", cw, "OwningPlayer")
    su = g.call(unreal.load_asset("/Game/WBP_Settings").generated_class(), "Setup", (at[0] + 350, at[1]))
    g.link(cw, "ReturnValue", su, "self"); g.link(g.self_ref((at[0] + 200, at[1] + 300)), "self", su, "InBack")
    av = g.call(UW, "AddToViewport", (at[0] + 650, at[1]), ZOrder=50); g.link(cw, "ReturnValue", av, "self")
    fo = g.call(WIDGET, "SetKeyboardFocus", (at[0] + 950, at[1])); g.link(cw, "ReturnValue", fo, "self")
    g.chain(ev, cw, su, av, fo)
