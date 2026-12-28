"""Pictures of every map in an own play session, for reviews. start() while playing; read DONE later. Files: Saved/Screenshots/WindowsEditor."""
import traceback
import unreal
import playtest_rpg as P
from playtest import one, prop, xy, click

DONE = {"log": [], "done": False}


def shots():
    snap = lambda n: (DONE["log"].append(n), unreal.SystemLibrary.execute_console_command(one("Menu") or one("Select") or one("RpgTitle") or next(w for w in (one(x) for x in ["Rpg"] + ["Stage%d" % i for i in range(1, 6)]) if w), "shot showui"))
    yield 1.0
    snap("menu"); yield 0.6
    for n in range(6):
        d = P.route(n)
        l = P.fresh(n); P.skip(l); yield 4.2          # the area name has faded
        snap("map%d start" % n); yield 0.6
        l.call_method("ShowHint"); yield 0.4
        snap("map%d hint" % n); yield 0.6
        P.skip(l)
        for i, share in enumerate((0.4, 0.75)):       # further into the level, along the verified route
            e = dict(d); e["walkthrough"] = d["walkthrough"][:int(len(d["walkthrough"]) * share)]
            l = P.fresh(n); R = P.Report(); P.replay(R, e, l)
            g = prop(l, "Glide"); l.call_method("UpdateLook", (abs(g.x) / 100.0 + abs(g.y) / 100.0,)); l.call_method("UpdateCamera", (0.0, 0.0)); yield 4.2
            snap("map%d %d%%" % (n, share * 100)); yield 0.6
    P.to_menu()


def start():
    DONE.update(log=[], done=False); g = shots(); st = {"t": 0.0}

    def tick(dt):
        st["t"] -= dt
        if st["t"] > 0:
            return
        try:
            st["t"] = next(g); return
        except StopIteration:
            pass
        except Exception:
            DONE["log"].append(traceback.format_exc()[-600:])
        unreal.unregister_slate_post_tick_callback(DONE["h"]); DONE["done"] = True
    DONE["h"] = unreal.register_slate_post_tick_callback(tick)
