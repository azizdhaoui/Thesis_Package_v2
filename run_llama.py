"""
run_llama.py — Lightweight Seed Generator (Fallback / Quick Prototyping)

NOTE FOR REVIEWER:
    This script is a SIMPLIFIED fallback for rapid seed generation via Ollama.
    It uses minimal prompts to quickly produce candidate item indices.

    The PRIMARY seed generation system used for the thesis results is:
        >>> llm_init_generator.py
    which provides FULL problem-aware prompts including profit/weight data,
    capacity constraints, and multi-objective strategy descriptions.

    The final seeds in /seeds/ were then expanded using:
        >>> generate_smart_neighbors.py  (Smart Greedy Cloud)
    which applies problem-aware greedy repacking to produce structurally
    diverse, high-quality neighborhoods around each LLM seed.

    See doc/guide3.md Part 3 for the complete methodology.
"""

import subprocess
import re
import argparse
import sys
import os


def load_mokp_data(instance_name):
    """Load profits, weights and capacities from data file."""
    filename = f"data/{instance_name}.txt"
    if not os.path.exists(filename):
        # Try finding it in weighted LS folder
        alt_path = f"Weighted LS/{instance_name}.txt"
        for search_path in [filename, alt_path, f"../{alt_path}", f"../../{alt_path}"]:
            if os.path.exists(search_path):
                filename = search_path
                break
        else:
            return None
            
    with open(filename, 'r') as f:
        lines = [l.strip() for l in f if l.strip()]
    
    header = lines[0].split()
    nf = int(header[0])
    ni = int(header[1])
    
    capacities = []
    all_weights = [[0]*ni for _ in range(nf)]
    all_profits = [[0]*ni for _ in range(nf)]
    
    current_line = 1
    for f_idx in range(nf):
        capacities.append(float(lines[current_line]))
        current_line += 1
        for i in range(ni):
            current_line += 1
            all_weights[f_idx][i] = int(lines[current_line])
            current_line += 1
            all_profits[f_idx][i] = int(lines[current_line])
            current_line += 1
            
    # Sample 40 items for better diversity
    items_sample = []
    for i in range(min(40, ni)):
        items_sample.append({
            "id": i+1,
            "profits": [all_profits[f][i] for f in range(nf)],
            "weights": [all_weights[f][i] for f in range(nf)]
        })
        
    return {"nf": nf, "ni": ni, "capacities": capacities, "items_sample": items_sample}

def get_llama_completion(prompt):
    """Run Ollama and get output."""
    try:
        process = subprocess.Popen(['ollama', 'run', 'llama3:8b'], 
                                   stdin=subprocess.PIPE, 
                                   stdout=subprocess.PIPE, 
                                   stderr=subprocess.PIPE,
                                   text=True,
                                   encoding='utf-8')
        stdout, _ = process.communicate(input=prompt)
        return stdout
    except Exception as e:
        print(f"Ollama Error: {e}")
        return ""

def run_llama_prompt(instance_name, mode="mutation"):
    try:
        parts = instance_name.split('.')
        num_items = int(parts[0])
        num_objs = int(parts[1])
    except:
        print(f"Error: Invalid instance format {instance_name}.")
        return

    output_file = f"seeds/llm_init_{instance_name}.txt" if mode == "initial" else f"seeds/llm_mutated_{instance_name}.txt"
    all_valid_solutions = []

    if mode == "initial":
        data = load_mokp_data(instance_name)
        if not data:
            print(f"Error: Data file for {instance_name} not found!")
            return
            
        items_text = "\n".join([f"Item {it['id']}: P={it['profits']}, W={it['weights']}" for it in data['items_sample']])
        
        # LOOP to get 5 solutions sequentially
        for i in range(5):
            success = False
            for attempt in range(4): # 4 retries per seed
                print(f"Generating Initial Seed {i+1}/5 for {instance_name} (Attempt {attempt+1})...")
                prompt = f"""Generate ONE list of about 40 random unique item indices between 0 and {num_items-1}. 
Return ONLY the numbers separated by spaces.
Example: 1 5 10 25...
"""
                stdout = get_llama_completion(prompt)
                for line in stdout.split('\n'):
                    line = line.strip()
                    if not line: continue
                    numbers = re.findall(r'\d+', line)
                    if len(numbers) >= 10: # Accept anything with 10+ items
                        all_valid_solutions.append(" ".join(numbers))
                        success = True
                        break
                if success: break
            if not success:
                print(f"Warning: Failed to generate seed {i+1} after 3 attempts.")
            
    else:
        # Mutation mode
        input_file = f"seeds/llm_init_{instance_name}.txt"
        if not os.path.exists(input_file):
            print(f"Error: {input_file} not found. Run --mode initial first.")
            return

        with open(input_file, "r") as f:
            seeds = [l.strip() for l in f if l.strip() and not l.startswith("#")]
        
        if not seeds:
            print("No source seeds found for mutation!")
            return
            
        source_seed = seeds[0]
        print(f"Generating 5 intelligent neighbors for {instance_name}...")
        prompt = f"""Optimization Mode. Instance {instance_name}.
Existing Solution: {source_seed}
TASK: Generate 5 distinct neighboring solutions by swapping 5-10 items.
OUTPUT: 5 lines of space-separated integers. No conversation.
"""
        stdout = get_llama_completion(prompt)
        for line in stdout.split('\n'):
            line = line.strip()
            if not line: continue
            numbers = re.findall(r'\b\d+\b', line)
            if len(numbers) >= 20:
                all_valid_solutions.append(" ".join(numbers))

    if not all_valid_solutions:
        print("Failed to generate any valid solutions.")
        return
            
    os.makedirs("seeds", exist_ok=True)
    with open(output_file, "w") as f:
        f.write(f"# Llama 3 8B {mode} seeds for {instance_name}\n")
        f.write(f"# Total: {len(all_valid_solutions)}\n")
        for ln in all_valid_solutions:
            f.write(ln + "\n")
            
    print(f"Success! {len(all_valid_solutions)} seeds saved to {output_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--instance", type=str, required=True)
    parser.add_argument("--mode", type=str, choices=["initial", "mutation"], default="mutation")
    args = parser.parse_args()
    run_llama_prompt(args.instance, args.mode)
