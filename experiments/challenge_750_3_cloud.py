import moacp_mut
import numpy as np
from scipy import stats
import time
import os

def run_challenge():
    inst = "data/750.3.txt"
    weight_f = "data/Weights_3obj_FQ100.txt"
    llm_f = "seeds/llm_smart_cloud_750.3.txt"
    RUNS = 50 # Increase to 50 for definitive thesis proof
    
    print("\n[Neighborhood Cloud Exploration: 750.3]")
    print("=" * 50)
    print(f"Strategy: Smart Neighborhood Cloud (Fast Hybrid)")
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
    mean_b = np.mean(baseline)
    mean_l = np.mean(llm)
    imp = ((mean_l - mean_b) / mean_b) * 100
    _, p = stats.mannwhitneyu(llm, baseline, alternative='greater')
    
    print("\n" + "="*50)
    print(f"RESULT FOR 750.3 (CLOUD):")
    print(f"  Baseline Mean: {mean_b:.2f}")
    print(f"  Cloud Mean:    {mean_l:.2f}")
    print(f"  Improvement:   {imp:+.2f}%")
    print(f"  P-Value:       {p:.6f}")
    
    if p < 0.05:
        print("VERDICT: ✅ STRATEGY SUCCESSFUL")
    else:
        print("VERDICT: ❌ NO SIGNIFICANT IMPROVEMENT")
    print("="*50)

if __name__ == "__main__":
    run_challenge()
