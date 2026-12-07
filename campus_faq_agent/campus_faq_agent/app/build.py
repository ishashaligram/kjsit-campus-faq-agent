import json, sys, pathlib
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
            nin+=1; t1=r["answered"] and any(e.lower() in h["text"].lower() for e in it["expect"])
            i3=any(e.lower() in top3 for e in it["expect"]); ok3+=bool(i3 and r["answered"]); good=t1
            v="RIGHT" if t1 else ("WRONG (refused but answer exists)" if not r["answered"] else "WRONG (answer only in passages 2-3)" if i3 else "WRONG (answer not retrieved)")
        ok+=good
        rows.append({"q":it["q"],"type":it["type"],"expect":it["expect"],"verdict":v,"good":bool(good),"src":h["source"].replace(".txt",""),"page":h["page"],"score":round(h["score"],1),"cov":round(h["coverage"],2),"note":it.get("note","")})
    return {"rows":rows,"strict":ok,"total":len(items),"top3":ok3,"nin":nin}
res={"dev":run("questions.json"),"held":run("heldout.json"),"baseline":"23/28"}
(root/"app"/"data.json").write_text(json.dumps({"chunks":data},separators=(",",":")))
(root/"app"/"results.json").write_text(json.dumps(res,separators=(",",":")))
print(len(data),"chunks;",res["dev"]["strict"],"/",res["dev"]["total"],res["held"]["strict"],"/",res["held"]["total"])
