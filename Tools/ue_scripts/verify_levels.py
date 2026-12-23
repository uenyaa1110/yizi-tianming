"""Check data/levels_4_5.json without Unreal: structure, then solve each level (walking, pushing stones, combining, filling).
Writes data/solutions.json, which playtest.test_spec_level replays inside the game."""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
D = {"W": (-1, 0), "S": (1, 0), "A": (0, -1), "D": (0, 1)}
BASE = [tuple(x) for x in ("日月明", "人木休", "女子好", "門口問", "相心想", "火火炎", "木喬橋", "金童鐘", "木木林")]


def cells(s):
    dr, dc = (1, 0) if s.get("vertical") else (0, 1)
    return [(s["row"] + dr * i, s["col"] + dc * i) for i in range(len(s["text"]))]


def check(d):
    err, rows = [], d["rows"]
    H, W = len(rows), len(rows[0])
    if any(len(r) != W for r in rows):
        return ["row lengths differ: %s" % [len(r) for r in rows]]
    if not (11 <= H <= 14 and 28 <= W <= 40):
        err.append("size %dx%d" % (H, W))
    known = set(".@G") | set(d["legend"]) | set(d["pickups"]) | set(d["monsters"])
    grid = {(r, c): ch for r in range(H) for c, ch in enumerate(rows[r])}
    err += ["unknown char %r at %s" % (ch, p) for p, ch in grid.items() if ch not in known]
    for ch in "@G":
        if sum(v == ch for v in grid.values()) != 1:
            err.append("need exactly one " + ch)
    lay = lambda p: d["legend"].get(grid.get(p), {}).get("layer")
    err += ["border not solid at %s" % (p,) for p in grid if (p[0] in (0, H - 1) or p[1] in (0, W - 1)) and lay(p) != "block"]
    used = {}
    for i, s in enumerate(d["blanks"] + d["hints"]):
        if i < len(d["blanks"]) and s["text"].count("□") != 1:
            err.append("blank %d needs one □" % i)
        for p in cells(s):
            if grid.get(p) != ".":
                err.append("sentence %r covers %r at %s" % (s["text"], grid.get(p), p))
            if p in used:
                err.append("sentences overlap at %s" % (p,))
            used[p] = s["text"]
    for i, b in enumerate(d["blanks"]):
        err += ["blank %d hides non-terrain %s" % (i, tuple(p)) for p in b.get("hide", []) if lay(tuple(p)) not in ("block", "fill", "hazard", "blink")]
        err += ["blank %d removes missing monster %s" % (i, tuple(p)) for p in b.get("remove_monsters", []) if grid.get(tuple(p)) not in d["monsters"]]
    outs = {}
    for a, b, c in BASE + [tuple(x) for x in d["recipes"]]:
        for k in ((a, b), (b, a)):
            if outs.setdefault(k, c) != c:
                err.append("recipe conflict %s+%s" % k)
    if len([1 for v in grid.values() if v in d["monsters"]]) > 3:
        err.append("more than 3 monsters")
    return err


def solve(d, limit=400000):
    rows = d["rows"]
    grid = {(r, c): ch for r, row in enumerate(rows) for c, ch in enumerate(row)}
    lay = {p: d["legend"][ch]["layer"] for p, ch in grid.items() if ch in d["legend"]}
    block = frozenset(p for p, l in lay.items() if l == "block")
    wet = frozenset(p for p, l in lay.items() if l in ("fill", "hazard"))
    stones0 = frozenset(p for p, l in lay.items() if l == "push")
    picks = {p: d["pickups"][ch] for p, ch in grid.items() if ch in d["pickups"]}
    start = next(p for p, ch in grid.items() if ch == "@")
    goal = next(p for p, ch in grid.items() if ch == "G")
    need = {}
    rec = BASE + [tuple(x) for x in d["recipes"]]
    pool = list(picks.values())
    for i, b in enumerate(d["blanks"]):
        r = next(((a, c) for a, c, o in rec if o == b["answer"] and all(pool.count(x) >= [a, c].count(x) for x in (a, c))), None)
        if r is None:
            return None, "no ingredients for %s" % b["answer"]
        need[i] = r
    blank = {i: cells(b)[b["text"].index("□")] for i, b in enumerate(d["blanks"])}
    blank_cells = set(blank.values())

    def region(p, stones, open_):
        q, seen = deque([p]), {p}
        while q:
            a = q.popleft()
            for v in D.values():
                n = (a[0] + v[0], a[1] + v[1])
                if n in seen or n in stones or ((n in block or n in wet) and n not in open_):
                    continue
                seen.add(n)
                q.append(n)
        return seen

    def settle(p, stones, open_, got, done, log):
        """Pick up and fill everything currently possible (both only ever open things up)."""
        bag_peak = 0
        while True:
            area, moved = region(p, stones, open_), False
            for q in sorted(picks):
                if q not in got and (q in area or any((q[0] + v[0], q[1] + v[1]) in area for v in D.values())):
                    got, moved = got | {q}, True
                    log = log + [["pick", list(q)]]
            for i in range(len(need)):
                if i in done or blank[i] not in area:
                    continue
                have = [picks[q] for q in got]
                for j in done:
                    for x in need[j]:
                        have.remove(x)
                if all(have.count(x) >= list(need[i]).count(x) for x in need[i]):
                    done, moved = done | {i}, True
                    open_ = open_ | {tuple(x) for x in d["blanks"][i].get("hide", [])}
                    log = log + [["fill", i, list(need[i]), d["blanks"][i]["answer"]]]
                    break
            if not moved:
                return area, open_, got, done, log
    q = deque([(start, stones0, frozenset(), frozenset(), frozenset(), [])])
    seen, n = set(), 0
    while q:
        p, stones, open_, got, done, log = q.popleft()
        area, open_, got, done, log = settle(p, stones, open_, got, done, log)
        if len(done) == len(need) and goal in area:
            return log + [["goal", list(goal)]], "solved, %d states, %d pushes" % (n, sum(x[0] == "push" for x in log))
        key = (min(area), stones, open_, got, done)
        if key in seen:
            continue
        seen.add(key)
        n += 1
        if n > limit:
            return None, "search limit"
        for s in stones:
            for k, v in D.items():
                behind, t = (s[0] - v[0], s[1] - v[1]), (s[0] + v[0], s[1] + v[1])
                if behind not in area or t in stones or t in blank_cells or (t in block and t not in open_) or (t in picks and t not in got):
                    continue
                rest = stones - {s}
                if t in wet and t not in open_:
                    q.append((s, rest, open_ | {t}, got, done, log + [["push", list(behind), k]]))
                else:
                    q.append((s, rest | {t}, open_, got, done, log + [["push", list(behind), k]]))
    return None, "unsolvable (%d states)" % n


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.load(open(os.path.join(HERE, "data", "levels_4_5.json"), encoding="utf-8"))
    out, bad = {}, False
    for d in data["levels"]:
        e = check(d)
        log, msg = (None, "skipped") if any("row lengths" in x or "exactly one" in x for x in e) else solve(d)
        print("level", d["id"], d["title"], "%dx%d" % (len(d["rows"]), len(d["rows"][0])), "|", msg)
        for x in e:
            print("   !", x)
        bad |= bool(e) or log is None
        out[d["id"]] = log
    json.dump(out, open(os.path.join(HERE, "data", "solutions.json"), "w", encoding="utf-8"), ensure_ascii=False)
    sys.exit(1 if bad else 0)
