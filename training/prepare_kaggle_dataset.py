import argparse, csv, shutil
from pathlib import Path

MAP = {"shoes": ["Shoes"], "bags": ["Bags", "Backpacks", "Handbags"], "shirts": ["Shirts"], "watches": ["Watches"], "sunglasses": ["Sunglasses"]}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", default="data/kaggle")
    p.add_argument("--out", default="data/custom-vision")
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--classes", default="shoes,bags,shirts")
    a = p.parse_args()
    src, out, wanted = Path(a.source), Path(a.out), [x.strip() for x in a.classes.split(",") if x.strip()]
    counts = {c: 0 for c in wanted}
    for c in wanted: (out / c).mkdir(parents=True, exist_ok=True)
    with (src / "styles.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            for c in wanted:
                if counts[c] >= a.limit: continue
                if r["articleType"] in MAP.get(c, []) or r["subCategory"] in MAP.get(c, []):
                    img = src / "images" / f'{r["id"]}.jpg'
                    if img.exists():
                        shutil.copy2(img, out / c / img.name)
                        counts[c] += 1
    print(counts)
    missing = [c for c, n in counts.items() if n < 5]
    if missing: raise SystemExit(f"need at least 5 images for: {missing}")

if __name__ == "__main__":
    main()
