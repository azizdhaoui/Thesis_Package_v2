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
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                points.append([float(val) for val in line.split()])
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
    # 2D Plots
    plot_2d("results/data_baseline_750.2.txt", "results/data_llm_750.2.txt", "750.2 (Large Scale Robustness)", "results/pareto_750_2.png")
    
    # 3D Plots
    plot_3d("results/data_baseline_500.3.txt", "results/data_llm_500.3.txt", "500.3 (3-Objective Breakthrough)", "results/pareto_500_3.png")
    
    # MeshLab Exporters (Interactive)
    export_ply("results/data_baseline_250.4.txt", "results/data_llm_250.4.txt", "results/meshlab_250_4_projected.ply")
    export_ply("results/data_baseline_500.3.txt", "results/data_llm_500.3.txt", "results/meshlab_500_3.ply")
    export_ply("results/data_baseline_500.4.txt", "results/data_llm_500.4.txt", "results/meshlab_500_4_projected.ply")
    export_ply("results/data_baseline_750.4.txt", "results/data_llm_750.4.txt", "results/meshlab_750_4_projected.ply")
