"""Run a fixed-template search on aligned, quality-controlled CSV observations."""
import argparse
import json
import numpy as np
from grid.fusion import fit_background
from grid.search import search

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", help="CSV with timestamp first, then numeric sensor channels")
    p.add_argument("--training", type=int, required=True)
    p.add_argument("--window", type=int, required=True)
    args = p.parse_args()
    data = np.genfromtxt(args.csv, delimiter=",", names=True, dtype=None, encoding="utf-8")
    names = data.dtype.names
    if not names or len(names)<2 or data.ndim != 1:
        p.error("Expected timestamp and sensor columns")
    x = np.column_stack([data[n].astype(float) for n in names[1:]])
    if args.training < 2 or args.window < 1 or len(x) < args.training + 2*args.window:
        p.error("Insufficient training, null and target samples")
    if not np.isfinite(x).all():
        p.error("Missing or nonfinite data; quality-control and align first")
    model = fit_background(x[:args.training])
    target = x[-args.window:]
    null = [x[i:i+args.window] for i in range(args.training,len(x)-2*args.window+1,args.window)]
    a = np.ones(x.shape[1])
    result = search(target,model,[a,-a],null)
    result["timestamp"] = str(data[names[0]][len(x)-args.window+result["sample"]])
    result["channels"] = list(names[1:])
    result["warning"] = "Global p is conditional on exchangeable null blocks; not evidence of exotic physics."
    print(json.dumps(result,indent=2))

if __name__ == "__main__":
    main()
