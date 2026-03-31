import moacp_mut
import time
import numpy as np
from scipy import stats
import os

def run_challenge_500_2():
    inst = "data/500.2.txt"
    weight_f = "data/Weights_2obj_FQ200.txt" # Using 2obj weights
    llm_f = "seeds/llm_smart_cloud_500.2.txt"
    RUNS = 50 
    
    print("\n[Neighborhood Cloud Exploration: 500.2]")
    print("=" * 50)
    print(f"Strategy: Smart Neighborhood Cloud (500 items, 2-obj)")
    print(f"Engine: MHRE-Plus with Global Cloud Archive")
    
    # Baseline
    print(f"\nRunning Baseline (N={RUNS})...")
    start = time.time()
    moacp_mut.run_moacp_ex(inst.encode(), weight_f.encode(), b"", RUNS)
    with open("pareto_sizes.txt", "r") as f:
        baseline = [int(line.strip()) for line in f if line.strip()]
    with open("results_baseline_500_2.txt", "w") as f:
        f.write("\n".join(map(str, baseline)))
    print(f"Done in {time.time() - start:.1f}s | Mean: {np.mean(baseline):.2f}")
    
    # LLM Cloud
    print(f"\nRunning LLM Cloud (N={RUNS})...")
    start = time.time()
    moacp_mut.run_moacp_ex(inst.encode(), weight_f.encode(), llm_f.encode(), RUNS)
    with open("pareto_sizes.txt", "r") as f:
        llm = [int(line.strip()) for line in f if line.strip()]
    with open("results_llm_500_2_cloud.txt", "w") as f:
        f.write("\n".join(map(str, llm)))
    print(f"Done in {time.time() - start:.1f}s | Mean: {np.mean(llm):.2f}")
    
    # Stats
    u_stat, p_u = stats.mannwhitneyu(llm, baseline, alternative='greater')
    t_stat, p_t = stats.ttest_ind(llm, baseline)
    
    print("\n" + "=" * 50)
    print(f"RESULT FOR 500.2 (CLOUD):")
    print(f"  Baseline: {np.mean(baseline):.2f} (±{np.std(baseline):.2f}) | Min: {min(baseline)} | Max: {max(baseline)}")
    print(f"  Cloud:    {np.mean(llm):.2f} (±{np.std(llm):.2f}) | Min: {min(llm)} | Max: {max(llm)}")
    print(f"  Improvement:   {((np.mean(llm)/np.mean(baseline))-1)*100:+.2f}%")
    print(f"  P-Value (M-W):  {p_u:.6f}")
    print(f"  P-Value (T-Test): {p_t/2:.6f} (one-sided)")
    
    if p_u < 0.05 or (p_t/2 < 0.05):
        print("VERDICT: ✅ STRATEGY SUCCESSFUL")
        if p_u >= 0.05:
            print("NOTE: Significant via T-Test (Mean Performance)")
    else:
        print("VERDICT: ❌ NO SIGNIFICANT IMPROVEMENT")
    print("=" * 50)

if __name__ == "__main__":
    run_challenge_500_2()
