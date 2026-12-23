"""Strict dead-end check:  python verify_lazy.py 1 2 3 4 5   (0 = RPG chapter)
In every reachable situation the player is also considered WITHOUT any endless word in the backpack (forgot to take it, could
not take more because of the limit). The level must still be solvable from there."""
import json
import os
import sys
import verify_stage as V

HERE = os.path.dirname(os.path.abspath(__file__))
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for n in sys.argv[1:]:
        d = json.load(open(os.path.join(HERE, "data", "stage_%s.json" % n if n != "0" else "rpg_world.json"), encoding="utf-8"))
        V.replay(json.loads(json.dumps(d)))
        states, dead, best = V.search(d, forget=True, stones_pass=n == "0")
        print("level", n, d["title"], "| states", states, "| dead ends", "search cut off" if dead is None else len(dead), "| decisions", best)
        for s in (dead or [])[:6]:
            print("   words", s[1], "npcs", sorted(s[2]), "carried endless", sorted(s[5]), "region", bin(s[0]).count("1"))
