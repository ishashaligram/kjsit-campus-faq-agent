import json, sys, pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root/"src"))
import agent
chunks = agent.load_chunks()
titles = {}
for f in agent.TITLE_CONTEXT_FILES:
    lines=[l for l in (agent.CORPUS/f).read_text().splitlines() if l.strip()]
    titles[f]=" ".join(lines[0].split()[:14])
data=[]
for c in chunks:
    d={"s":c["source"].replace(".txt",""),"p":c["page"],"t":c["text"]}
    if c["source"] in titles: d["k"]=titles[c["source"]]+" "+c["text"]
    data.append(d)
idx = agent.Index(chunks)
def run(fn):
    items=json.load(open(root/"eval"/fn)); rows=[]; ok=ok3=nin=0
    for it in items:
        r=agent.answer(idx,it["q"]); h=r["hits"][0]
        top3=" ".join(x["text"] for x in r["hits"]).lower()
        if it["type"]=="out":
            good=not r["answered"]; v="RIGHT (refused)" if good else "WRONG (should have refused)"; i3=None
        else:
            nin+=1; t1=any(e.lower() in h["text"].lower() for e in it["expect"])
            i3=any(e.lower() in top3 for e in it["expect"]); ok3+=bool(i3 and r["answered"])
            good=r["answered"] and i3
            v="RIGHT (top-1 evidence)" if r["answered"] and t1 else ("RIGHT (visible top-3 evidence)" if good else "WRONG (refused; answer exists)" if not r["answered"] else "WRONG (answer not retrieved)")
        ok+=good
        rows.append({"q":it["q"],"type":it["type"],"expect":it["expect"],"verdict":v,"good":bool(good),"src":h["source"].replace(".txt",""),"page":h["page"],"score":round(h["score"],1),"cov":round(h["coverage"],2),"note":it.get("note","")})
    return {"rows":rows,"strict":ok,"total":len(items),"top3":ok3,"nin":nin}
res={"dev":run("questions.json"),"held":run("heldout.json"),"selection":run("selection.json"),"baseline":"23/28"}
(root/"app"/"data.json").write_text(json.dumps({"chunks":data},separators=(",",":")))
(root/"app"/"results.json").write_text(json.dumps(res,separators=(",",":")))

# Keep the standalone HTML demo in sync with its source modules and fresh artifacts.
html_path = root/"app"/"index.html"
html = html_path.read_text(encoding="utf-8")
core = (root/"app"/"core.js").read_text(encoding="utf-8").rstrip()
start, end = html.index("var STOP="), html.index("\nvar DATA=", html.index("var STOP="))
html = html[:start] + core + html[end:]
payload = "var DATA=" + json.dumps({"chunks":data},separators=(",",":"),ensure_ascii=False) + ";\nvar RES=" + json.dumps(res,separators=(",",":"),ensure_ascii=False) + ";\n"
html, n = re.subn(r"var DATA=.*?;\nvar RES=.*?;\n", payload, html, count=1, flags=re.S)
if n != 1:
    raise RuntimeError("Could not find embedded data/results in app/index.html")
html = html.replace(
    "38 test questions, each with the correct answer defined from the documents <em>before</em> running. Right and wrong answers are both recorded. The held-out set was run once after I stopped tuning.",
    "38 development and regression questions plus a separate 24-question selection check. Right and wrong outcomes are recorded; the small checks are evidence of iteration, not a reliable benchmark.")
html = html.replace("Re-run all 38 live in this browser", "Re-run all 62 live in this browser")
html = html.replace('var d=RES.dev,h=RES.held;', 'var d=RES.dev,h=RES.held,s=RES.selection;')
html = html.replace('[d.strict+"/"+d.total,"Dev set, strict (first run: "+RES.baseline+")"],[d.top3+"/"+d.nin,"Dev: answer in top 3 passages"],[h.strict+"/"+h.total,"Held-out set, strict"],[h.top3+"/"+h.nin,"Held-out: answer in top 3"]',
                    '[d.strict+"/"+d.total,"Dev: evidence/refusal"],[d.top3+"/"+d.nin,"Dev: answer evidence in top 3"],[h.strict+"/"+h.total,"Regression: evidence/refusal"],[h.top3+"/"+h.nin,"Regression: answer evidence in top 3"],[s.strict+"/"+s.total,"Selection: evidence/refusal"],[s.top3+"/"+s.nin,"Selection: answer evidence in top 3"]')
html = html.replace('$("#t1").innerHTML=tbl(d.rows);$("#t2").innerHTML=tbl(h.rows)', '$("#t1").innerHTML=tbl(d.rows);$("#t2").innerHTML=tbl(h.rows);$("#t3").innerHTML=tbl(s.rows)')
html = html.replace('["dev","held"].forEach(function(k)', '["dev","held","selection"].forEach(function(k)')
html = html.replace('var more=r.hits.slice(1).map(function(x){return\'<div class="pass">\'+hl(x.t,qs)+\'</div><span class="src">\'+esc(nm(x.s))+\' · p.\'+x.p+\'</span>\'}).join("");',
                    'var more=r.hits.slice(1).map(function(x){var xu=!(SRC[x.s]||[0,1])[1];return\'<div class="pass">\'+hl(x.t,qs)+\'</div><span class="src">\'+esc(nm(x.s))+\' · p.\'+x.p+\'</span>\'+(xu?\' <span class="badge b-warn">Unofficial source; verify</span>\':\'\')}).join("");')
html = html.replace('Re-run all 62 live in this browser', 'Re-run all 62 live in this browser')
html = html.replace('Approve an answer on the Ask tab to add it to this published FAQ.', 'Approve an answer on the Ask tab to add it to this local demo FAQ.')
html = html.replace('Approved · added to published FAQ', 'Approved · added to local demo FAQ')
html = html.replace('`#t2`', '`#t2`')
html = html.replace('<h3 style="margin:22px 0 8px">Held-out set · 10 questions</h3><div class="tw" id="t2"></div>', '<h3 style="margin:22px 0 8px">Regression set · 10 questions</h3><div class="tw" id="t2"></div>\n <h3 style="margin:22px 0 8px">Selection check · 24 questions</h3><div class="tw" id="t3"></div>')
html_path.write_text(html,encoding="utf-8")
print(len(data),"chunks; dev",res["dev"]["strict"],"/",res["dev"]["total"],"regression",res["held"]["strict"],"/",res["held"]["total"],"selection",res["selection"]["strict"],"/",res["selection"]["total"])
