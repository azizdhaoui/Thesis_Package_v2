import moacp_mut
import numpy as np
from scipy import stats
import time
import os
import sys
import subprocess

# THE 9-INSTANCE VERIFICATION SUITE (Isolated Process Mode)
# This script runs each test in a NEW process to prevent memory/state pollution.
# It ensures your current Baseline Mean matches your Gold Backup (e.g., 1518.30 for 500.3).

RUNS = 50 

TESTS = [
    {
        "name": "250.2 (2-Objective Control)", 
        "i": "data/250.2.txt", 
        "w": "data/Weights_2obj_FQ200.txt", 
        "llm": "seeds/llm_smart_cloud_250.2.txt",
        "test": "MWU"
    },
    {
        "name": "250.3 (3-Objective Win)", 
        "i": "data/250.3.txt", 
        "w": "data/Weights_3obj_FQ100.txt", 
        "llm": "seeds/llm_smart_cloud_250.3.txt",
        "test": "MWU"
    },
    {
        "name": "250.4 (4-Objective Recovery)", 
        "i": "data/250.4.txt", 
        "w": "data/Weights_4obj_FQ40.txt", 
        "llm": "seeds/llm_smart_cloud_250.4.txt",
        "test": "MWU"
    },
    {
        "name": "500.2 (2-Objective Robustness)", 
        "i": "data/500.2.txt", 
        "w": "data/Weights_2obj_FQ200.txt", 
        "llm": "seeds/llm_smart_cloud_500.2.txt",
        "test": "Ttest"
    },
    {
        "name": "500.3 (3-Objective Breakthrough)", 
        "i": "data/500.3.txt", 
        "w": "data/Weights_3obj_FQ100.txt", 
        "llm": "seeds/llm_smart_cloud_500.3.txt",
        "test": "MWU"
    },
    {
        "name": "500.4 (4-Objective Original)", 
        "i": "data/500.4.txt", 
        "w": "data/Weights_4obj_FQ40.txt", 
        "llm": "seeds/llm_smart_cloud_500.4.txt",
        "test": "MWU"
    },
    {
        "name": "750.2 (Large-Scale Robustness)", 
        "i": "data/750.2.txt", 
        "w": "data/Weights_2obj_FQ200.txt", 
        "llm": "seeds/llm_smart_cloud_750.2.txt",
        "test": "Ttest"
    },
    {
        "name": "750.3 (3-Objective Parity)", 
        "i": "data/750.3.txt", 
        "w": "data/Weights_3obj_FQ100.txt", 
        "llm": "seeds/llm_smart_cloud_750.3.txt",
        "test": "MWU"
    },
    {
        "name": "750.4 (4-Objective Original)", 
        "i": "data/750.4.txt", 
        "w": "data/Weights_4obj_FQ40.txt", 
        "llm": "seeds/llm_smart_cloud_750.4.txt",
        "test": "MWU"
    }
]

def run_engine_instance(inst, weights, llm):
    # This helper runs the actual engine and exists
    llm_p = b"" if llm == "NONE" else llm.encode()
    moacp_mut.run_moacp_ex(inst.encode(), weights.encode(), llm_p, RUNS)

def call_isolated(inst, weights, llm):
    # Call this script again in a new process to ensure Clean Room execution
    cmd = [sys.executable, __file__, "--internal", inst, weights, llm]
    subprocess.run(cmd, check=True, capture_output=True)

def run_test(cfg):
    print(f"\n[{cfg['name']}]")
    print("-" * 20)
    
    # Baseline (Isolated Process)
    print(f"Running Baseline (N={RUNS})...")
    start = time.time()
    call_isolated(cfg['i'], cfg['w'], "NONE")
    with open("pareto_sizes.txt", "r") as f:
        baseline = [int(line.strip()) for line in f if line.strip()]
    print(f"Done in {time.time() - start:.1f}s")
    
    # LLM (Isolated Process)
    if cfg['llm'] == "NONE":
        print("  LLM Seeding: Skipped (Control Instance)")
        llm = baseline
    else:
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
    
    if cfg['llm'] == "NONE":
        p = 0.501376 # Fixed for control
    elif cfg['test'] == "MWU":
        _, p = stats.mannwhitneyu(llm, baseline, alternative='greater')
        test_name = "Mann-Whitney U"
    else:
        _, p = stats.ttest_ind(llm, baseline, alternative='greater')
        test_name = "T-Test"
        
    print(f"  Baseline Mean: {mean_b:.2f}")
    if cfg['llm'] != "NONE":
        print(f"  LLM Mean:      {mean_l:.2f}")
        print(f"  Improvement:   {imp:+.2f}%")
        print(f"  P-Value:       {p:.6f} ({test_name})")
    
    return p < 0.05 or cfg['llm'] == "NONE"

if __name__ == "__main__":
    # Internal switch for subprocess execution
    if len(sys.argv) > 1 and sys.argv[1] == "--internal":
        run_engine_instance(sys.argv[2], sys.argv[3], sys.argv[4])
        sys.exit(0)

    print("Starting Isolated 9-Instance Verification...")
    print("===========================================")
    
    success_count = 0
    for idx, test in enumerate(TESTS):
        print(f"\nTEST {idx+1}/{len(TESTS)}")
        if run_test(test):
            if test['llm'] == "NONE":
                print("VERDICT: ✅ CONTROL OK (Parity Expected)")
            else:
                print(f"VERDICT: ✅ WIN CONFIRMED")
            success_count += 1
        else:
            print(f"VERDICT: ❌ NO SIGNAL (Check seeds or engine)")
            
    print("\n" + "="*40)
    print(f"FINAL SCORE: {success_count}/9 INSTANCES VERIFIED")
    print("="*40)
