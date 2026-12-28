"""Generate evidence summaries, API examples and a browser-based review workbook."""

import json
import xml.etree.ElementTree as ET

import nbformat
import pandas as pd
from PIL import Image

from api.main import app
from src.v6.engine import ROOT, catalog

out = ROOT / "reports/v6"
docs = ROOT / "docs/v6"


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")


suite = ET.parse(out / "suite.xml").find("testsuite")
data = dict(suite.attrib)
data["baseline"] = {"passed": 282, "skipped": 1, "live": False}
data["v6_tests"] = [
    x.attrib["name"]
    for x in suite.findall("testcase")
    if "test_v6" in x.attrib["classname"]
]
data["notebooks"] = []
for n in range(66, 81):
    (path,) = (ROOT / "notebooks").rglob(str(n) + "_*.ipynb")
    book = nbformat.read(path, 4)
    nbformat.validate(book)
    cells = [c for c in book.cells if c.cell_type == "code"]
    assert any(c.outputs for c in cells) and all(
        c.execution_count and all(o.output_type != "error" for o in c.outputs)
        for c in cells
    )
    assert book.metadata.kernelspec.name == "smartrobor-ai-research"
    with Image.open(out / f"figure_{n}.png") as pic:
        assert round(pic.info["dpi"][0]) == 300
    data["notebooks"].append(path.name)
api = app.openapi()
data["api"] = [
    m.upper() + " " + path
    for path, methods in api["paths"].items()
    if path.startswith("/api/v6/")
    for m in methods
]
data["browser_checks"] = len(json.loads((out / "browser.json").read_bytes()))
save(out / "test_results.json", data)
save(docs / "openapi.json", api)
collection = json.loads(
    (ROOT / "backups/pre-v6/docs/SmartRobor.postman_collection.json").read_bytes()
)
collection["info"]["name"] = "SmartRobor AI V6 and legacy routes"
group = dict(name="V6 · synthetic examples", item=[])
p = dict(
    investment_budget=5000, currency="USD", province="Battambang", emergency_reserve=800
)
s = dict(
    profile=p,
    setup=100,
    equipment=200,
    inventory=100,
    rent=150,
    salary=100,
    electricity=50,
    transportation=0,
    marketing=0,
    other=0,
    price=5,
    product_cost=2,
    customers=10,
    days=20,
    tax_interest=0,
)
for entry in data["api"]:
    method, path = entry.split()
    path = path.replace("{id}", "active")
    r = dict(method=method, url="{{baseUrl}}" + path)
    if method in ("POST", "PUT"):
        q = (
            p
            if "/profile" in path
            else s
            if "/financial/" in path
            else {"message": "I have $5000 in Battambang"}
            if "/chat" in path
            else {"remember": False}
            if path.endswith("memory")
            else {"business_id": "cafe"}
            if path.endswith("suppliers")
            else {"business_id": "cafe", "action": "like"}
            if path.endswith("feedback")
            else {"scenario": s}
            if "/risk/" in path
            else {"profile": p}
        )
        r.update(
            header=[dict(key="Content-Type", value="application/json")],
            body=dict(mode="raw", raw=json.dumps(q, indent=2)),
        )
    group["item"].append(dict(name=entry, request=r))
collection["item"].append(group)
save(ROOT / "docs/SmartRobor.postman_collection.json", collection)
df = pd.read_csv(out / "performance_results.csv")
pair = df.pivot(index="case", columns="engine", values="ids").fillna("")
print("Ordered lists changed", sum(pair.V6 != pair.V6_pref))
print("Nonempty V6", sum(pair.V6 != ""))
profiles = [
    json.loads(x)["profile"] for x in (out / "synthetic.jsonl").read_text().splitlines()
]
models = json.loads((out / "local_models.json").read_bytes())
review = {
    "cases": profiles,
    "businesses": {
        k: {
            a: v[a]
            for a in [
                "business",
                "equipment_cost",
                "setup_cost",
                "initial_inventory",
                "monthly_rent",
                "monthly_fixed_cost",
                "minimum_space",
            ]
        }
        for k, v in catalog.items()
    },
    "prompts": [[m["query"], m["response"]["answer"]] for m in models],
}
template = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>SmartRobor · Independent evaluation</title>
<style>body{font:16px/1.6 system-ui;margin:auto;padding:24px;max-width:1000px;color:#12343a;background:#f4f9f9}article,header{background:white;border:1px solid #d4e6e3;border-radius:12px;padding:18px;margin-bottom:16px}button,input,select{font:inherit;padding:7px;border:1px solid #aacac5;border-radius:6px;max-width:100%}button{background:#006c62;color:white}label{display:block;margin:8px 0}pre{white-space:pre-wrap}b{color:#007165}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(275px,1fr));gap:12px}</style>
<header><b>SMARTROBOR AI · V6</b><h1>Independent review workbook</h1>Use an assigned reviewer code. Evaluate independently before looking at rankings. Leave unknown items blank. Export before closing this tab. Entries stay in memory until export.
<label>Reviewer code <input id="reviewer"></label><button id="export">Download completed entries</button> <span id="status"></span></header>
<article><h2>1 · Relevance</h2><p>All 200 profiles and business costs are synthetic. Assess each business against the entire profile. Use 1 for unsuitable, 3 for plausible with changes, 5 for a strong fit. Record concerns about the evidence. Fixed costs include rent. Remove rent for owned sites.</p><label>Synthetic case <select id="case"></select></label><p id="profile"></p></article>
<section id="choices"></section><h2>2 · Language review</h2><p>Evaluate each answer against the instruction to restate only the budget in the input language. Use 1 for poor and 5 for excellent. Skip inapplicable criteria.</p><section id="language"></section>
<script>
const data=DATAHERE,answers={},$=id=>document.getElementById(id)
function field(key,title,notes=false){
 let label=document.createElement('label'),el=document.createElement(notes?'input':'select')
 label.textContent=title+' '
 if(!notes)for(let n of ['',1,2,3,4,5])el.add(new Option(n||'—',n))
 el.value=answers[key]||''
 el.oninput=()=>{if(el.value)answers[key]=el.value;else delete answers[key];$('status').textContent=Object.keys(answers).length+' fields completed'}
 label.append(el);return label
}
function card(text,body){
 let a=document.createElement('article'),h=document.createElement('b'),p=document.createElement('p')
 h.textContent=text;p.textContent=body;a.append(h,p);return a
}
function show(){
 let i=$('case').value
 $('profile').textContent=Object.entries(data.cases[i]).map(([k,v])=>k.replaceAll('_',' ')+' = '+v).join(' · ')
 $('choices').replaceChildren()
 for(let [id,r] of Object.entries(data.businesses).sort()){
 let a=card(r.business,'Setup $'+r.setup_cost+' · Equipment $'+r.equipment_cost+' · Inventory $'+r.initial_inventory+' · Fixed per month $'+r.monthly_fixed_cost+' · Rent $'+r.monthly_rent+' · Space '+r.minimum_space+' m²')
 a.append(field(i+'/'+id+'/relevance','Relevance'),field(i+'/'+id+'/reason','Reason',true));$('choices').append(a)}
}
data.cases.forEach((p,i)=>$('case').add(new Option(i+' · '+p.province,i)))
$('case').onchange=show;show()
data.prompts.forEach(([q,r],i)=>{let a=card(q,r);for(let k of ['Fluency','Naturalness','Clarity','Usefulness','Cultural fit','Relevance','Grounding','Numeric fidelity'])a.append(field('prompt/'+i+'/'+k,k));a.append(field('prompt/'+i+'/notes','Notes',true));$('language').append(a)})
$('export').onclick=()=>{if(!$('reviewer').value.trim()||!Object.keys(answers).length)return alert('Add a code and at least one judgment.');let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({reviewer:$('reviewer').value,answers},null,2)],{type:'application/json'}));a.download='independent-review.json';a.click()}
</script></html>"""
(out / "expert_evaluation_workbook.html").write_text(
    template.replace(
        "DATAHERE", json.dumps(review, ensure_ascii=False).replace("</", "<\\/")
    ),
    encoding="utf8",
)
print(len(data["api"]), len(data["notebooks"]), len(data["v6_tests"]))
