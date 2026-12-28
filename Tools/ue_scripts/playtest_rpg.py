"""Automatic tests for the RPG chapter. Time is advanced by calling LevelTick, so no visible window is needed."""
import json
import os
import unreal
from collections import deque
from playtest import one, click, xy, prop, cells, space, slot, move, rc, Report, open_level, runtime_errors, DIRS

GS = unreal.GameplayStatics
SLOT = "RpgProgress"


def txt(l, n):
    return str(prop(l, n).get_text())


def me(l):
    return xy(prop(l, "Tok_Player"))


def bag(l):
    return [txt(l, "Txt_Slot%d" % i) for i in range(24)]


def fb(l):
    return txt(l, "Txt_Feedback")


def talking(l):
    return prop(l, "DialogPanel").is_visible()


def skip(l):
    """Read a dialogue to its end; returns its pages."""
    out = []
    while talking(l) and len(out) < 30:
        out.append(txt(l, "Txt_DialogText"))
        space(l)
    return out


def tick(l, sec, stop=lambda: False):
    t = 0.0
    while t < sec and not stop():
        l.call_method("LevelTick", (0.05,))
        t += 0.05
    return t


def hearts(l):
    return prop(l, "HP"), prop(l, "MaxHP")


def path(l, goal, near=False):
    solid = set()
    for p in ("L_Block", "L_Fill", "L_Hazard", "L_Push", "L_Word", "L_Monster", "L_Npc", "L_Stele"):
        solid |= cells(l, p)
    w, h = prop(l, "WorldW"), prop(l, "WorldH")
    q, seen = deque([(me(l), "")]), {me(l)}
    while q:
        p, s = q.popleft()
        if p == goal or (near and abs(p[0] - goal[0]) + abs(p[1] - goal[1]) <= 80):
            return s
        for k, (dx, dy) in DIRS.items():
            n = (p[0] + dx, p[1] + dy)
            if n in seen or n in solid or not (0 <= n[0] < w and 0 <= n[1] < h):
                continue
            seen.add(n)
            q.append((n, s + k))
    return None


def go(l, goal, near=False):
    s = path(l, goal, near)
    if s is None:
        raise AssertionError("no path from %s to %s" % (me(l), goal))
    move(l, s)


def select(l, ch):
    if prop(l, "SelectedIndex") >= 0:
        slot(l, prop(l, "SelectedIndex"))
    slot(l, bag(l).index(ch))


def to_menu():
    """Leave whatever map or popup is open."""
    import build_rpg
    if not build_rpg.OWN_PLAY:
        raise RuntimeError("this play session belongs to a player: hands off")
    if one("Clear"):
        c = one("Clear"); click(c, "Btn_NextLevel")
    for n in ["Rpg"] + ["Stage%d" % i for i in range(1, 6)]:
        l = one(n)
        if l:
            skip(l)
            l.call_method("OpenPause"); click(one("PauseStage"), "Btn_PauseMenu")
    if one("Select"):
        click(one("Select"), "Btn_SelectBack")
    if one("RpgTitle"):
        click(one("RpgTitle"), "Btn_RpgBack")
    assert one("Menu") is not None, "not at the menu"


def slot_name(n):
    return "Stage%d" % n if n else SLOT


def reopen(n=0):
    """Open the chapter (0) or level n; it loads its save if there is one."""
    to_menu()
    if n:
        click(one("Menu"), "Btn_Select"); click(one("Select"), "Btn_Card%d" % n)
        return one("Stage%d" % n)
    click(one("Menu"), "Btn_Rpg")
    click(one("RpgTitle"), "Btn_Continue" if GS.does_save_game_exist(SLOT, 0) else "Btn_New")
    return one("Rpg")


def fresh(n=0):
    to_menu()
    GS.delete_game_in_slot(slot_name(n), 0)
    return reopen(n)


def replay(R, d, l=None, stop_before_goal=False):
    """Play the walkthrough of data/rpg_world.json inside the game."""
    rows = d["rows"]
    find = lambda ch: next(rc(r, c) for r, row in enumerate(rows) for c, x in enumerate(row) if x == ch)
    l = l or fresh()
    skip(l)
    mons = [(r, c) for r, row in enumerate(rows) for c, x in enumerate(row) if x in d["monsters"]]
    order = [x for row in rows for x in row if x in d["npcs"]]
    for i, s in enumerate(d["walkthrough"]):
        k = s[0]
        try:
            if k == "pick":
                n = len([x for x in bag(l) if x])
                go(l, rc(s[1], s[2]), True)
                if me(l) != rc(s[1], s[2]) and path(l, rc(s[1], s[2])) is not None:
                    go(l, rc(s[1], s[2]))
                space(l)
                assert len([x for x in bag(l) if x]) == n + 1, "bag did not grow: " + fb(l)
            elif k == "combine":
                select(l, s[1])
                a = prop(l, "SelectedIndex")
                slot(l, next(j for j, x in enumerate(bag(l)) if x == s[2] and j != a))
                assert prop(l, "SelectedIndex") == -1 and "合成" in fb(l) or "字典" in fb(l), fb(l)
            elif k == "split":
                select(l, s[1]); l.call_method("SplitSelected"); assert "拆成" in fb(l), fb(l)
            elif k == "push":
                go(l, rc(s[1], s[2])); move(l, s[3] * s[4])
            elif k in ("fill", "swap"):
                w = prop(l, "Blank_%d" % s[1]); go(l, xy(w)); select(l, s[2]); space(l)
                assert str(w.get_text()) == s[2], fb(l)
            elif k == "take":
                w = prop(l, "Blank_%d" % s[1]); go(l, xy(w)); old = str(w.get_text())
                if prop(l, "SelectedIndex") >= 0:
                    slot(l, prop(l, "SelectedIndex"))
                space(l)
                assert str(w.get_text()) == "\u25a1" and old in bag(l), fb(l)
            elif k in ("talk", "give"):
                go(l, find(s[1]), True)
                if k == "give":
                    select(l, s[2])
                space(l); skip(l)
                j = order.index(s[1])
                if k == "give":
                    assert [str(x) for x in prop(l, "NpcState")][j] == "1", "npc %s did not accept" % s[1]
            elif k == "attack":
                j = mons.index((s[1], s[2])); m = prop(l, "M_%d" % j)
                go(l, xy(m), True); select(l, s[3]); space(l)
                assert not m.is_visible(), fb(l)
                if prop(l, "SelectedIndex") >= 0:
                    slot(l, prop(l, "SelectedIndex"))
            elif k == "save":
                go(l, rc(s[1], s[2]), True); space(l); assert "存檔" in fb(l), fb(l)
            elif k == "goal":
                if stop_before_goal:
                    return l
                go(l, find("G")); space(l); assert talking(l), "epilogue did not start"
                pages = skip(l); c = one("Clear"); assert c is not None and len(pages) == len(d["epilogue"]), pages
        except Exception as e:
            R(False, "step %d %s: %s" % (i, s, str(e)[:200]))
            return l
    R(True, "walkthrough played to the end (%d steps, %d hearts, words %s)" % (len(d["walkthrough"]), prop(l, "MaxHP"), "".join(str(x) for x in prop(l, "Words"))))
    return l


def world(n=0):
    return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "stage_%d.json" % n if n else "rpg_world.json"), encoding="utf-8"))


def route(n):
    """The level data with the verified short route as walkthrough."""
    d = world(n)
    r = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "routes.json"), encoding="utf-8")).get(str(n))
    if r:
        d["walkthrough"] = r
    return d


def test_teaching(R):
    """Level 1 as a newcomer plays it: pick, combine, fill, touch a lamp."""
    d = world(1); l = fresh(1); skip(l)
    where = lambda ch: next(rc(r, c) for r, row in enumerate(d["rows"]) for c, x in enumerate(row) if x in d["pickups"] and d["pickups"][x]["char"] == ch)
    go(l, where("日")); space(l); R("撿到" in fb(l) or "採到" in fb(l), "first word: " + fb(l))
    go(l, where("月")); space(l); R("按 1" in fb(l) and "按 2" in fb(l), "second word: " + fb(l))
    slot(l, 0); slot(l, 1); R("明" in fb(l) and "□" in fb(l), "first combination: " + fb(l))
    slot(l, bag(l).index("明")); go(l, xy(prop(l, "Blank_0"))); space(l); R(str(prop(l, "Blank_0").get_text()) == "明", "filled: " + fb(l))
    seen, tried = set(), 0
    for w in [w for w in prop(l, "Lamps") if w.is_visible()]:
        if path(l, xy(w), True) is None:
            continue
        go(l, xy(w), True); tried += 1
        l.call_method("ShowFeedback", ("", "")); space(l); seen.add(fb(l))
    R(tried > 0 and "" not in seen, "%d lamps answer: %s" % (tried, " / ".join(seen)))
    d = world(2); l = fresh(2); skip(l); g = xy(prop(l, "Door"))
    prop(l, "Tok_Player").slot.set_position(unreal.Vector2D(g[0] + 80, g[1])); space(l); R("站到" in fb(l), "beside the goal lamp: " + fb(l))


def test_tag(R):
    """The tag over the player repeats the word that the player covers."""
    tag = lambda l: str(prop(l, "T_Tip_Space").get_text())

    def at(l, w):
        prop(l, "Tok_Player").slot.set_position(w.slot.get_position()); l.call_method("UpdatePrompt")
        return prop(l, "Tip_Space").is_visible(), tag(l)
    l = fresh(3); skip(l)
    for i in range(len(prop(l, "L_Blank").get_all_children())):
        w = prop(l, "Blank_%d" % i); v, t = at(l, w); R(v and "「%s」" % w.get_text() in t, "level 3 sentence %d: %s" % (i, t))
    n = next(iter(cells(l, "L_Pickup") | cells(l, "L_Source"))); prop(l, "Tok_Player").slot.set_position(unreal.Vector2D(*n)); l.call_method("UpdatePrompt")
    R(tag(l) == "空白鍵", "beside a word: " + tag(l))
    l.call_method("ShowHint"); p = prop(l, "DialogPanel").slot; R(p.get_position().y + p.get_size().y <= 834, "the hint box ends above the slots")
    skip(l)


def test_click(R):
    """Clicks turn the pages of a talk one by one and do nothing else."""
    l = fresh(1); n = 0
    while talking(l) and n < 20:
        l.call_method("ClickOn"); n += 1
    R(n == len(world(1)["prologue"]), "one click per page (%d)" % n)
    p = me(l); l.call_method("ClickOn"); R(not talking(l) and me(l) == p, "a click without a talk does nothing")
    l.call_method("ShowHint"); R(talking(l), "hint opens"); l.call_method("ClickOn"); R(not talking(l), "a click closes the hint")
    l.call_method("OpenPause"); l.call_method("ClickOn"); R(one("PauseStage") is not None, "a click behind the pause window changes nothing"); click(one("PauseStage"), "Btn_Resume")
