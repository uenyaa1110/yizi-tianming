"""Check data/rpg_world.json without Unreal: structure, then replay its walkthrough step by step."""
import json
import os
import sys
from collections import deque, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
D = {"W": (-1, 0), "S": (1, 0), "A": (0, -1), "D": (0, 1)}


def cells(s):
    dr, dc = (1, 0) if s.get("vertical") else (0, 1)
    return [(s["row"] + dr * i, s["col"] + dc * i) for i in range(len(s["text"]))]


def structure(d):
    err, rows = [], d["rows"]
    if len({len(r) for r in rows}) != 1:
        return ["row lengths differ: %s" % [(i, len(r)) for i, r in enumerate(rows) if len(r) != len(rows[0])]]
    g = {(r, c): ch for r, row in enumerate(rows) for c, ch in enumerate(row)}
    lay = lambda p: d["legend"].get(g.get(p, " "), {}).get("layer")
    known = set(" .@GC") | set(d["legend"]) | set(d["pickups"]) | set(d["monsters"]) | set(d["npcs"])
    err += ["unknown %r at %s" % (ch, p) for p, ch in g.items() if ch not in known]
    dup = [k for a, b in (("legend", "pickups"), ("legend", "monsters"), ("legend", "npcs"), ("pickups", "monsters"), ("pickups", "npcs"), ("monsters", "npcs")) for k in set(d[a]) & set(d[b])]
    err += ["key used twice: %s" % k for k in dup]
    cnt = Counter(g.values())
    err += ["need exactly one %s, have %d" % (k, cnt[k]) for k in ["@", "G"] + list(d["npcs"]) if cnt[k] != 1]
    for p, ch in g.items():
        if ch != " " and lay(p) != "block":
            if any(g.get((p[0] + v[0], p[1] + v[1]), " ") == " " for v in D.values()):
                err.append("open cell touches the void at %s (%s)" % (p, ch))
    used = {}
    for i, s in enumerate(d["blanks"] + d["hints"]):
        if i < len(d["blanks"]) and s["text"].count("□") != 1:
            err.append("blank %d needs one □" % i)
        for p in cells(s):
            if g.get(p) != ".":
                err.append("sentence %r covers %r at %s" % (s["text"], g.get(p), p))
            if p in used:
                err.append("sentences overlap at %s" % (p,))
            used[p] = 1
    for tag, eff in [("blank %d %s" % (i, o["answer"]), o) for i, b in enumerate(d["blanks"]) for o in b["options"]] + [("npc " + k, n) for k, n in d["npcs"].items()]:
        err += ["%s hides non-terrain %s" % (tag, p) for p in eff.get("hide", []) if lay(tuple(p)) not in ("block", "fill", "hazard")]
    out = {}
    for a, b, c in d["recipes"]:
        for k in ((a, b), (b, a)):
            if out.setdefault(k, c) != c:
                err.append("recipe conflict %s+%s" % k)
    for p, ch in g.items():
        if ch not in " " and not any(q["rect"][0] <= p[0] <= q["rect"][2] and q["rect"][1] <= p[1] <= q["rect"][3] for q in d["regions"]):
            err.append("cell %s in no region" % (p,))
            break
    err.append("INFO %d cells, %d block, size %dx%d, %s" % (sum(ch != " " for ch in g.values()), sum(lay(p) == "block" for p in g), len(rows), len(rows[0]), dict(
        npc=len(d["npcs"]), blanks=len(d["blanks"]), monsters=sum(cnt[k] for k in d["monsters"]), steles=cnt["C"], recipes=len(d["recipes"]))))
    return err


def replay(d):
    rows = d["rows"]
    g = {(r, c): ch for r, row in enumerate(rows) for c, ch in enumerate(row)}
    lay = {p: d["legend"][ch]["layer"] for p, ch in g.items() if ch in d["legend"]}
    solid = {p for p, l in lay.items() if l in ("block", "fill", "hazard")} | {p for p, ch in g.items() if ch == " " or ch in d["npcs"] or ch == "C"}
    stones = {p for p, l in lay.items() if l == "push"}
    wet = {p for p, l in lay.items() if l in ("fill", "hazard")}
    picks = {p: d["pickups"][ch] for p, ch in g.items() if ch in d["pickups"]}
    npc = {ch: p for p, ch in g.items() if ch in d["npcs"]}
    mons = {p: d["monsters"][ch] for p, ch in g.items() if ch in d["monsters"]}
    pos = next(p for p, ch in g.items() if ch == "@")
    rec = {}
    for a, b, c in d["recipes"]:
        rec[(a, b)] = rec[(b, a)] = c
    parts = {c: (a, b) for a, b, c in d["recipes"]}
    bag, met, done, notes = Counter(), set(), set(), []

    def area(p):
        q, seen = deque([p]), {p}
        while q:
            a = q.popleft()
            for v in D.values():
                n = (a[0] + v[0], a[1] + v[1])
                if n not in seen and n not in solid and n not in stones and n in g:
                    seen.add(n)
                    q.append(n)
        return seen

    def reach(t, near=True):
        a = area(pos)
        if t in a:
            return t
        if near:
            for v in D.values():
                n = (t[0] + v[0], t[1] + v[1])
                if n in a:
                    return n
        return None
    for i, s in enumerate(d["walkthrough"]):
        k = s[0]
        fail = lambda m: "step %d %s: %s (at %s, bag %s)" % (i, s, m, pos, dict(+bag))
        if k == "pick":
            p = (s[1], s[2])
            if p not in picks:
                return fail("no pickup there"), notes
            r = reach(p)
            if r is None:
                return fail("unreachable"), notes
            pos = r
            bag[picks[p]["char"]] += 1
            if not picks[p].get("infinite"):
                del picks[p]
        elif k == "combine":
            c = rec.get((s[1], s[2]))
            bag[s[1]] -= 1; bag[s[2]] -= 1
            if c is None or min(bag[s[1]], bag[s[2]]) < 0:
                return fail("cannot combine"), notes
            bag[c] += 1
        elif k == "split":
            if bag[s[1]] < 1 or s[1] not in parts:
                return fail("cannot split"), notes
            bag[s[1]] -= 1
            for x in parts[s[1]]:
                bag[x] += 1
        elif k == "push":
            r = reach((s[1], s[2]), False)
            if r is None:
                return fail("cannot stand there"), notes
            pos, v = r, D[s[3]]
            for _ in range(s[4]):
                n = (pos[0] + v[0], pos[1] + v[1])
                if n in stones:
                    t = (n[0] + v[0], n[1] + v[1])
                    stones.discard(n)
                    if t in wet and t in solid:
                        solid.discard(t)
                    elif t in solid or t in stones or t in picks:
                        return fail("stone blocked at %s" % (t,)), notes
                    else:
                        stones.add(t)
                elif n in solid:
                    return fail("walk blocked at %s" % (n,)), notes
                pos = n
        elif k == "fill":
            b = d["blanks"][s[1]]
            o = next((o for o in b["options"] if o["answer"] == s[2]), None)
            t = cells(b)[b["text"].index("□")]
            if o is None or bag[s[2]] < 1 or reach(t, False) is None:
                return fail("cannot fill (option %s, reachable %s)" % (o is not None, reach(t, False))), notes
            pos = t
            bag[s[2]] -= 1
            before = len(area(pos))
            solid -= {tuple(p) for p in o.get("hide", [])}
            notes.append("fill %d %s opens %d cells" % (s[1], s[2], len(area(pos)) - before))
        elif k in ("talk", "give"):
            r = reach(npc[s[1]])
            n = d["npcs"][s[1]]
            if r is None:
                return fail("npc unreachable"), notes
            pos = r
            if k == "talk" and n.get("want"):
                met.add(s[1])
                continue
            if k == "give":
                if n.get("want") != s[2] or bag[s[2]] < 1:
                    return fail("npc wants %r" % n.get("want")), notes
                bag[s[2]] -= 1
            if s[1] not in done:
                done.add(s[1])
                if n.get("give"):
                    bag[n["give"]] += 1
                before = len(area(pos))
                solid -= {tuple(p) for p in n.get("hide", [])}
                notes.append("npc %s done, opens %d cells, gives %r" % (s[1], len(area(pos)) - before, n.get("give", "")))
        elif k == "attack":
            p = (s[1], s[2])
            if p not in mons or s[3] not in mons[p].get("weak", []) or bag[s[3]] < 1 or reach(p) is None:
                return fail("cannot attack"), notes
            pos = reach(p)
            if mons[p].get("drop"):
                bag[mons[p]["drop"]] += 1
            del mons[p]
        elif k == "save":
            r = reach((s[1], s[2]))
            if r is None or g[(s[1], s[2])] != "C":
                return fail("no stele / unreachable"), notes
            pos = r
        elif k == "goal":
            t = next(p for p, ch in g.items() if ch == "G")
            if reach(t, False) is None:
                return fail("goal unreachable"), notes
            notes.append("left over: %s" % dict(+bag))
            start = next(p for p, ch in g.items() if ch == "@")
            return "OK, %d steps" % (i + 1), notes
    return "walkthrough never reaches the goal", notes


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.load(open(os.path.join(HERE, "data", "rpg_world.json"), encoding="utf-8"))
    for x in structure(data):
        print(" ", x)
    msg, notes = replay(data)
    print("walkthrough:", msg)
    for x in notes:
        print("   -", x)
