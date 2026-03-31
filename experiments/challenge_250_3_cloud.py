import moacp_mut
import time
import numpy as np
from scipy import stats
import os

def run_challenge_250_3():
    inst = "data/250.3.txt"
    weight_f = "data/Weights_3obj_FQ100.txt"
    llm_f = "seeds/llm_smart_cloud_250.3.txt"
    RUNS = 50 
    
    print("\n[Neighborhood Cloud Exploration: 250.3]")
    print("=" * 50)
    print(f"Strategy: Smart Neighborhood Cloud (250 items)")
    print(f"Engine: MHRE-Plus with Global Cloud Archive")
    
    # Baseline
    print(f"\nRunning Baseline (N={RUNS})...")
    start = time.time()
    moacp_mut.run_moacp_ex(inst.encode(), weight_f.encode(), b"", RUNS)
    with open("pareto_sizes.txt", "r") as f:
        baseline = [int(line.strip()) for line in f if line.strip()]
    print(f"Done in {time.time() - start:.1f}s | Mean: {np.mean(baseline):.2f}")
    
    # LLM Cloud
    print(f"\nRunning LLM Cloud (N={RUNS})...")
    start = time.time()
    moacp_mut.run_moacp_ex(inst.encode(), weight_f.encode(), llm_f.encode(), RUNS)
    with open("pareto_sizes.txt", "r") as f:
        llm = [int(line.strip()) for line in f if line.strip()]
    print(f"Done in {time.time() - start:.1f}s | Mean: {np.mean(llm):.2f}")
    
    # Stats
    t_stat, p_val = stats.ttest_ind(llm, baseline)
    u_stat, p_u = stats.mannwhitneyu(llm, baseline, alternative='greater')
    
    print("\n" + "=" * 50)
    print(f"RESULT FOR 250.3 (CLOUD):")
    print(f"  Baseline Mean: {np.mean(baseline):.2f}")
    print(f"  Cloud Mean:    {np.mean(llm):.2f}")
    print(f"  Improvement:   {((np.mean(llm)/np.mean(baseline))-1)*100:+.2f}%")
    print(f"  P-Value (M-W): {p_u:.6f}")
    
    if p_u < 0.05:
        print("VERDICT: ✅ STRATEGY SUCCESSFUL")
    else:
        print("VERDICT: ❌ NO SIGNIFICANT IMPROVEMENT")
    print("=" * 50)

if __name__ == "__main__":
    run_challenge_250_3()
