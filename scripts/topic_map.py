"""UMAP + KMeans topic map of TRB 2027 papers -> site/data/map.json.
Usage: build/.venv/bin/python scripts/topic_map.py   (needs umap-learn, scikit-learn; run after embed.mjs)
xy[i] / cluster[i] follow paper_emb.bin order (= flattened program.json papers).
"""
import json
from pathlib import Path
import numpy as np, umap
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS

ROOT = Path(__file__).resolve().parents[1]
S = json.load(open(ROOT / "site/data/program.json"))["sessions"]
titles = [p["title"] for s in S for p in s["papers"]]
X = np.fromfile(ROOT / "site/data/paper_emb.bin", dtype=np.int8).reshape(-1, 384).astype(np.float32) / 127
assert len(X) == len(titles), (len(X), len(titles))
xy = umap.UMAP(n_neighbors=15, min_dist=0.08, metric="cosine", random_state=0).fit_transform(X)
K = 22
lab = KMeans(K, n_init=10, random_state=0).fit_predict(xy)   # cluster the 2D layout so colors form contiguous regions
lo, hi = np.percentile(xy, 2, 0), np.percentile(xy, 98, 0)   # fit the dense core to [0,1]; far islands fall outside (zoom out to see)
xy = (xy - lo) / (hi - lo)
stop = ENGLISH_STOP_WORDS | {"using", "based", "analysis", "study", "approach", "framework", "model", "models", "data", "case",
                             "transportation", "new", "panelist", "panel", "perspective", "perspectives", "discussion", "speaker", "dot", "welcome", "remarks", "introduction", "update", "overview", "session", "evaluating", "evaluation", "towards", "toward", "impact", "impacts", "method", "methods"}
tf = TfidfVectorizer(stop_words=list(stop), ngram_range=(1, 2), min_df=3, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z-]+\b")
M = tf.fit_transform(titles); vocab = np.array(tf.get_feature_names_out())
clusters = []
for k in range(K):
    idx = np.where(lab == k)[0]
    score = np.asarray(M[idx].mean(0)).ravel() - 0.5 * np.asarray(M.mean(0)).ravel()   # distinctive, not just frequent
    words = []
    for w in vocab[np.argsort(-score)]:
        if not any(w in x or x in w for x in words):
            words.append(w)
        if len(words) == 3: break
    if np.mean([len(titles[i]) < 45 or titles[i].lower().startswith("panel") for i in idx]) > 0.5:
        words = ["panels & invited talks"]   # speaker-name titles carry no topic
    cx, cy = np.median(xy[idx], 0)
    clusters.append({"label": " · ".join(words), "x": round(float(cx), 4), "y": round(float(cy), 4), "n": int(len(idx))})
out = {"xy": [[round(float(a), 4), round(float(b), 4)] for a, b in xy], "cluster": lab.tolist(), "clusters": clusters}
(ROOT / "site/data/map.json").write_text(json.dumps(out, separators=(",", ":")))
print(len(titles), "papers;", "\n".join(f'{c["n"]:4d} {c["label"]}' for c in clusters))
