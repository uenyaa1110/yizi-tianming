"""Automatic playtests against a running PIE session (v2 levels).
Everything goes through the same Blueprint functions the keyboard and mouse call. One Python call runs within a
single frame, so monsters and flames stand still while a scripted walk happens."""
from collections import deque
import unreal

DIRS = {"W": (0, -80), "S": (0, 80), "A": (-80, 0), "D": (80, 0)}


def one(name):
    for w in unreal.ObjectIterator(unreal.UserWidget):
        if w.get_class().get_name() == "WBP_%s_C" % name and w.is_in_viewport():
            return w
    return None


def click(w, button):
    w.get_editor_property(button).on_clicked.broadcast()


def xy(w):
    p = w.slot.get_position()
    return (round(p.x), round(p.y))


def prop(l, n):
    return l.get_editor_property(n)


def me(l):
    return xy(prop(l, "Tok_Player"))


def cells(l, panel):
    return {xy(c) for c in prop(l, panel).get_all_children() if c.is_visible()}


def slots(l):
    return [str(prop(l, "Txt_Slot%d" % i).get_text()) for i in range(4)]


def feedback(l):
    return str(prop(l, "Txt_Feedback").get_text())


def move(l, keys):
    for k in keys:
        l.call_method("MovePlayer", (float(DIRS[k][0]), float(DIRS[k][1])))


def space(l):
    l.call_method("TryInteract")


def slot(l, i):
    l.call_method("OnSlotClicked", (i,))


def path_to(l, goal, near=False):
    """Shortest walk avoiding everything solid or deadly. near=True stops next to the target."""
    solid = set()
    for p in ("L_Block", "L_Fill", "L_Push", "L_Hazard", "L_Monster"):
        solid |= cells(l, p)
    if prop(l, "L_Blink").is_visible():
        solid |= cells(l, "L_Blink")
    lo = (prop(l, "MinX"), prop(l, "MinY")); hi = (prop(l, "MaxX"), prop(l, "MaxY"))
    start = me(l)
    q, seen = deque([(start, "")]), {start}
    while q:
        p, s = q.popleft()
        if p == goal or (near and abs(p[0] - goal[0]) + abs(p[1] - goal[1]) <= 80):
            return s
        for k, (dx, dy) in DIRS.items():
            n = (p[0] + dx, p[1] + dy)
            if n in seen or n in solid or not (lo[0] <= n[0] <= hi[0] and lo[1] <= n[1] <= hi[1]):
                continue
            seen.add(n)
            q.append((n, s + k))
    return None


def go(l, goal, near=False):
    s = path_to(l, goal, near)
    if s is None:
        raise AssertionError("no path from %s to %s" % (me(l), goal))
    move(l, s)
    return s


def rc(r, c):
    return (c * 80, r * 80)


def pick(l, name):
    w = prop(l, name)
    go(l, xy(w), near=True)
    space(l)
    if w.is_visible():
        raise AssertionError("pickup failed " + name)


def combine(l, a, b, want):
    s = slots(l)
    i = s.index(a)
    j = next(k for k, v in enumerate(s) if v == b and k != i)
    slot(l, i)
    slot(l, j)
    if want not in slots(l):
        raise AssertionError("combine %s+%s gave %s" % (a, b, slots(l)))


def fill(l, blank, char):
    w = prop(l, blank)
    go(l, xy(w))
    slot(l, slots(l).index(char))
    space(l)
    if str(w.get_text()) != char:
        raise AssertionError("fill failed %s: %s" % (blank, feedback(l)))


def flames(l, on):
    """Freeze the flame phase for a scripted walk."""
    prop(l, "L_Blink").set_visibility(unreal.SlateVisibility.HIT_TEST_INVISIBLE if on else unreal.SlateVisibility.HIDDEN)


class Report:
    def __init__(self):
        self.lines = []

    def __call__(self, ok, msg):
        self.lines.append(("PASS " if ok else "FAIL ") + msg)

    def show(self):
        for x in self.lines:
            print(x)
        print("== %d/%d passed" % (sum(x.startswith("PASS") for x in self.lines), len(self.lines)))


def test_menu(R):
    m = one("Menu"); R(m is not None, "menu shown")
    click(m, "Btn_Guide"); i = one("Intro"); R(i is not None, "intro opens")
    click(i, "Btn_Next"); h = one("HowToPlay"); R(h is not None and one("Intro") is None, "intro -> how to play")
    click(h, "Btn_Back"); R(one("HowToPlay") is None, "how to play closes")


def test_level1(R):
    m = one("Menu")
    click(m, "Btn_Start"); l = one("Level1"); R(l is not None, "level 1 starts")
    move(l, "WW"); R(me(l) == (950, 340), "can walk onto the hint sentence")
    move(l, "W"); R(me(l) == (950, 260), "and across it")
    move(l, "W"); R(me(l) == (950, 260), "bounds hold while the door is hidden")
    go(l, (870, 340)); space(l); R("先點選" in feedback(l), "empty-handed on the blank gives a hint")
    pick(l, "Pick_Sun"); pick(l, "Pick_Moon"); R(slots(l)[:2] == ["日", "月"], "pick 日 月")
    slot(l, 0); go(l, (870, 340)); space(l)
    R("不太對" in feedback(l) and slots(l)[0] == "日", "wrong character rejected and kept"); slot(l, 0)
    combine(l, "日", "月", "明"); R(feedback(l) == "合成出「明」", "combine message")
    go(l, (870, 420)); slot(l, 0); space(l)
    R(str(prop(l, "Blank_0").get_text()) == "□", "blank needs standing on it, not beside it"); slot(l, 0)
    fill(l, "Blank_0", "明"); goal = prop(l, "Tok_Goal"); R(goal.is_visible(), "door appears")
    R(not any(xy(w) == xy(goal) for w in prop(l, "WallGroup").get_all_children()), "no wall under the door")
    go(l, (950, 260)); move(l, "W"); R(me(l) == (950, 180) and one("Clear") is None, "stepping on the door does not finish yet")
    R(prop(l, "Tip_Space").is_visible(), "space prompt on the door")
    space(l); c = one("Clear"); R(c is not None, "space on the door clears level 1")
    click(c, "Btn_NextLevel"); R(one("Level2") is not None and one("Level1") is None, "level 2 opens")


def test_level2(R):
    l = one("Level2")
    R(path_to(l, rc(6, 13)) is None, "stream blocks the way")
    go(l, rc(5, 5)); move(l, "DDDDD")
    R(not prop(l, "S_5_6").is_visible() and path_to(l, rc(6, 13)) is not None, "stone pushed into the stream makes a crossing")
    for n in "acbd":
        pick(l, "Pick_" + n)
    R(sorted(slots(l)) == sorted(["火", "火", "木", "喬"]), "four pickups")
    combine(l, "火", "火", "炎"); combine(l, "木", "喬", "橋")
    fill(l, "Blank_0", "炎"); R(len(cells(l, "L_Monster")) == 2, "炎 drives the wolves away, snakes stay")
    R(path_to(l, rc(6, 28)) is None, "river blocks before the bridge")
    fill(l, "Blank_1", "橋"); R(path_to(l, rc(6, 28)) is not None, "橋 bridges the river")
    R(prop(l, "Tok_Goal").is_visible(), "lamp becomes the goal")
    R(path_to(l, rc(3, 33)) is None, "last stream still blocks the lamp")
    go(l, rc(8, 28)); move(l, "DD"); R(path_to(l, rc(3, 33)) is not None, "last stone fills the last stream")
    go(l, rc(3, 33)); space(l); c = one("Clear"); R(c is not None, "lighting the lamp clears level 2")
    click(c, "Btn_NextLevel"); R(one("Level3") is not None, "level 3 opens")


def test_level3(R):
    l = one("Level3")
    R(path_to(l, rc(6, 12)) is None, "fog blocks")
    pick(l, "Pick_m"); pick(l, "Pick_k"); combine(l, "門", "口", "問"); fill(l, "Blank_0", "問")
    R(path_to(l, rc(6, 12)) is not None, "問 clears the fog")
    flames(l, True); R(path_to(l, rc(6, 20)) is None, "burning flames block the corridor")
    flames(l, False); pick(l, "Pick_p"); pick(l, "Pick_q"); combine(l, "相", "心", "想")
    R(path_to(l, rc(6, 29)) is None, "abyss blocks")
    fill(l, "Blank_1", "想"); R(path_to(l, rc(6, 29)) is not None, "想 reveals a path over the abyss")
    pick(l, "Pick_j"); pick(l, "Pick_t"); combine(l, "金", "童", "鐘")
    R(not prop(l, "Tok_Goal").is_visible(), "bell hidden until the sentence is complete")
    fill(l, "Blank_2", "鐘"); R(prop(l, "Tok_Goal").is_visible(), "鐘 makes the bell appear")
    go(l, rc(6, 34)); space(l); c = one("Clear"); R(c is not None, "ringing the bell clears level 3")
    click(c, "Btn_NextLevel"); R(one("Level4") is not None, "level 4 opens")


def test_spec_level(R, n):
    """Replay the solution found by verify_levels.py."""
    import json, os
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    log = json.load(open(os.path.join(here, "solutions.json"), encoding="utf-8"))[str(n)]
    l = one("Level%d" % n)
    if l is None:
        R(False, "level %d missing" % n); return
    for w in prop(l, "L_Monster").get_all_children():     # solving test only: monsters are covered by the live tests
        w.set_visibility(unreal.SlateVisibility.HIDDEN)
    flames(l, False)
    for a in log:
        if a[0] == "pick":
            go(l, rc(*a[1]), near=True); space(l)
        elif a[0] == "push":
            go(l, rc(*a[1])); move(l, a[2])
        elif a[0] == "fill":
            x, y = a[2]; combine(l, x, y, a[3]); fill(l, "Blank_%d" % a[1], a[3])
            R(True, "level %d: %s+%s=%s filled" % (n, x, y, a[3]))
        else:
            R(prop(l, "Tok_Goal").is_visible(), "level %d goal appears" % n); go(l, rc(*a[1])); space(l)
    c = one("Clear"); R(c is not None, "level %d cleared" % n)
    click(c, "Btn_NextLevel")


def test_ending(R):
    test_spec_level(R, 4); test_spec_level(R, 5)
    e = one("Ending"); R(e is not None, "ending shown")
    click(e, "Btn_MainMenu"); R(one("Menu") is not None and one("Ending") is None, "back to menu")


def test_select(R, unlocked):
    click(one("Menu"), "Btn_Select"); s = one("Select"); R(s is not None, "level select opens")
    on = [prop(s, "Btn_Card%d" % i).get_is_enabled() for i in range(1, 6)]
    R(on == [i <= unlocked for i in range(1, 6)], "cards open: %s" % on)
    R([str(prop(s, "Txt_Card%d" % i).get_text()) == "\u9396" for i in range(1, 6)] == [not x for x in on], "locked cards show a lock")
    click(s, "Btn_SelectBack"); R(one("Menu") is not None and one("Select") is None, "select > back to menu")


def game_world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def open_level(name):
    """Jump to a level through the game's own fail > retry flow (test helper)."""
    cls = unreal.load_asset("/Game/WBP_" + name).generated_class()
    if one("Menu"):
        click(one("Menu"), "Btn_Start")
    f = one("Fail")
    if f is None:
        l = next(w for w in (one("Level%d" % i) for i in range(1, 6)) if w)
        l.call_method("Fail", (unreal.Text("test"),))
        f = one("Fail")
    f.call_method("Setup", (unreal.Text("test"), cls))
    click(f, "Btn_Retry")
    return one(name)

def runtime_errors():
    p = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_log_dir() + "The_word_game.log")
    bad = ("Accessed None", "Blueprint Runtime Error", "Infinite loop", "Runaway")
    return [x for x in open(p, encoding="utf-8", errors="replace").read().splitlines() if any(b in x for b in bad)]


# ---- real-time tests: a generator stepped by the editor tick; yield (condition, timeout_seconds) ----
LIVE = {"report": None, "done": True}


def monsters(l):
    return [xy(w) for w in prop(l, "L_Monster").get_all_children()]


def paused():
    return unreal.GameplayStatics.is_game_paused(game_world())


def reason():
    f = one("Fail")
    return str(prop(f, "Txt_FailReason").get_text()) if f else ""


def clear_fog(l):
    pick(l, "Pick_m"); pick(l, "Pick_k"); combine(l, "\u9580", "\u53e3", "\u554f"); fill(l, "Blank_0", "\u554f")


def live_script(R):
    l = open_level("Level2"); start = monsters(l)
    yield (lambda: l.has_keyboard_focus(), 1.0); R(l.has_keyboard_focus(), "level owns the keyboard")
    yield (lambda: all(a != b for a, b in zip(monsters(l)[:4], start[:4])), 3.0)
    R(sum(a != b for a, b in zip(monsters(l), start)) >= 4, "patrolling monsters move on their own")
    go(l, rc(12, 9)); yield (lambda: prop(l, "CamOffset").y < -300, 3.0); R(prop(l, "CamOffset").y < -300, "camera scrolls down with the player")
    l.call_method("OpenPause"); p = one("Pause"); R(p is not None and paused(), "pause menu opens and pauses")
    frozen = monsters(l); yield (lambda: False, 1.3); R(monsters(l) == frozen, "monsters freeze while paused")
    R(p.has_any_user_focus() or p.has_keyboard_focus(), "pause menu owns the keyboard")
    click(p, "Btn_Resume"); R(one("Pause") is None and not paused(), "resume closes the menu")
    yield (lambda: l.has_keyboard_focus() and monsters(l) != frozen, 2.0)
    R(l.has_keyboard_focus(), "keyboard returns to the level after resume"); R(monsters(l) != frozen, "monsters move again")
    l.call_method("OpenPause"); click(one("Pause"), "Btn_Restart"); n = one("Level2")
    R(n is not None and me(n) == rc(6, 2) and not paused(), "pause > restart gives a fresh level"); l = n
    go(l, rc(5, 5)); move(l, "DDDDD"); go(l, rc(5, 23)); 
    yield (lambda: prop(l, "CamOffset").x < -750, 3.0); R(prop(l, "CamOffset").x < -750, "camera scrolls sideways")
    if one("Fail") is None:
        go(l, rc(3, 21))
    yield (lambda: one("Fail") is not None, 8.0); R(reason() != "", "wolf catches the player: " + reason())
    was = me(l); move(l, "W"); R(me(l) == was, "no walking after failing")
    if one("Fail"):
        click(one("Fail"), "Btn_Retry"); l = one("Level2"); R(l is not None and me(l) == rc(6, 2) and slots(l) == [""] * 4, "retry gives a fresh level")
    l = open_level("Level3"); go(l, rc(5, 9)); a = monsters(l)[0]
    yield (lambda: one("Fail") is not None, 5.0); R(reason() != "", "shadow chases and catches: " + reason())
    l = open_level("Level3"); clear_fog(l); phases = set(); go(l, rc(6, 12))
    for _ in range(4):
        b = prop(l, "L_Blink").is_visible(); phases.add(b)
        yield (lambda: prop(l, "L_Blink").is_visible() != b, 2.0)
    R(len(phases) == 2, "flames go on and off"); flames(l, False); move(l, "D")
    yield (lambda: one("Fail") is not None, 3.0); R(reason() != "", "flame burns: " + reason())
    l = open_level("Level3"); clear_fog(l); flames(l, False); go(l, rc(2, 23)); R(one("Fail") is None, "safe beside the abyss")
    move(l, "D"); R(reason() != "", "abyss kills: " + reason())
    click(one("Fail"), "Btn_FailMenu"); R(one("Menu") is not None and one("Level3") is None, "fail > back to menu")
    click(one("Menu"), "Btn_Start"); l = one("Level1"); l.call_method("OpenPause"); click(one("Pause"), "Btn_PauseMenu")
    R(one("Menu") is not None and one("Level1") is None and not paused(), "pause > back to menu")


def run_live():
    R = Report(); LIVE.update(report=R, done=False)
    gen = live_script(R); st = {"wait": None, "left": 0.0}

    def finish(msg=None):
        if msg:
            R(False, msg)
        unreal.unregister_slate_post_tick_callback(LIVE["handle"]); LIVE["done"] = True
        open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + "MCP/live_done.txt", "w").write("done")

    def tick(dt):
        import traceback
        try:
            if st["wait"] is not None:
                st["left"] -= dt
                if not st["wait"]() and st["left"] > 0:
                    return
            st["wait"], st["left"] = next(gen)
        except StopIteration:
            finish()
        except Exception:
            finish("stopped: " + traceback.format_exc()[-600:])
    LIVE["handle"] = unreal.register_slate_post_tick_callback(tick)
