from pymoo.indicators.hv import HV
import numpy as np
import os

def get_non_dominated(points, epsilon=0.0):
    if points.shape[0] == 0: return points
    if epsilon > 0:
        points = np.floor(points / epsilon) * epsilon
    points = np.unique(points, axis=0)
    
    # Sort by the sum of objectives (descending)
    points = points[np.argsort(-np.sum(points, axis=1))]
    
    is_nd = np.ones(len(points), dtype=bool)
    for i in range(len(points)):
        if is_nd[i]:
            p = points[i]
            # Batch prune remaining points dominated by current nd point
            dominated = np.all(p >= points[i+1:], axis=1) & np.any(p > points[i+1:], axis=1)
            is_nd[i+1:][dominated] = False
    return points[is_nd]

def load_runs(filepath):
    if not os.path.exists(filepath): return None
    points = []
    expected_len = None
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("RUN") and not line.startswith("="):
                try:
                    vals = [float(val) for val in line.split()]
                    if expected_len is None:
                        expected_len = len(vals)
                    if len(vals) == expected_len:
                        points.append(vals)
                except ValueError:
                    pass
    return np.array(points)

def calculate_hv(baseline_file, llm_file, name):
    b_pts = load_runs(baseline_file)
    l_pts = load_runs(llm_file)
    
    if b_pts is None or l_pts is None: 
        print(f"Skipping {name}: Data files missing.")
        return

    dim = b_pts.shape[1]
    # Use aggressive thinning for 4D to ensure HV calculation (not just sorting) finishes
    eps = 5.0 if dim >= 4 else 0.0
    
    print(f"Processing {name} (Dim={dim}, Eps={eps})...", flush=True)

    b_front = get_non_dominated(b_pts, epsilon=eps)
    l_front = get_non_dominated(l_pts, epsilon=eps)
    
    # If front is too huge for the HV math engine (which is #P-hard), sample it
    # Pymoo HV engine is slow for > 500 points in 4D
    LIMIT = 400 if dim >= 4 else 1000
    
    def cap_front(front):
        if len(front) > LIMIT:
            indices = np.random.choice(len(front), LIMIT, replace=False)
            return front[indices]
        return front

    b_cap = cap_front(b_front)
    l_cap = cap_front(l_front)
    
    b_min = -b_cap
    l_min = -l_cap
    
    min_combined = np.vstack([b_min, l_min])
    ref_point = np.max(min_combined, axis=0) * 1.05 
    
    print(f"  Front sizes: Baseline={len(b_cap)}, LLM={len(l_cap)}", flush=True)
    
    ind = HV(ref_point=ref_point)
    hv_b = ind(b_min)
    hv_l = ind(l_min)
    
    improvement = ((hv_l - hv_b) / hv_b) * 100
    
    print(f"\n{name} - Hypervolume Results:", flush=True)
    print(f"  Ref: {ref_point}", flush=True)
    print(f"  Improvement: {improvement:+.2f}%", flush=True)
    return hv_b, hv_l, improvement

if __name__ == "__main__":
    instances = ["250.3", "250.4", "500.2", "500.3", "500.4", "750.2", "750.3", "750.4"]
    for inst in instances:
        calculate_hv(f"results/data_baseline_{inst}.txt", f"results/data_llm_{inst}.txt", inst)
