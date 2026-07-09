import argparse, csv, shutil
from collections import defaultdict
from pathlib import Path

EXT = {".jpg", ".jpeg", ".png", ".bmp", ".gif"}

def images(root):
    return [p for p in root.rglob("*") if p.suffix.lower() in EXT]

def find_col(row, names):
    keys = {k.lower(): k for k in row}
    for n in names:
        if n in keys: return keys[n]

def from_csv(root):
    for csv_path in root.rglob("*.csv"):
        with csv_path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        if not rows: continue
        path_col = find_col(rows[0], ["image", "image_path", "path", "filename", "file", "name"])
        label_col = find_col(rows[0], ["label", "class", "class_id", "class_label", "category", "category_id", "product_id"])
        if not path_col or not label_col: continue
        out = defaultdict(list)
        for r in rows:
            p = root / r[path_col]
            if not p.exists(): p = root / "images" / r[path_col]
            if p.exists() and p.suffix.lower() in EXT: out[str(r[label_col])].append(p)
        if out: return out
    return {}

def from_folders(root):
    out = defaultdict(list)
    for p in images(root):
        if p.parent == root: continue
        out[p.parent.name].append(p)
    return out

def safe_label(s):
    return "product-" + "".join(c if c.isalnum() else "-" for c in str(s).lower()).strip("-")[:48]

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--source", default="data/products-10k")
    a.add_argument("--out", default="data/custom-vision")
    a.add_argument("--classes", type=int, default=5)
    a.add_argument("--limit", type=int, default=20)
    args = a.parse_args()
    src, out = Path(args.source), Path(args.out)
    groups = from_csv(src) or from_folders(src)
    picked = [(k, v) for k, v in sorted(groups.items(), key=lambda x: len(x[1]), reverse=True) if len(v) >= 5][:args.classes]
    if not picked: raise SystemExit("No classes with at least 5 images found. Check Products-10K extraction layout.")
    for label, files in picked:
        d = out / safe_label(label)
        d.mkdir(parents=True, exist_ok=True)
        for p in files[:args.limit]:
            shutil.copy2(p, d / p.name)
    print({safe_label(k): min(len(v), args.limit) for k, v in picked})

if __name__ == "__main__":
    main()
