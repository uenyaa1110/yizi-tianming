"""Opens Blueprint functions one after another in the editor, so that an outside script can photograph them.
Hand-over by files in DIR: ask.txt "Asset|Function|x|y|zoom" -> the graph is opened with that view -> ready.txt."""
import os
import re
import unreal

L = unreal.WordGameToolsLibrary
ZOOMS = [0.875, 0.75, 0.675, 0.5, 0.375, 0.25]
WIDE, HIGH = 1478, 860
ST = {}


def plan(asset, names):
    """[(asset, function, x, y, zoom, tiles, pixels wide, pixels high)]"""
    bp = unreal.load_asset("/Game/" + asset); out = []
    for g in names:
        p = [(int(a), int(b)) for a, b in re.findall(r"\((-?\d+),\s*(-?\d+)\)\s*$", L.describe_graph(bp, g).replace("\r", ""), re.M)]
        x0, x1, y0, y1 = min(a for a, _ in p) - 60, max(a for a, _ in p) + 330, min(b for _, b in p) - 40, max(b for _, b in p) + 230
        z = next((z for z in ZOOMS if (x1 - x0) * z <= 2 * WIDE and (y1 - y0) * z <= HIGH), ZOOMS[-1])
        w, h = (x1 - x0) * z, (y1 - y0) * z
        out.append((asset, g, x0, int(y0 - 50 / z), z, 1 if w <= WIDE else 2, int(w), int(h) + 60))
    return out


def start(folder):
    eds = unreal.get_editor_subsystem(unreal.AssetEditorSubsystem)

    def tick(_dt):
        f = os.path.join(folder, "ask.txt")
        if not os.path.exists(f):
            return
        try:
            a, g, x, y, z = open(f).read().strip().split("|")
        except ValueError:
            return
        os.remove(f)
        if a == "stop":
            unreal.unregister_slate_post_tick_callback(ST["h"]); return
        bp = unreal.load_asset("/Game/" + a)
        for n in ("WBP_Game", "WBP_RpgBase"):
            eds.close_all_editors_for_asset(unreal.load_asset("/Game/" + n))
        L.set_object_property_from_string(bp, "LastEditedDocuments", '((EditedObjectPath="/Script/Engine.EdGraph\'/Game/%s.%s:%s\'",SavedViewOffset=(X=%s,Y=%s),SavedZoomAmount=%s))' % (a, a, g, x, y, z))
        eds.open_editor_for_assets([bp])
        open(os.path.join(folder, "ready.txt"), "w").write("%s %s" % (a, g))
    ST["h"] = unreal.register_slate_post_tick_callback(tick)
