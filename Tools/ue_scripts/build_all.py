"""Rebuild every generated widget in dependency order. Run inside UE with PIE stopped:
    import build_all; build_all.run()
WBP_Menu, WBP_Intro, WBP_HowToPlay and L_Game are edited in place; BP_SaveData is created once and kept."""
import importlib
import unreal
import wg_lib, build_ui, build_progress, build_base, build_levels, build_pages

GENERATED = ["Level1", "Level2", "Level3", "Level4", "Level5", "LevelBase", "Select", "Ending", "Clear", "Fail", "Pause"]


def run():
    for m in (wg_lib, build_ui, build_progress, build_base, build_levels, build_pages):
        importlib.reload(m)
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError("stop PIE first")
    eal, editors = unreal.EditorAssetLibrary, unreal.get_editor_subsystem(unreal.AssetEditorSubsystem)
    build_progress.build_save()
    menu = unreal.load_asset("/Game/WBP_Menu")
    editors.close_all_editors_for_asset(menu)
    build_progress.wipe(menu)
    unreal.WordGameToolsLibrary.compile_blueprint(menu)
    for n in GENERATED:
        p = "/Game/WBP_" + n
        if eal.does_asset_exist(p):
            editors.close_all_editors_for_asset(unreal.load_asset(p))
            eal.delete_asset(p)
    data = build_levels.spec() or {"levels": [], "ending_body": build_ui.ENDING_BODY}
    build_ui.build_clear(); build_ui.build_fail(); build_ui.build_pause()
    build_progress.build_ending(data["ending_body"])
    build_base.build()
    build_levels.level1(); build_levels.level2(); build_levels.level3()
    for d in data["levels"]:
        build_levels.level_from_spec(d)
    build_levels.link_next()
    build_progress.build_select()
    build_progress.build_menu()
    build_pages.refresh_guides()
    print("ALL OK")
