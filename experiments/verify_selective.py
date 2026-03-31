import moacp_mut
import numpy as np
from scipy import stats
import time
import os
import sys
import subprocess

# Selective verification script for Aziz's Thesis
RUNS = 50 

TESTS = [
    {
        "name": "500.3 (3-Objective Breakthrough)", 
        "i": "data/500.3.txt", 
        "w": "data/Weights_3obj_FQ100.txt", 
        "llm": "seeds/llm_smart_cloud_500.3.txt",
        "test": "MWU"
    },
    {
        "name": "750.3 (3-Objective Challenge)", 
        "i": "data/750.3.txt", 
        "w": "data/Weights_3obj_FQ100.txt", 
        "llm": "seeds/llm_smart_cloud_750.3.txt",
        "test": "MWU"
    }
]

def run_engine_instance(inst, weights, llm):
    llm_p = b"" if llm == "NONE" else llm.encode()
    moacp_mut.run_moacp_ex(inst.encode(), weights.encode(), llm_p, RUNS)

def call_isolated(inst, weights, llm):
    cmd = [sys.executable, __file__, "--internal", inst, weights, llm]
    subprocess.run(cmd, check=True, capture_output=True)

def run_test(cfg):
    print(f"\n[{cfg['name']}]")
    print("-" * 20)
    
    # Baseline
    print(f"Running Baseline (N={RUNS})...")
    start = time.time()
    call_isolated(cfg['i'], cfg['w'], "NONE")
    with open("pareto_sizes.txt", "r") as f:
        baseline = [int(line.strip()) for line in f if line.strip()]
    print(f"Done in {time.time() - start:.1f}s")
    
    # LLM
    print(f"Running LLM (N={RUNS})...")
    start = time.time()
    call_isolated(cfg['i'], cfg['w'], cfg['llm'])
    with open("pareto_sizes.txt", "r") as f:
        llm = [int(line.strip()) for line in f if line.strip()]
    print(f"Done in {time.time() - start:.1f}s")
    
    # Stats
    mean_b = np.mean(baseline)
    mean_l = np.mean(llm)
    imp = ((mean_l - mean_b) / mean_b) * 100
    
    if cfg['test'] == "MWU":
        _, p = stats.mannwhitneyu(llm, baseline, alternative='greater')
        test_name = "Mann-Whitney U"
    else:
        _, p = stats.ttest_ind(llm, baseline, alternative='greater')
        test_name = "T-Test"
        
    print(f"  Baseline Mean: {mean_b:.2f}")
    print(f"  LLM Mean:      {mean_l:.2f}")
    print(f"  Improvement:   {imp:+.2f}%")
    print(f"  P-Value:       {p:.6f} ({test_name})")
    
    return p < 0.05

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--internal":
        run_engine_instance(sys.argv[2], sys.argv[3], sys.argv[4])
        sys.exit(0)

    print("Starting Selective 500.3 & 750.3 Verification...")
    print("===========================================")
    
    for idx, test in enumerate(TESTS):
        print(f"\nTEST {idx+1}/{len(TESTS)}")
        if run_test(test):
            print(f"VERDICT: ✅ WIN CONFIRMED")
        else:
            print(f"VERDICT: ❌ NO SIGNAL")
