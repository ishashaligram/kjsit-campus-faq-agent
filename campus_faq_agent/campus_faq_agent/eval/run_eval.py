import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from agent import Index, load_chunks, answer

idx = Index(load_chunks())
qs = json.load(open(pathlib.Path(__file__).with_name("" + (sys.argv[1] if len(sys.argv)>1 else "questions.json") + "")))
rows, display_ok, top1_ok, visible_answers, n_in = [], 0, 0, 0, 0
for n, item in enumerate(qs, 1):
    r = answer(idx, item["q"])
    top3 = " ".join(h["text"] for h in r["hits"])
    if item["type"] == "out":
        good = not r["answered"]
        verdict = "RIGHT (refused)" if good else "WRONG (should have refused)"
        top1_good = good
    else:
        in_top1 = any(e.lower() in r["hits"][0]["text"].lower() for e in item["expect"])
        in_top3 = any(e.lower() in top3.lower() for e in item["expect"])
        good = r["answered"] and in_top3
        top1_good = r["answered"] and in_top1
        if not r["answered"]: verdict = "WRONG (refused; expected answer is in corpus)"
        elif in_top1: verdict = "RIGHT (top-1 evidence)"
        elif in_top3: verdict = "RIGHT (answer surfaced in visible evidence set)"
        else: verdict = "WRONG (answer not retrieved)"
        visible_answers += bool(good)
        top1_ok += bool(top1_good)
    if item['type']=='in':
        n_in += 1
    display_ok += bool(good)
    h = r["hits"][0] if r["hits"] else None
    rows.append((n, item["q"], verdict, f'{h["source"]} p.{h["page"]}' if h else "-", f'{h["score"]:.1f}/{h["coverage"]:.2f}' if h else "-", item.get("note","")))
out = ["| # | Question | Result | Top source | score/coverage | Note |", "|---|---|---|---|---|---|"]
out += [f"| {a} | {b} | {c} | {d} | {e} | {f} |" for a,b,c,d,e,f in rows]
out.append(f"\n**Visible-evidence score (expected answer appears in returned top-3 evidence, or correct refusal): {display_ok}/{len(qs)}**; **in-scope top-1 evidence:** {top1_ok}/{n_in}; **in-scope top-3 evidence:** {visible_answers}/{n_in}.")
text = "\n".join(out)
print(text)
open(pathlib.Path(__file__).with_name(("results.md" if len(sys.argv)<2 else "results_" + sys.argv[1].replace(".json","") + ".md")), "w").write(text)
