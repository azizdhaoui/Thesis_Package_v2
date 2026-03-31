import moacp_mut
import numpy as np
from scipy import stats
import time
import os
import sys
import subprocess

# Mutation Mastery Control Experiment
# This script proves that LLM seeds are the source of improvement, 
# not just the mutation heuristic.

RUNS = 50 

TESTS = [
    {
        "name": "250.3", 
        "i": "data/250.3.txt", 
        "w": "data/Weights_3obj_FQ100.txt", 
        "llm": "seeds/llm_smart_cloud_250.3.txt"
    },
    {
        "name": "500.3", 
        "i": "data/500.3.txt", 
        "w": "data/Weights_3obj_FQ100.txt", 
        "llm": "seeds/llm_smart_cloud_500.3.txt"
    },
    {
        "name": "750.3", 
        "i": "data/750.3.txt", 
        "w": "data/Weights_3obj_FQ100.txt", 
        "llm": "seeds/llm_smart_cloud_750.3.txt"
    },
    {
        "name": "250.4", 
        "i": "data/250.4.txt", 
        "w": "data/Weights_4obj_FQ40.txt", 
        "llm": "seeds/llm_smart_cloud_250.4.txt"
    }
]

def run_engine_instance(inst, weights, llm, f_mut=-2):
    llm_p = b"" if llm == "NONE" else llm.encode()
    moacp_mut.run_moacp_ex(inst.encode(), weights.encode(), llm_p, RUNS, f_mut)

def call_isolated(inst, weights, llm, f_mut=-2):
    cmd = [sys.executable, __file__, "--internal", inst, weights, llm, str(f_mut)]
    subprocess.run(cmd, check=True, capture_output=True)

def run_test(cfg):
    print(f"\n[{cfg['name']}]")
    print("-" * 20)
    
    # 1. Standard Baseline (No Mutation)
    print("  Running Baseline (No Mutation)...")
    call_isolated(cfg['i'], cfg['w'], "NONE", -1)
    with open("pareto_sizes.txt", "r") as f:
        baseline = [int(line.strip()) for line in f if line.strip()]
    
    # 2. Mutation Control (No Seeds, Mutation ON)
    print("  Running Control  (Mutation Only)...")
    call_isolated(cfg['i'], cfg['w'], "NONE", 0)
    with open("pareto_sizes.txt", "r") as f:
        mut_control = [int(line.strip()) for line in f if line.strip()]
        
    # 3. LLM Strategy (Seeds + Mutation)
    print("  Running LLM      (Seeds + Mutation)...")
    call_isolated(cfg['i'], cfg['w'], cfg['llm'], 0)
    with open("pareto_sizes.txt", "r") as f:
        llm = [int(line.strip()) for line in f if line.strip()]
    
    # Analyze
    m_b = np.mean(baseline)
    m_m = np.mean(mut_control)
    m_l = np.mean(llm)
    
    _, p_m = stats.mannwhitneyu(mut_control, baseline, alternative='greater')
    _, p_l = stats.mannwhitneyu(llm, mut_control, alternative='greater')
    
    print(f"  Means: Baseline={m_b:.2f} | MutationOnly={m_m:.2f} | LLM+Mutation={m_l:.2f}")
    print(f"  Mutation vs Baseline: p={p_m:.6f}")
    print(f"  LLM vs MutationOnly:  p={p_l:.6f}")
    
    if p_l < 0.05:
        print("  VERDICT: ✅ LLM seeds are the significant driver.")
    else:
        print("  VERDICT: ❌ LLM advantage not clear over mutation.")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--internal":
        run_engine_instance(sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]))
        sys.exit(0)

    print("STRICT SCIENTIFIC CONTROL: Mutation vs LLM Seeding")
    print("================================================")
    for test in TESTS:
        run_test(test)
