import matplotlib.pyplot as plt
import numpy as np
import os
from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting

def load_front(filepath):
    """Loads all points from all runs and returns the combined non-dominated set."""
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return None
    points = []
    expected_len = None
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("RUN") and not line.startswith("="):
                try:
                    vals = [float(v) for v in line.split()]
                    if expected_len is None:
                        expected_len = len(vals)
                    if len(vals) == expected_len:
                        points.append(vals)
                except ValueError:
                    continue
    if not points: return None
    return np.array(points)

def get_non_dominated(points, epsilon=0.0):
    """Filters points to find the non-dominated subset with batch-vectorization and adaptive sampling."""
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
            
    front = points[is_nd]
    
    # Adaptive sampling to keep interactive viewers (like MeshLab) fast
    LIMIT = 2000
    if len(front) > LIMIT:
        indices = np.random.choice(len(front), LIMIT, replace=False)
        return front[indices]
    return front

def plot_2d(baseline_file, llm_file, title, output_name):
    b_pts = load_front(baseline_file)
    l_pts = load_front(llm_file)
    
    if b_pts is None or l_pts is None: return

    b_front = get_non_dominated(b_pts)
    l_front = get_non_dominated(l_pts)

    plt.figure(figsize=(10, 7))
    plt.scatter(b_pts[:, 0], b_pts[:, 1], color='gray', alpha=0.1, label='Baseline Trials')
    plt.scatter(l_pts[:, 0], l_pts[:, 1], color='lightblue', alpha=0.1, label='LLM Trials')
    
    plt.scatter(b_front[:, 0], b_front[:, 1], color='red', s=40, label='Baseline Final Front', zorder=5)
    plt.scatter(l_front[:, 0], l_front[:, 1], color='blue', s=40, label='LLM Final Front', zorder=5)

    plt.title(f"Pareto Front Comparison: {title}")
    plt.xlabel("Objective 1 (Profit)")
    plt.ylabel("Objective 2 (Profit)")
    plt.legend()
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.savefig(output_name, dpi=300)
    print(f"Saved 2D plot: {output_name}")
    plt.close()

def plot_3d(baseline_file, llm_file, title, output_name):
    b_pts = load_front(baseline_file)
    l_pts = load_front(llm_file)
    
    if b_pts is None or l_pts is None: return

    b_front = get_non_dominated(b_pts)
    l_front = get_non_dominated(l_pts)

    fig = plt.figure(figsize=(12, 9))
    ax = fig.add_subplot(111, projection='3d')

    ax.scatter(b_front[:, 0], b_front[:, 1], b_front[:, 2], color='red', s=30, label='Baseline Front')
    ax.scatter(l_front[:, 0], l_front[:, 1], l_front[:, 2], color='blue', s=30, label='LLM Front')

    ax.set_title(f"3D Pareto Front Comparison: {title}")
    ax.set_xlabel("Obj 1")
    ax.set_ylabel("Obj 2")
    ax.set_zlabel("Obj 3")
    ax.legend()
    plt.savefig(output_name, dpi=300)
    print(f"Saved 3D plot: {output_name}")
    plt.close()

def export_ply(baseline_file, llm_file, output_name):
    """Exports Baseline and LLM fronts into a colored .ply file for MeshLab."""
    b_pts = load_front(baseline_file)
    l_pts = load_front(llm_file)
    
    if b_pts is None or l_pts is None: return

    b_front = get_non_dominated(b_pts)
    l_front = get_non_dominated(l_pts)
    
    # Colors: Baseline=Red, LLM=Blue
    # Objectives are maximization (Profit). To see them naturally, we use them as coordinates.
    
    with open(output_name, "w") as f:
        n = len(b_front) + len(l_front)
        f.write("ply\n")
        f.write("format ascii 1.0\n")
        f.write(f"element vertex {n}\n")
        f.write("property float x\n")
        f.write("property float y\n")
        f.write("property float z\n")
        f.write("property uchar red\n")
        f.write("property uchar green\n")
        f.write("property uchar blue\n")
        f.write("end_header\n")
        
        # Baseline (Red)
        for p in b_front:
            # For 4D, we only use the first 3 objectives for visualization
            coords = p[:3] if len(p) >= 3 else list(p) + [0]*(3-len(p))
            f.write(f"{coords[0]} {coords[1]} {coords[2]} 255 0 0\n")
            
        # LLM (Blue)
        for p in l_front:
            coords = p[:3] if len(p) >= 3 else list(p) + [0]*(3-len(p))
            f.write(f"{coords[0]} {coords[1]} {coords[2]} 0 0 255\n")
            
    print(f"Saved PLY for MeshLab: {output_name}")

if __name__ == "__main__":
    instances = ["250.3", "250.4", "500.2", "500.3", "500.4", "750.2", "750.3", "750.4"]
    
    # Ensure results directory exists
    if not os.path.exists("results"):
        os.makedirs("results")

    for inst in instances:
        # Determine dimension to choose plot type
        temp_pts = load_front(f"results/data_baseline_{inst}.txt")
        if temp_pts is None: continue
        dim = temp_pts.shape[1]
        
        # 1. 2D Plot (if applicable)
        if dim == 2:
            plot_2d(f"results/data_baseline_{inst}.txt", f"results/data_llm_{inst}.txt", f"{inst}", f"results/pareto_{inst.replace('.','_')}.png")
        
        # 2. 3D Plot (if applicable, or 4D projected to 3D)
        if dim >= 3:
            title_suffix = " (3D)" if dim == 3 else " (4D Projected to 3D)"
            plot_3d(f"results/data_baseline_{inst}.txt", f"results/data_llm_{inst}.txt", f"{inst}{title_suffix}", f"results/pareto_{inst.replace('.','_')}.png")
            
        # 3. MeshLab PLY Export (For all 2D, 3D and 4D)
        export_ply(f"results/data_baseline_{inst}.txt", f"results/data_llm_{inst}.txt", f"results/meshlab_{inst.replace('.','_')}.ply")
