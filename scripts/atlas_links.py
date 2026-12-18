"""Join TRB 2027 authors to Transport Atlas (../transport-atlas-data) -> site/data/atlas_links.json.

coauthors: TRB-author pairs who coauthored in the atlas corpus (used to exclude known collaborators).
phantoms:  atlas 'phantom' neighbours (semantically close, no shared coauthor) who are also TRB 2027 authors.
Names are matched exactly (accents/periods/hyphens folded); names matching several atlas nodes are skipped.
"""
import json, unicodedata, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
A = ROOT.parent / "transport-atlas-data"

def norm(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace(".", "").replace("-", " ").strip()

net = json.load(open(A / "coauthor_network.json"))
ph = json.load(open(A / "author_phantoms.json"))
by_name = collections.defaultdict(list)
for n in net["nodes"]:
    if ", " in n["label"]:
        last, first = n["label"].split(", ", 1)
        by_name[norm(first + " " + last)].append(n["id"])
S = json.load(open(ROOT / "site/data/program.json"))["sessions"]
trb = {a for s in S for p in s["papers"] for a in p["authors"]}
id2a = {by_name[norm(a)][0]: a for a in trb if len(by_name.get(norm(a), [])) == 1}
co = sorted({tuple(sorted((id2a[e["source"]], id2a[e["target"]]))) for e in net["edges"]
             if e["source"] in id2a and e["target"] in id2a})
phantoms = {a: [id2a[j] for j, _, _ in ph.get(str(i), []) if j in id2a] for i, a in id2a.items()}
phantoms = {a: v for a, v in phantoms.items() if v}
out = {"_source": "Transport Atlas (Choi Lab), coauthor_network.json + author_phantoms.json",
       "matched": len(id2a), "coauthors": co, "phantoms": phantoms}
(ROOT / "site/data/atlas_links.json").write_text(json.dumps(out, ensure_ascii=False))
assert "Seongjin Choi" in id2a.values()
print(f"TRB authors={len(trb)} matched={len(id2a)} atlas-coauthor pairs={len(co)} authors-with-phantoms={len(phantoms)}")
