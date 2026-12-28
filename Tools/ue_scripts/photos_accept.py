"""Pictures of all five portraits in the dialog box, as they appear in the chapter."""
import traceback
import unreal
import playtest_rpg as P
from playtest import one

DONE = {"log": [], "done": False}


def shots():
    d = P.world(0); l = P.fresh(0); P.skip(l); yield 4.2
    for q in d["npcs"].values():
        l.call_method("StartDialog", (q["name"], q["talk"][0], int(q["portrait"][3:]) - 1)); yield 0.5
        DONE["log"].append(q["name"]); unreal.SystemLibrary.execute_console_command(l, "shot showui"); yield 0.6
        l.call_method("ClickOn")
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
