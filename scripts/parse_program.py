"""Parse TRB 2027 program PDF text (pdftotext, non-layout) into build/program.json.

Usage: python3 scripts/parse_program.py   (runs pdftotext itself; self-checks at the end)
"""
import gzip, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data/TRB_2027_Program.pdf"
OUT = ROOT / "build/program.json"  # build-time only; the site ships the gzipped copy below
PACKED = ROOT / "site/data/program.dat"

DAYS = {"Sunday": "2027-01-10", "Monday": "2027-01-11", "Tuesday": "2027-01-12",
        "Wednesday": "2027-01-13", "Thursday": "2027-01-14"}
SESSION_RE = re.compile(r"^([A-Z]{0,3}\d{2,4}(?:\(\d+\))?) \| (.*)$")
TIME_RE = re.compile(r"^(Sunday|Monday|Tuesday|Wednesday|Thursday), (\d{1,2}:\d\d [ap]\.m\.) - (\d{1,2}:\d\d [ap]\.m\.|noon)$")
PID_RE = re.compile(r"\((P27-\d+|TRBAM-27-\d+|C27-\d+)\)(?:\s*-?\s*([A-Z]\d{2,4})\b)?")
CODE_RE = re.compile(r"\(([A-Z]{2,4}\d{2,3}(?:\(\d+\))?)\)")
FOOTER = re.compile(r"^(TRB 2027 Annual Meeting|(Sunday|Monday|Tuesday|Wednesday|Thursday), January \d+, 2027|Page \d+)$")


def to24(t):
    if t == "noon":
        return "12:00"
    hm, ap = t.split(" ")
    h, m = map(int, hm.split(":"))
    if ap == "p.m." and h != 12:
        h += 12
    if ap == "a.m." and h == 12:
        h = 0
    return f"{h:02d}:{m:02d}"


def clean_lines(text):
    lines = [l.rstrip() for l in text.replace("\f", "\n").split("\n")]
    # drop page footers (3-line block, may appear mid-session)
    return [l for l in lines if not FOOTER.match(l.strip())]


def split_authors(s):
    return [a.strip() for a in re.split(r",(?!\s*(?:[JS]r\.?|I{2,3}|IV)(?:,|$))\s*", s) if a.strip()]


def parse_papers(lines):
    """lines: everything after the description. Papers start with '• '."""
    papers, cur = [], None
    for l in lines:
        if l.startswith("• "):
            cur = [l[2:]]
            papers.append(cur)
        elif cur is not None and l.strip():
            cur.append(l)
    out = []
    for chunk in papers:
        txt = " ".join(x.strip() for x in chunk)
        ms = list(PID_RE.finditer(txt))
        if not ms:  # item without an ID (rare): keep title only
            out.append({"id": None, "title": txt, "authors": [], "poster": None})
            continue
        # a bullet can hold several "Title (ID)" items run together with no authors
        pos = 0
        for n, m in enumerate(ms):
            authors = txt[m.end():].strip() if n == len(ms) - 1 else ""
            out.append({"id": m.group(1), "title": txt[pos:m.start()].strip(),
                        "authors": split_authors(authors), "poster": m.group(2)})
            pos = m.end()
    return out


def header_start(lines, t):
    """Index where the header (title lines) for time line t begins."""
    def is_title(l):
        l = l.strip()
        return l and not l.startswith("• ") and not PID_RE.search(l) and not l.endswith(".")
    i = t
    while i - 1 >= 0 and is_title(lines[i - 1]) and t - i < 4:
        i -= 1
    if i == t:  # orphan heading left at the bottom of the previous page
        k = t - 1
        while k >= 0 and not lines[k].strip():
            k -= 1
        if k >= 0 and is_title(lines[k]) and len(lines[k]) < 60:
            return k
    return i


def parse(text):
    lines = clean_lines(text)
    times = [i for i, l in enumerate(lines) if TIME_RE.match(l)]
    heads = [header_start(lines, t) for t in times]
    sessions = []
    for k, (h, t) in enumerate(zip(heads, times)):
        end = heads[k + 1] if k + 1 < len(times) else len(lines)
        hdr_txt = " ".join(l.strip() for l in lines[h:t] if l.strip())
        m = SESSION_RE.match(hdr_txt)
        num, title = m.groups() if m else ("", hdr_txt or "(untitled event)")
        block = [lines[t]] + lines[t + 1:end]
        j = 0
        day, t0, t1 = TIME_RE.match(block[j]).groups()
        j += 1
        presiding, sponsors = [], ""
        rest = block[j:]
        # header fields: Presiding:/Sponsors: (may wrap) until first blank line
        hdr = []
        while rest and rest[0].strip():
            hdr.append(rest.pop(0))
        field = None
        fields = {"Presiding": "", "Sponsors": ""}
        for h in hdr:
            m = re.match(r"^(Presiding|Sponsors): (.*)$", h)
            if m:
                field = m.group(1)
                fields[field] = m.group(2)
            elif field:
                fields[field] += " " + h.strip()
        presiding = [p.strip() for p in fields["Presiding"].split(";") if p.strip()]
        sponsors = [s.strip() for s in fields["Sponsors"].split(";") if s.strip()]
        codes = {c for s in sponsors for c in CODE_RE.findall(s)}
        if re.match(r"^A[A-Z0-9]{1,2}\d{2}$", num):  # committee business meeting, e.g. ACF17
            codes.add(num)
        codes = sorted(codes)
        # body: description = non-bullet lines before first bullet
        body = rest
        first_b = next((n for n, l in enumerate(body) if l.startswith("• ")), len(body))
        desc = " ".join(l.strip() for l in body[:first_b] if l.strip())
        papers = parse_papers(body[first_b:])
        if re.match(r"^[A-Z]{2,3}\d", num) or num.startswith("B") or title.endswith("Committee"):
            kind = "committee"
        else:
            kind = {"X": "editorial", "E": "special", "": "event"}.get(num[:1], "session")
        if any(p["poster"] for p in papers) or re.search(r"\bposters?\b", title, re.I):
            kind = "poster" if kind == "session" else kind
        sessions.append({
            "uid": f"{num or re.sub(r'[^A-Za-z]', '', title)[:12]}_{DAYS[day][-2:]}{to24(t0).replace(':', '')}", "num": num, "title": re.sub(r"\s+", " ", title).strip(),
            "day": day, "date": DAYS[day], "start": to24(t0), "end": to24(t1),
            "presiding": presiding, "sponsors": sponsors, "codes": codes, "kind": kind,
            "desc": desc, "papers": papers,
        })
    return sessions


def main():
    text = subprocess.run(["pdftotext", str(PDF), "-"], capture_output=True, text=True, check=True).stdout
    sessions = parse(text)
    # self-checks against raw text counts
    raw_sessions = len(re.findall(TIME_RE.pattern, text.replace("\f", "\n"), re.M))
    raw_ids = set(re.findall(r"\((P27-\d+|TRBAM-27-\d+|C27-\d+)\)", text))
    got_ids = [p["id"] for s in sessions for p in s["papers"] if p["id"]]
    uids = [s["uid"] for s in sessions]
    assert len(set(uids)) == len(uids), [u for u in uids if uids.count(u) > 1]
    assert len(sessions) == raw_sessions, (len(sessions), raw_sessions)
    assert set(got_ids) == raw_ids, raw_ids ^ set(got_ids)
    no_auth = [p["id"] for s in sessions for p in s["papers"] if p["id"] and not p["authors"]]
    OUT.parent.mkdir(exist_ok=True)
    raw = json.dumps({"asOf": "2026-11-09", "sessions": sessions}, ensure_ascii=False)
    OUT.write_text(raw)
    PACKED.write_bytes(gzip.compress(raw.encode(), mtime=0))  # mtime=0: identical bytes on re-parse
    print(f"sessions={len(sessions)} papers={len(got_ids)} unique_ids={len(raw_ids)} "
          f"posters={sum(1 for s in sessions for p in s['papers'] if p['poster'])} "
          f"no_authors={len(no_auth)} {no_auth[:10]}")


if __name__ == "__main__":
    sys.exit(main())
