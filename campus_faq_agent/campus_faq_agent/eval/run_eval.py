import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from agent import Index, load_chunks, answer

idx = Index(load_chunks())
qs = json.load(open(pathlib.Path(__file__).with_name("" + (sys.argv[1] if len(sys.argv)>1 else "questions.json") + "")))
rows, ok, ok3, n_in = [], 0, 0, 0
for n, item in enumerate(qs, 1):
    r = answer(idx, item["q"])
    top3 = " ".join(h["text"] for h in r["hits"])
    if item["type"] == "out":
        good = not r["answered"]
        verdict = "RIGHT (refused)" if good else "WRONG (should have refused)"
    else:
        in_top1 = r["answered"] and any(e.lower() in r["hits"][0]["text"].lower() for e in item["expect"])
        in_top3 = any(e.lower() in top3.lower() for e in item["expect"])
        good = in_top1
        if not r["answered"]: verdict = "WRONG (refused but answer exists)"
        elif in_top1: verdict = "RIGHT"
        elif in_top3: verdict = "WRONG (answer only in passages 2-3)"
        else: verdict = "WRONG (answer not retrieved)"
    ok += good
    if item['type']=='in':
        n_in += 1; ok3 += in_top3 and r['answered']
    h = r["hits"][0] if r["hits"] else None
    rows.append((n, item["q"], verdict, f'{h["source"]} p.{h["page"]}' if h else "-", f'{h["score"]:.1f}/{h["coverage"]:.2f}' if h else "-", item.get("note","")))
out = ["| # | Question | Result | Top source | score/coverage | Note |", "|---|---|---|---|---|---|"]
out += [f"| {a} | {b} | {c} | {d} | {e} | {f} |" for a,b,c,d,e,f in rows]
out.append(f"\n**Score (strict, top-1 passage): {ok}/{len(qs)}**  \nIn-scope questions with the answer in the top-3 passages: {ok3}/{n_in}")
text = "\n".join(out)
print(text)
open(pathlib.Path(__file__).with_name(("results.md" if len(sys.argv)<2 else "results_" + sys.argv[1].replace(".json","") + ".md")), "w").write(text)
