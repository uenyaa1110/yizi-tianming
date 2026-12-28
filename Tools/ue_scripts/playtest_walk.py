"""Feel tests for walking (held keys, taps, corners, pushing, losing the keyboard). They need real time, so they run over many
frames: start(n) while an own play session is running, later read RESULT. LevelTick is called here when the window is not drawn."""
import traceback
import unreal
import playtest_rpg as P
from playtest import Report, one, prop, xy, rc, click

RESULT = {"done": False}
D = {"W": (0.0, -80.0), "S": (0.0, 80.0), "A": (-80.0, 0.0), "D": (80.0, 0.0)}


def press(l, k):
    l.call_method("PressDir", D[k])


def release(l, k):
    l.call_method("ReleaseDir", D[k])


def gx(l):
    """Where the player is drawn."""
    p, g = P.me(l), prop(l, "Glide")
    return p[0] + g.x, p[1] + g.y


def solid(l):
    s = set()
    for p in ("L_Block", "L_Fill", "L_Hazard", "L_Push", "L_Word", "L_Monster", "L_Npc", "L_Stele"):
        s |= P.cells(l, p)
    return s


def corridor(l, rows, n):
    """A reachable cell with n free cells to its right, then a wall, and a free cell below the last one."""
    s = solid(l)
    ok = lambda r, c: 0 <= r < len(rows) and 0 <= c < len(rows[0]) and rows[r][c] != " " and rc(r, c) not in s
    for r in range(len(rows)):
        for c in range(len(rows[0]) - n - 1):
            if all(ok(r, c + i) for i in range(n + 1)) and rc(r, c + n + 1) in P.cells(l, "L_Block") and ok(r + 1, c + n) and ok(r + 1, c + n - 1) and P.path(l, rc(r, c)) is not None:
                return r, c
    raise RuntimeError("no corridor")


def script(R, n):
    d = P.route(n)
    l = P.fresh(n); P.skip(l)
    step = prop(l, "MoveDelay"); first = prop(l, "FirstRepeat")
    r, c = corridor(l, d["rows"], 5)
    def back():         # a whole route in one frame: do not wait for it to be drawn
        P.go(l, rc(r, c)); g = prop(l, "Glide")
        l.call_method("UpdateLook", (abs(g.x) / 100.0 + abs(g.y) / 100.0,))
    col = lambda: P.me(l)[0] // 80 - c
    back(); yield 0.5
    press(l, "D"); R(col() == 1, "a press moves at once"); R(abs(gx(l)[0] - rc(r, c)[0]) < 1, "and the step is drawn as a slide")
    yield first * 0.6; release(l, "D"); yield 0.4
    R(col() == 1, "a short tap is exactly one step (%d)" % col()); R(abs(prop(l, "Glide").x) < 0.1, "the slide ends in the cell")
    press(l, "D"); release(l, "D"); press(l, "D"); release(l, "D"); yield 0.4
    R(col() == 3, "two very quick taps are two steps (%d)" % col())
    back(); yield 0.5
    seen, t = [], 0.0
    press(l, "D")
    while t < first + step * 2.5:
        seen.append((t, gx(l)[0])); t += (yield 0.0)
    a = [b[1] - q[1] for q, b in zip(seen, seen[1:])]
    R(col() >= 3 and min(a) >= -0.5, "holding walks on, never drawn backwards (%d cells, %d frames, biggest jump %.0f px)" % (col(), len(seen), max(a)))
    yield 1.0
    R(col() == 5, "a wall stops a held key (%d)" % col())
    press(l, "S"); yield 0.05
    R(P.me(l) == rc(r + 1, c + 5), "corner: down is taken at once while right is still held")
    release(l, "S"); release(l, "D"); yield 0.3
    P.go(l, rc(r, c + 5)); press(l, "S"); release(l, "S"); yield 0.3
    back(); yield 0.3
    press(l, "D")
    try:
        l.set_editor_property("LastKeyTime", prop(l, "LastKeyTime") - 5.0); l.set_editor_property("bExpectKeys", True); lost = True
    except Exception:
        lost = False
    yield 0.5
    if not lost:
        release(l, "D"); R(False, "lost key-up not testable: variables are not editable")
    else:
        R(len(prop(l, "HeldDirs")) == 0, "keys are forgotten when their key-up got lost (%d cells)" % col()); l.set_editor_property("bExpectKeys", False)
    back(); yield 0.3
    press(l, "D"); l.call_method("OpenPause"); R(len(prop(l, "HeldDirs")) == 0, "pausing lets go of the keys")
    click(one("PauseStage"), "Btn_Resume")
    yield 0.4; R(col() == 1, "and nobody walks on after it (%d)" % col())
    # the word in hand
    R(P.txt(l, "Txt_Hand") == "", "empty hand slot")
    l.call_method("AddToInventory", ("燈",)); P.select(l, "燈"); yield 0.1
    R(P.txt(l, "Txt_Hand") == "燈" and prop(l, "HandPanel").get_render_opacity() == 1.0, "the selected word is shown big")
    P.slot(l, prop(l, "SelectedIndex")); yield 0.1; R(P.txt(l, "Txt_Hand") == "", "and disappears when put away")
    # from here on the player is set down where the test needs them: this is about drawing and pushing, not about the route
    rows = d["rows"]
    ok = lambda q: 0 <= q[1] // 80 < len(rows) and 0 <= q[0] // 80 < len(rows[0]) and rows[q[1] // 80][q[0] // 80] != " " and q not in solid(l)

    def put(q):
        prop(l, "Tok_Player").slot.set_position(unreal.Vector2D(*q)); l.call_method("UpdatePrompt")
    sides = lambda q: [(k, (q[0] - int(v[0]), q[1] - int(v[1])), (q[0] + int(v[0]), q[1] + int(v[1]))) for k, v in D.items()]
    L = list(prop(l, "Lamps"))
    for w in [w for w in L if w.is_visible()][:1]:
        g = prop(l, "L_Glow").get_child_at(L.index(w)); q = next(a for _k, a, _b in sides(xy(w)) if ok(a))
        put(rc(r, c)); yield 1.2; far = g.get_render_opacity()
        put(q); yield 1.2
        z = w.get_editor_property("render_transform").scale.x
        R(g.get_render_opacity() > 2 * far > 0 and z > 1.15, "a lamp lights up beside the player (%.2f -> %.2f, %.2f x, %d lamps)" % (far, g.get_render_opacity(), z, len(L)))
    hz = [(k, a) for h in P.cells(l, "L_Hazard") for k, a, _b in sides(h) if ok(a)]
    for k, a in hz[:1]:
        put(a); yield 0.3; hp = prop(l, "HP"); press(l, k); yield 2.2
        R(prop(l, "HP") == hp - 1 and len(prop(l, "HeldDirs")) == 0 and P.me(l) == a, "a held key costs one heart at a thorn, not one after the other"); release(l, k)
    for panel in ("L_Push", "L_Word"):
        free = lambda q: ok(q) and rows[q[1] // 80][q[0] // 80] == "."
        for x, k, a, b in [(x, k, a, b) for x in P.cells(l, panel) for k, a, b in sides(x) if ok(a) and free(b)][:1]:
            put(a); yield 0.3
            press(l, k); release(l, k); sh = prop(l, "Shoved")
            R(xy(sh) == b and P.me(l) == x, "%s: pushed one cell (%s)" % (panel, sh.get_name())); yield 0.06
            m = lambda w: w.get_editor_property("render_transform").translation
            t1, t2 = m(sh), m(prop(l, "Tok_Player")); R(abs(t1.x) + abs(t1.y) > 5 and t1 == t2, "it slides together with the player"); yield 0.4
            R(abs(m(sh).x) + abs(m(sh).y) < 0.1, "and ends exactly in its cell")


def throttle(on):
    """The editor draws only a few frames a second in the background, too few to time a tap."""
    unreal.load_object(None, "/Script/UnrealEd.Default__EditorPerformanceSettings").set_editor_property("bThrottleCPUWhenNotForeground", on)


def start(n):
    throttle(False)
    R = Report(); RESULT.update(report=R, done=False)
    gen = script(R, n); st = {"left": 0.0, "dt": 0.0, "first": True, "glide": None}

    def tick(dt):
        try:
            l = one("Stage%d" % n if n else "Rpg")
            if l and not unreal.GameplayStatics.is_game_paused(l):
                if prop(l, "PlayTime") == st["glide"]:      # not drawn, so it does not tick by itself
                    l.call_method("LevelTick", (dt,))
                st["glide"] = prop(l, "PlayTime")
            st["left"] -= dt; st["dt"] += dt
            if st["left"] > 0:
                return
            st["left"] = gen.send(None if st["first"] else st["dt"]) or 0.0
            st["first"], st["dt"] = False, 0.0
            return
        except StopIteration:
            pass
        except Exception:
            R(False, "stopped: " + traceback.format_exc()[-700:])
        unreal.unregister_slate_post_tick_callback(RESULT["handle"]); RESULT["done"] = True
        throttle(True)
    RESULT["handle"] = unreal.register_slate_post_tick_callback(tick)
