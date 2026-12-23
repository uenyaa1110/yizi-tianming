"""Extract a stage from Gemini's answer (outbox/<task>.md) into data/stage_N.json and print it for review:
python show_stage.py N [outbox file]"""
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
n = sys.argv[1]
dst = os.path.join(HERE, "data", "stage_%s.json" % n)
if len(sys.argv) > 2:
    txt = open(sys.argv[2], encoding="utf-8").read()
    d = json.loads(re.search(r"```json\s*(.*?)```", txt, re.S).group(1))
    json.dump(d, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
d = json.load(open(dst, encoding="utf-8"))
print(d["title"], "|", d["intro"])
print("   " + "".join(str(i // 10) for i in range(len(d["rows"][0]))) + "\n   " + "".join(str(i % 10) for i in range(len(d["rows"][0]))))
for i, r in enumerate(d["rows"]):
    print("%02d %s" % (i, r))
print("PRO", " / ".join(d["prologue"])); print("EPI", " / ".join(d["epilogue"]))
for q in d["regions"]:
    print("REG", q["name"], q["rect"], q["art"])
print("LEG", " ".join("%s=%s/%s" % (k, v["char"], v["layer"]) for k, v in d["legend"].items()))
print("PICK", " ".join("%s=%s%s" % (k, v["char"], "*" if v.get("infinite") else "") for k, v in d["pickups"].items()))
for k, v in d["monsters"].items():
    print("MON", k, v["char"], v["dir"], v["weak"], v["drop"])
for k, v in d["npcs"].items():
    print("NPC", k, v["char"], v["name"], v["portrait"], "want[%s] give[%s] hide%d |" % (v["want"], v["give"], len(v["hide"])), " / ".join(v["talk"]), "|", " / ".join(v["thanks"]), "|", " / ".join(v["after"]))
for i, b in enumerate(d["blanks"]):
    print("BL%d %s (%d,%d)%s%s tips: %s" % (i, b["text"], b["row"], b["col"], " v" if b.get("vertical") else "", " SWAP start=" + b["start"] if b.get("swap") else "", " / ".join(b["tips"])))
    for o in b["options"]:
        print("     %s hide%s show%s behave%s solves=%s | %s" % (o["answer"], o["hide"], [(q["char"], q["row"], q["col"]) for q in o["show"]], [(q["monster"], q["mode"]) for q in o.get("behave", [])], o.get("solves", True), o["feedback"]))
for h in d["hints"]:
    print("HINT", h["text"], h["row"], h["col"], "v" if h.get("vertical") else "")
print("REC", " ".join("".join(r) for r in d["recipes"]), "| goal", d["goal"]["char"], "|", d["clear"])
print("WALK", "; ".join(" ".join(map(str, s)) for s in d["walkthrough"]))
