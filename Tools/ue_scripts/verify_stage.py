"""Check data/stage_N.json without Unreal:  python verify_stage.py 1 2 3
1. structure  2. replay of the walkthrough  3. exhaustive search over every order of filling / swapping / quests:
no reachable state may be a dead end. Words count as their atoms, because every combined word can be split again.
Stones: each stone is considered alone from its first place (R puts all stones back, filled cells stay filled)."""
import json
import os
import sys
from collections import deque, Counter
from verify_rpg import cells, D, structure

HERE = os.path.dirname(os.path.abspath(__file__))
add = lambda p, v: (p[0] + v[0], p[1] + v[1])


class World:
    def __init__(s, d):
        s.d = d
        s.g = {(r, c): ch for r, row in enumerate(d["rows"]) for c, ch in enumerate(row)}
        s.lay = {p: d["legend"][ch]["layer"] for p, ch in s.g.items() if ch in d["legend"]}
        s.npc = {ch: p for p, ch in s.g.items() if ch in d["npcs"]}
        s.wall = {p for p, l in s.lay.items() if l in ("block", "fill", "hazard")} | {p for p, ch in s.g.items() if ch == " " or ch == "C"} | set(s.npc.values())
        s.wet = {p for p, l in s.lay.items() if l in ("fill", "hazard")}
        s.stones = [p for p, l in s.lay.items() if l == "push"]
        s.tiles = {p: d["legend"][s.g[p]]["char"] for p, l in s.lay.items() if l == "word"}
        s.picks = {p: d["pickups"][ch] for p, ch in s.g.items() if ch in d["pickups"]}
        s.mons = {p: d["monsters"][ch] for p, ch in s.g.items() if ch in d["monsters"]}
        s.start = next(p for p, ch in s.g.items() if ch == "@")
        s.goal = next(p for p, ch in s.g.items() if ch == "G")
        s.blank = [cells(b)[b["text"].index("□")] for b in d["blanks"]]
        s.parts = {}
        for a, b, c in d["recipes"]:
            s.parts.setdefault(c, (a, b))
        s.rec = {}
        for a, b, c in d["recipes"]:
            s.rec[(a, b)] = s.rec[(b, a)] = c

    def atoms(s, w):
        if w in s.parts:
            return s.atoms(s.parts[w][0]) + s.atoms(s.parts[w][1])
        return Counter([w])

    def option(s, i, w):
        return next((o for o in s.d["blanks"][i]["options"] if o["answer"] == w), None)

    def solid(s, words, npcs, filled):
        """words[i] = what blank i shows now ('' = empty)."""
        out = s.wall - filled
        for i, w in enumerate(words):
            o = s.option(i, w) if w else None
            if o:
                out = out - {tuple(p) for p in o.get("hide", [])}
        for k in npcs:
            out = out - {tuple(p) for p in s.d["npcs"][k].get("hide", [])}
        return out

    def area(s, p, solid, stones):
        q, seen = deque([p]), {p}
        while q:
            a = q.popleft()
            for v in D.values():
                n = add(a, v)
                if n in seen or n in solid or n in stones or n not in s.g:
                    continue
                seen.add(n)
                q.append(n)
        return seen

    def fillable(s, p, solid):
        """Wet cells some single stone can be pushed into from here, the other stones at their first places."""
        out = set()
        for st in s.stones:
            rest = frozenset(s.stones) - {st}
            q, seen = deque([(st, p)]), set()
            while q:
                x, me = q.popleft()
                a = s.area(me, solid, rest | {x})
                key = (x, min(a))
                if key in seen:
                    continue
                seen.add(key)
                for v in D.values():
                    if add(x, (-v[0], -v[1])) not in a:
                        continue
                    t = add(x, v)
                    if t in s.wet and t in solid:
                        out.add(t)
                    elif t in solid or t in rest or t not in s.g or t in s.picks or t in s.blank:
                        continue
                    else:
                        q.append((t, x))
        return out


class Fast:
    """Same rules as World on bit masks (one bit per cell), so a flood fill takes microseconds."""

    def __init__(s, d):
        w = s.w = World(d)
        s.W = len(d["rows"][0]) + 2
        s.bit = lambda p: 1 << ((p[0] + 1) * s.W + p[1] + 1)
        s.mask = lambda ps: sum(s.bit(p) for p in set(ps))
        s.free0 = s.mask(p for p in w.g if p not in w.wall)
        s.wet, s.stones = s.mask(w.wet), [s.bit(p) for p in w.stones]
        s.allst = s.mask(w.stones) | s.mask(w.tiles)
        s.static = s.mask(w.stones) | s.mask(w.picks)
        s.capped = 0
        s.noroll = s.mask(w.picks) | s.mask(w.blank) | s.mask(w.tiles)
        s.opt = [{o["answer"]: s.mask(tuple(q) for q in o.get("hide", [])) for o in b["options"]} for b in d["blanks"]]
        s.nhide = {k: s.mask(tuple(q) for q in d["npcs"][k].get("hide", [])) for k in w.npc}
        s.memo = {}

    def near(s, p):
        b = s.bit(p)
        return b | b << 1 | b >> 1 | b << s.W | b >> s.W

    def free(s, words, npcs, filled):
        m = s.free0 | filled
        for i, x in enumerate(words):
            if x:
                m |= s.opt[i].get(x, 0)
        for k in npcs:
            m |= s.nhide[k]
        return m

    def flood(s, seed, free):
        W = s.W
        seed &= free
        while True:
            n = (seed | seed << 1 | seed >> 1 | seed << W | seed >> W) & free
            if n == seed:
                return n
            seed = n

    def fillable(s, area, free):
        key = (area & -area, free)
        if key in s.memo:
            return s.memo[key]
        out, W = 0, s.W
        if s.wet & ~free:
            for st in s.stones:
                open_ = free & ~(s.allst & ~st)
                q, seen = deque([(st, area)]), set()
                while q:
                    x, me = q.popleft()
                    a = s.flood(me, open_ & ~x)
                    k = (x, a & -a)
                    if k in seen:
                        continue
                    seen.add(k)
                    for to, back in ((x << 1, x >> 1), (x >> 1, x << 1), (x << W, x >> W), (x >> W, x << W)):
                        if not back & a:
                            continue
                        if to & s.wet & ~free:
                            out |= to
                        elif to & open_ and not to & s.noroll:
                            q.append((to, x))
        s.memo[key] = out
        return out

    def pushable(s, i, area, free, limit=250000):
        """Answers of push blank i that can be pushed in from the first tile positions (4 nearest tiles, 10 cells around)."""
        w, W = s.w, s.W
        r0, c0 = w.blank[i]
        win = s.mask(p for p in w.g if abs(p[0] - r0) <= 10 and abs(p[1] - c0) <= 13)
        dist, q = {(r0, c0): 0}, deque([(r0, c0)])      # walking distance: a tile behind a wall is no candidate
        while q:
            x = q.popleft()
            for v in D.values():
                y = add(x, v)
                if y not in dist and y in w.g and s.bit(y) & free:
                    dist[y] = dist[x] + 1
                    q.append(y)
        near = sorted((dist[p], p) for p in w.tiles if p in dist)[:4]
        mine = tuple(sorted((s.bit(p), w.tiles[p]) for _d, p in near))
        fixed = s.static | s.mask(set(w.tiles) - {p for _d, p in near})
        open_ = free & win & ~fixed
        key = ("push", i, open_, area & open_)
        if key in s.memo:
            return s.memo[key]
        want = {o["answer"] for o in w.d["blanks"][i]["options"]}
        target, others = s.bit(w.blank[i]), s.mask(w.blank) & ~s.bit(w.blank[i])
        found, q, seen = {}, deque([(mine, area & open_, 0)]), set()
        while q and set(found) != want:
            tiles, me, n = q.popleft()
            occ = 0
            for b, _c in tiles:
                occ |= b
            a = s.flood(me, open_ & ~occ)
            k = (tiles, a & -a)
            if k in seen:
                continue
            seen.add(k)
            if len(seen) > limit:
                s.capped += 1
                break
            for j, (x, ch) in enumerate(tiles):
                for to, back in ((x << 1, x >> 1), (x >> 1, x << 1), (x << W, x >> W), (x >> W, x << W)):
                    if not back & a:
                        continue
                    rest = tiles[:j] + tiles[j + 1:]
                    if to & occ:
                        h = next(h for h, q_ in enumerate(rest) if q_[0] == to)
                        c = w.rec.get((ch, rest[h][1]))
                        if c:
                            q.append((tuple(sorted(rest[:h] + ((to, c),) + rest[h + 1:])), x, n + 1))
                    elif to == target:
                        if ch in want:
                            found.setdefault(ch, n + 1)
                    elif to & open_ and not to & others:
                        q.append((tuple(sorted(rest + ((to, ch),))), x, n + 1))
        s.memo[key] = found
        return found


def search(d, forbid=None, limit=150000, forget=False, stones_pass=False):
    # forget: at any moment the player may stand there without a single endless word in the backpack
    """Returns (number of states, dead end states, fewest decisions to the goal or None)."""
    F = Fast(d)
    w = F.w
    finite = [(F.near(p), p, w.atoms(v["char"])) for p, v in w.picks.items() if not v.get("infinite")]
    endless = [(F.near(p), frozenset(w.atoms(v["char"]))) for p, v in w.picks.items() if v.get("infinite")]
    drops = [(F.near(p), p, w.atoms(m["drop"]), [w.atoms(x) for x in m["weak"]]) for p, m in w.mons.items() if m.get("drop")]
    npc = {k: (F.near(p), d["npcs"][k]) for k, p in w.npc.items()}
    blank = [F.bit(p) for p in w.blank]
    atoms = {x: w.atoms(x) for b in d["blanks"] for x in [o["answer"] for o in b["options"]] + [b.get("start", "")] if x}
    atoms.update({n.get(k): w.atoms(n[k]) for _m, n in npc.values() for k in ("want", "give") if n.get(k)})
    goal, stones = F.bit(w.goal), 0 if stones_pass else F.allst

    def bag(words, npcs, got):
        b = Counter()
        for _m, p, a in finite:
            if p in got:
                b.update(a)
        for _m, p, a, _k in drops:
            if p in got:
                b.update(a)
        for k in npcs:
            n = npc[k][1]
            if n.get("give"):
                b.update(atoms[n["give"]])
            if n.get("want"):
                b.subtract(atoms[n["want"]])
        for i, x in enumerate(words):
            if d["blanks"][i].get("start"):
                b.update(atoms[d["blanks"][i]["start"]])
            if x and not d["blanks"][i].get("push"):
                b.subtract(atoms[x])
        return b

    can = lambda b, inf, need: all(k in inf or b[k] >= n for k, n in need.items())

    def close(seed, words, npcs, filled, got, inf):
        while True:
            free = F.free(words, npcs, filled)
            a = F.flood(seed, free & ~stones)
            n2 = npcs | {k for k, (m, n) in npc.items() if m & a and not n.get("want")}
            f2 = filled | (F.fillable(a, free) if F.allst else 0)
            g2 = got | {p for m, p, _a in finite if m & a}
            i2 = inf.union(*[x for m, x in endless if m & a])
            b = bag(words, n2, g2)
            g2 = g2 | {p for m, p, _a, weak in drops if m & a and any(can(b, i2, x) for x in weak)}
            if (n2, f2, g2, i2) == (npcs, filled, got, inf):
                return (a, words, npcs, filled, got, inf)
            npcs, filled, got, inf = n2, f2, g2, i2
    f = frozenset
    s0 = close(F.bit(w.start), tuple(b.get("start", "") for b in d["blanks"]), f(), 0, f(), f())
    nxt, dist = {}, {s0: 0}
    q = deque([s0])
    while q:
        st = q.popleft()
        a, words, npcs, filled, got, inf = st
        b = bag(words, npcs, got)
        nxt[st] = []
        out = [close(a, words, npcs, filled, got, f())] if forget and inf else []
        for i, q_ in enumerate(d["blanks"]):
            if i == forbid or (words[i] and not q_.get("swap")):
                continue
            put = lambda x: words[:i] + (x,) + words[i + 1:]
            if q_.get("push"):
                wit = WITNESS.get(i)
                if wit and F.bit(wit[0]) & a and len(q_["options"]) == 1:
                    found = [wit[1]]
                else:
                    found = F.pushable(i, a, F.free(words, npcs, filled))
                for x in found:
                    out.append(close(a, put(x), npcs, filled, got, inf))
                continue
            if not blank[i] & a:
                continue
            if q_.get("borrow") and words[i]:
                out.append(close(blank[i], put(""), npcs, filled, got, inf))
            for o in q_["options"]:
                if o["answer"] != words[i] and can(b, inf, atoms[o["answer"]]):
                    out.append(close(blank[i], words[:i] + (o["answer"],) + words[i + 1:], npcs, filled, got, inf))
        for k, (m, n) in npc.items():
            if n.get("want") and k not in npcs and m & a and can(b, inf, atoms[n["want"]]):
                out.append(close(a, words, npcs | {k}, filled, got, inf))
        for n in out:
            nxt[st].append(n)
            if n not in dist:
                dist[n] = dist[st] + 1
                q.append(n)
        if len(dist) > limit:
            return len(dist), None, None
    if F.capped:
        print("  ! push search was cut off %d times" % F.capped)
    good = {s for s in dist if s[0] & goal}
    best = min((dist[s] for s in good), default=None)
    back = {}
    for s, ns in nxt.items():
        for n in ns:
            back.setdefault(n, []).append(s)
    q = deque(good)
    while q:
        for p in back.get(q.popleft(), []):
            if p not in good:
                good.add(p)
                q.append(p)
    return len(dist), [s for s in dist if s not in good], best


WITNESS = {}     # push blank -> (where the player stood before its first push, answer): proven by the walkthrough


def replay(d):
    WITNESS.clear()
    w = World(d)
    pos, words = w.start, [b.get("start", "") for b in d["blanks"]]
    npcs, filled, stones, picks, mons = set(), set(), set(w.stones), dict(w.picks), dict(w.mons)
    bag, walked, acts, tiles, order = Counter(), 0, 0, dict(w.tiles), []
    first, d_wit = None, {}

    def path(t, near=True):
        solid = w.solid(words, npcs, filled)
        q, seen = deque([(pos, 0)]), {pos}
        while q:
            p, n = q.popleft()
            if p == t or (near and abs(p[0] - t[0]) + abs(p[1] - t[1]) == 1):
                return p, n
            for v in D.values():
                x = add(p, v)
                if x not in seen and x in w.g and x not in solid and x not in stones and x not in tiles:
                    seen.add(x)
                    q.append((x, n + 1))
        return None
    for i, s in enumerate(d["walkthrough"]):
        k = s[0]
        bad = lambda m: "step %d %s: %s (at %s, bag %s)" % (i, s, m, pos, dict(+bag))
        target = {"pick": lambda: (s[1], s[2]), "push": lambda: (s[1], s[2]), "fill": lambda: w.blank[s[1]], "swap": lambda: w.blank[s[1]], "take": lambda: w.blank[s[1]], "talk": lambda: w.npc[s[1]],
                  "give": lambda: w.npc[s[1]], "attack": lambda: (s[1], s[2]), "save": lambda: (s[1], s[2]), "goal": lambda: w.goal}.get(k)
        if target:
            r = path(target(), k not in ("push", "fill", "swap", "take", "goal"))
            if r is None:
                return bad("unreachable"), 0, 0
            pos, n = r
            walked += n
        acts += 1
        if k == "pick":
            p = (s[1], s[2])
            if p not in picks:
                return bad("no pickup there"), 0, 0
            bag[picks[p]["char"]] += 1
            if not picks[p].get("infinite"):
                del picks[p]
        elif k == "combine":
            c = w.rec.get((s[1], s[2]))
            bag[s[1]] -= 1; bag[s[2]] -= 1
            if c is None or min(bag[s[1]], bag[s[2]]) < 0:
                return bad("cannot combine"), 0, 0
            bag[c] += 1
        elif k == "split":
            if bag[s[1]] < 1 or s[1] not in w.parts:
                return bad("cannot split"), 0, 0
            bag[s[1]] -= 1
            for x in w.parts[s[1]]:
                bag[x] += 1
        elif k == "push":
            v = D[s[3]]
            solid = w.solid(words, npcs, filled)
            for _ in range(s[4]):
                n = add(pos, v)
                if n in tiles:
                    first = first or pos
                    t, ch = add(n, v), tiles[n]
                    j = w.blank.index(t) if t in w.blank else None
                    if t in tiles:
                        c = w.rec.get((ch, tiles[t]))
                        if not c:
                            return bad("tiles %s %s do not combine" % (ch, tiles[t])), 0, 0
                        tiles[t] = c
                    elif j is not None:
                        if not d["blanks"][j].get("push") or words[j] or w.option(j, ch) is None:
                            return bad("blank %d refuses the tile %s" % (j, ch)), 0, 0
                        words[j] = ch
                        order.append(j)
                        d_wit[j], first = (first, ch), None
                        solid = w.solid(words, npcs, filled)
                    elif t in solid or t in stones or t in picks or t in mons:
                        return bad("tile blocked at %s" % (t,)), 0, 0
                    else:
                        tiles[t] = ch
                    del tiles[n]
                elif n in stones:
                    t = add(n, v)
                    if t in w.wet and t in solid:
                        filled.add(t); stones.discard(n)
                        solid = w.solid(words, npcs, filled)
                    elif t in solid or t in stones or t in picks or t in w.blank or t in mons or t in tiles:
                        return bad("stone blocked at %s" % (t,)), 0, 0
                    else:
                        stones.discard(n); stones.add(t)
                elif n in solid:
                    return bad("walk blocked at %s" % (n,)), 0, 0
                pos = n
                walked += 1
        elif k in ("fill", "swap"):
            j, x = s[1], s[2]
            if d["blanks"][j].get("push") or bag[x] < 1 or w.option(j, x) is None or (words[j] and not d["blanks"][j].get("swap")):
                return bad("cannot put this word"), 0, 0
            bag[x] -= 1
            if words[j]:
                bag[words[j]] += 1
            words[j] = x
            if w.option(j, x).get("solves", True):
                order.append(j)
        elif k == "take":
            j = s[1]
            if not d["blanks"][j].get("borrow") or not words[j]:
                return bad("nothing to take back"), 0, 0
            bag[words[j]] += 1
            words[j] = ""
        elif k in ("talk", "give"):
            n = d["npcs"][s[1]]
            if k == "give":
                if n.get("want") != s[2] or bag[s[2]] < 1:
                    return bad("npc wants %r" % n.get("want")), 0, 0
                bag[s[2]] -= 1
            if (k == "give" or not n.get("want")) and s[1] not in npcs:
                npcs.add(s[1])
                if n.get("give"):
                    bag[n["give"]] += 1
        elif k == "attack":
            p = (s[1], s[2])
            if p not in mons or s[3] not in mons[p].get("weak", []) or bag[s[3]] < 1:
                return bad("cannot attack"), 0, 0
            if mons[p].get("drop"):
                bag[mons[p]["drop"]] += 1
            del mons[p]
        elif k == "save" and w.g[(s[1], s[2])] != "C":
            return bad("no stele"), 0, 0
        elif k == "goal":
            d["hint_order"] = list(dict.fromkeys(order))
            WITNESS.update(d_wit)
            return "OK", walked, acts
    return "never reaches the goal", 0, 0


def extra(d):
    err, w = [], World(d)
    outs = Counter(c for _a, _b, c in d["recipes"])
    err += ["%s has two recipes" % c for c, n in outs.items() if n > 1]
    owner = {}
    for i, b in enumerate(d["blanks"]):
        if b.get("borrow") and not b.get("swap"):
            err.append("blank %d: borrow needs swap" % i)
        if not b.get("borrow") and bool(b.get("start")) != bool(b.get("swap")):
            err.append("blank %d: start and swap disagree" % i)
        if b.get("start") and w.option(i, b["start"]) is None:
            err.append("blank %d: start word is no option" % i)
        if not b.get("swap") and any(o.get("solves") is False for o in b["options"]):
            err.append("blank %d: plain option with solves false" % i)
        if len(b.get("tips", [])) < 2:
            err.append("blank %d needs two tips" % i)
        for o in b["options"]:
            if o.get("solves", True) and any(o["answer"] in t for t in b.get("tips", [])):
                err.append("blank %d: a tip says the answer %s" % (i, o["answer"]))
            for q in o.get("behave", []):
                if tuple(q["monster"]) not in w.mons:
                    err.append("blank %d: behave names no monster %s" % (i, q["monster"]))
            for p in o.get("hide", []):
                if b.get("swap") and owner.setdefault(tuple(p), i) != i:
                    err.append("cell %s belongs to two swaps" % p)
                if b.get("swap") and w.lay.get(tuple(p)) == "fill":
                    err.append("swap %d hides a fill cell %s" % (i, p))
            for q in o.get("show", []):
                if w.g.get((q["row"], q["col"]), " ") == " ":
                    err.append("blank %d shows in the void" % i)
    for p in w.stones:
        ways = sum(add(p, v) not in w.wall for v in D.values())
        if ways < 3:
            err.append("stone at %s stands in a tight place" % (p,))
    return err


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    bad = False
    for n in sys.argv[1:]:
        d = json.load(open(os.path.join(HERE, "data", "stage_%s.json" % n), encoding="utf-8"))
        print("=== level", n, d["title"])
        e = structure(d)
        hard = [x for x in e if not x.startswith("INFO")]
        print("  " + "\n  ".join(e))
        if any("row lengths" in x or "exactly one" in x for x in hard):
            bad = True
            continue
        x = extra(d)
        for q in x:
            print("  !", q)
        msg, walked, acts = replay(d)
        print("  walkthrough: %s | %d steps walked, %d actions, hands-on time of a newcomer about %d s" % (msg, walked, acts, walked * 0.3 + acts * 2))
        if msg == "OK":         # the hint key follows the order of the walkthrough
            json.dump(d, open(os.path.join(HERE, "data", "stage_%s.json" % n), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        states, dead, best = search(d)
        print("  states %s, dead ends %s, fewest decisions to the goal %s of %d blanks" % (states, "?" if dead is None else len(dead), best, len(d["blanks"])))
        for s in (dead or [])[:4]:
            print("    dead: words %s npcs %s region of %d cells" % (s[1], sorted(s[2]), bin(s[0]).count("1")))
        for i in range(len(d["blanks"])):
            _n, _d, b = search(d, forbid=i)
            if b is not None:
                print("  ? blank %d can be skipped" % i)
        bad |= bool(hard or x or msg != "OK" or dead is None or dead or best is None)
    sys.exit(1 if bad else 0)
