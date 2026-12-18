"""Rebuild qa-flashcards.csv from skills/*.md.  Usage: python scripts/build_flashcards.py .  (run from repo root)"""
import re, csv, pathlib, sys
root = pathlib.Path(sys.argv[1])
rows = []; per_vendor = {}
for f in sorted((root/"skills").glob("*.md")):
    cat = f.stem
    vendor = None
    for line in f.read_text().splitlines():
        h = re.match(r"^#{2,3} (.+)$", line)
        if h:
            vendor = h.group(1).strip()
            continue
        m = re.match(r"^\d+\. \*\*(.+?)\*\* ?(.*)$", line)
        if m and vendor and m.group(1).strip().endswith("?"):
            q, a = m.group(1).strip(), m.group(2).strip()
            rows.append((q if q.endswith("?") else q, a, cat, vendor))
            per_vendor.setdefault((cat, vendor), 0); per_vendor[(cat, vendor)] += 1
out = root/"qa-flashcards.csv"
with out.open("w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["front","back","category","vendor"])
    for q,a,c,v in rows: w.writerow([f"[{v}] {q}", a, c, v])
print("total Q&As:", len(rows), "vendors/topics:", len(per_vendor))
odd = {k:v for k,v in per_vendor.items() if v not in (5,10)}
print("non-standard counts:", odd)
