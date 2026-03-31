import moacp_mut
import numpy as np
from scipy import stats
import time
import os

def run_challenge():
    inst = "data/750.3.txt"
    weight_f = "data/Weights_3obj_FQ100.txt"
    llm_f = "seeds/llm_init_750.3.txt" # Using the standard seed file for consistency
    RUNS = 50
    
    print("\n[CHALLENGE: 750.3 - THE 6th WIN (ADAPTIVE ENGINE)]")
    print("=" * 50)
    print(f"Strategy: Adaptive Mutation + Variable Neighborhood Search (VNS)")
    print(f"Engine: MHRE-Plus Adaptive")
    
    # Baseline
    print(f"\nRunning Baseline (N={RUNS})...")
    start = time.time()
    moacp_mut.run_moacp_ex(inst.encode(), weight_f.encode(), b"", RUNS)
    if os.path.exists("all_runs.txt"):
        os.replace("all_runs.txt", "results/challenge_baseline_750.3.txt")
    with open("results/pareto_sizes.txt", "r") as f:
        baseline = [int(line.strip()) for line in f if line.strip()]
    print(f"Done in {time.time() - start:.1f}s | Mean: {np.mean(baseline):.2f}")
    
    # LLM
    print(f"\nRunning LLM Adaptive (N={RUNS})...")
    start = time.time()
    moacp_mut.run_moacp_ex(inst.encode(), weight_f.encode(), llm_f.encode(), RUNS)
    if os.path.exists("all_runs.txt"):
        os.replace("all_runs.txt", "results/challenge_llm_750.3.txt")
    with open("results/pareto_sizes.txt", "r") as f:
        llm = [int(line.strip()) for line in f if line.strip()]
    print(f"Done in {time.time() - start:.1f}s | Mean: {np.mean(llm):.2f}")
    
    # Stats
    mean_b = np.mean(baseline)
    mean_l = np.mean(llm)
    imp = ((mean_l - mean_b) / mean_b) * 100
    _, p = stats.mannwhitneyu(llm, baseline, alternative='greater')
    
    print("\n" + "="*50)
    print(f"RESULT FOR 750.3 (ADAPTIVE):")
    print(f"  Baseline Mean: {mean_b:.2f}")
    print(f"  LLM Mean:      {mean_l:.2f}")
    print(f"  Improvement:   {imp:+.2f}%")
    print(f"  P-Value:       {p:.6f}")
    
    if p < 0.05:
        print("VERDICT: ✅ 6th WIN SECURED WITH ADAPTIVE ENGINE!")
    else:
        print("VERDICT: ❌ STALEMATE (Complexity Frontier remains held)")
    print("="*50)

if __name__ == "__main__":
    run_challenge()
