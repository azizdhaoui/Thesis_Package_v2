"""
LLM-Guided Initial Population Generator for MOKP (V2)
Based on LLMOA prompt engineering framework and Proximate Optimality Principle (POP)

This script:
1. Loads a Multi-Objective Knapsack Problem instance
2. Generates a high-quality "Greedy Seed" solution
3. Uses Ollama (llama3:8b) to generate diverse initial solutions near the seed
4. Ensures all generated solutions are strictly feasible and fully saturated
5. Saves solutions for reproducible experiments
"""

import os
import subprocess
import random
import re
from typing import List, Tuple

class MOKPInstance:
    """Represents a Multi-Objective Knapsack Problem instance."""
    def __init__(self, filepath: str):
        self.filepath = filepath
        self.n_objectives = 0
        self.n_items = 0
        self.capacities: List[float] = []
        self.weights: List[List[int]] = []
        self.profits: List[List[int]] = []
        self._load()
    
    def _load(self):
        with open(self.filepath, 'r') as f:
            lines = [l.strip() for l in f.readlines() if l.strip()]
        header = lines[0].split()
        self.n_objectives = int(header[0])
        self.n_items = int(header[1])
        self.weights = [[] for _ in range(self.n_objectives)]
        self.profits = [[] for _ in range(self.n_objectives)]
        
        idx = 1
        for obj in range(self.n_objectives):
            self.capacities.append(float(lines[idx]))
            idx += 1
            for item in range(self.n_items):
                idx += 1 # skip item index
                self.weights[obj].append(int(lines[idx]))
                idx += 1
                self.profits[obj].append(int(lines[idx]))
                idx += 1
    
    def evaluate(self, solution: List[int]) -> Tuple[List[float], List[float]]:
        obj_values = [0.0] * self.n_objectives
        consumed = [0.0] * self.n_objectives
        for item in solution:
            for obj in range(self.n_objectives):
                obj_values[obj] += self.profits[obj][item]
                consumed[obj] += self.weights[obj][item]
        return obj_values, consumed
    
    def is_feasible(self, solution: List[int]) -> bool:
        _, consumed = self.evaluate(solution)
        for obj in range(self.n_objectives):
            if consumed[obj] > self.capacities[obj]:
                return False
        return True
    
    def greedy_solution(self, weight_vector: List[float]) -> List[int]:
        ratios = []
        for i in range(self.n_items):
            weighted_profit = sum(weight_vector[obj] * self.profits[obj][i] for obj in range(self.n_objectives))
            total_weight = sum(self.weights[obj][i] for obj in range(self.n_objectives))
            if total_weight > 0:
                ratios.append((weighted_profit / total_weight, i))
            else:
                ratios.append((float('inf'), i))
        
        ratios.sort(reverse=True)
        solution = []
        consumed = [0.0] * self.n_objectives
        
        for _, item in ratios:
            can_add = True
            for obj in range(self.n_objectives):
                if consumed[obj] + self.weights[obj][item] > self.capacities[obj]:
                    can_add = False
                    break
            
            if can_add:
                solution.append(item)
                for obj in range(self.n_objectives):
                    consumed[obj] += self.weights[obj][item]
        return solution

    def get_top_items(self, n_top: int = 20) -> List[List[Tuple[int, float]]]:
        """Returns the top items by profit-to-weight ratio for each objective."""
        top_items_per_obj = []
        for obj in range(self.n_objectives):
            ratios = []
            for i in range(self.n_items):
                ratio = self.profits[obj][i] / self.weights[obj][i] if self.weights[obj][i] > 0 else 0
                ratios.append((i, ratio))
            ratios.sort(key=lambda x: x[1], reverse=True)
            top_items_per_obj.append(ratios[:n_top])
        return top_items_per_obj

def call_ollama(prompt: str, model: str = "llama3:8b") -> str:
    try:
        import sys
        print(f"    [Calling Ollama...]", end=" ", flush=True)
        result = subprocess.run(
            ["ollama", "run", model],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=300,
            encoding='utf-8'
        )
        print(f"OK ({len(result.stdout)} chars)", flush=True)
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT (300s)", flush=True)
        return ""
    except Exception as e:
        print(f"FAILED: {e}", flush=True)
        return ""

def get_instance_strategy(n_items: int, n_objectives: int) -> dict:
    if n_items <= 300: size = "small"
    elif n_items <= 600: size = "medium"
    else: size = "large"
    
    strategies = {
        ("small", 2): {"name": "surgery", "mutation_rate": 0.01, "focus": "SURGICAL PRECISION. Make ONLY 1-2 tiny changes.", "tip": "Change ONLY 1-2 items MAX."},
        ("medium", 2): {"name": "balanced", "mutation_rate": 0.05, "focus": "Mostly exploitation with GENTLE exploration.", "tip": "Change 5-8% of items."},
        ("large", 2): {"name": "exploration", "mutation_rate": 0.20, "focus": "MAXIMIZE DIVERSITY. Explore different Pareto regions.", "tip": "Change 15-25% of items."},
        
        ("small", 3): {"name": "surgery_3d", "mutation_rate": 0.01, "focus": "SURGICAL 3D PRECISION. Make ONLY 1-2 tiny changes across all 3 objectives.", "tip": "Preserve baseline quality."},
        ("medium", 3): {"name": "cooperative", "mutation_rate": 0.10, "focus": "COOPERATIVE search across the 3D Pareto surface.", "tip": "Explore gaps between solutions."},
        ("large", 3): {"name": "max_exploration", "mutation_rate": 0.25, "focus": "MAXIMUM EXPLORATION. Very complex 3D Pareto surface.", "tip": "Change 20-30% of items."},
        
        ("small", 4): {"name": "high_dim_surgery", "mutation_rate": 0.02, "focus": "Navigate 4D trade-offs carefully.", "tip": "Change 2-3 items MAX."},
        ("medium", 4): {"name": "high_dim_cooperative", "mutation_rate": 0.12, "focus": "COOPERATIVE search across the 4D Pareto surface.", "tip": "Change 10-15% of items."},
        ("large", 4): {"name": "high_dim_exploration", "mutation_rate": 0.30, "focus": "MAXIMUM EXPLORATION. Massive 4D search space.", "tip": "Change 25-35% of items."}
    }
    return strategies.get((size, n_objectives), strategies[("medium", n_objectives)])

def get_diverse_strategy(instance: MOKPInstance, solution_index: int) -> dict:
    """Returns a UNIQUE exploration strategy for each of the 10 seeds."""
    n_obj = instance.n_objectives
    strategies = []
    
    # 1. Individual Objective Specialists (Expert Mode)
    for obj in range(n_obj):
        strategies.append({
            "name": f"Obj-{obj+1} Specialist",
            "directive": f"MAXIMIZE OBJECTIVE {obj+1} AGGRESSIVELY. Use the items identified as top performers for Obj {obj+1}.",
            "focus_obj": obj
        })
    
    # 2. Balanced Generalist (Standard Mode)
    strategies.append({
        "name": "Balanced Generalist",
        "directive": "BALANCE ALL OBJECTIVES equally. Pick items that appear in the top-20 lists of MULTIPLE objectives.",
        "focus_obj": None
    })
    
    # 3. Efficiency/Density Expert (POP Mode)
    strategies.append({
        "name": "Efficiency Expert",
        "directive": "MAXIMIZE PROFIT DENSITY. Focus on items with the highest profit-to-weight ratios across all lists.",
        "focus_obj": None
    })
    
    # 4. Trade-off Navigators (Multi-Obj Mode)
    if n_obj >= 3:
        import itertools
        for pair in itertools.combinations(range(n_obj), 2):
            strategies.append({
                "name": f"Obj {pair[0]+1}-{pair[1]+1} Bridge",
                "directive": f"BRIDGE OBJECTIVES {pair[0]+1} AND {pair[1]+1}. Find items that perform well in both of these objectives specifically.",
                "focus_obj": pair
            })
            if len(strategies) >= 10: break

    # 5. Fallbacks for diversity
    while len(strategies) < 10:
        strategies.append({
            "name": "Exploration Seed",
            "directive": "EXPLORE UNCONVENTIONAL COMBINATIONS. Mix high-ratio items with some items NOT in the top lists to ensure diversity.",
            "focus_obj": None
        })
    
    return strategies[solution_index % len(strategies)]

def generate_llm_prompt(instance: MOKPInstance, seed_solution: List[int], solution_index: int) -> str:
    strategy = get_instance_strategy(instance.n_items, instance.n_objectives)
    diverse = get_diverse_strategy(instance, solution_index - 1)
    obj_vals, consumed = instance.evaluate(seed_solution)
    
    top_items_data = instance.get_top_items(20)
    data_summary = ""
    for idx, obj_list in enumerate(top_items_data):
        item_strings = [f"{i}(r:{r:.2f})" for i, r in obj_list]
        data_summary += f"Obj {idx+1} Top Items: {', '.join(item_strings)}\n"
    
    return f"""You are an expert optimization scientist specializing in Large-Scale Knapsack Problems.

**Instance:** {instance.n_items} items, {instance.n_objectives} objectives
**Capacities:** {[int(c) for c in instance.capacities]}

**VALUABLE DATA - TOP ITEMS BY PROFIT/WEIGHT RATIO:**
{data_summary}

**YOUR UNIQUE STRATEGY (Solution {solution_index}/10):**
{diverse["directive"]}
(Aim for a solution that is structurally DIFFERENT from the baseline but retains high efficiency).

**Reference Baseline (Greedy):**
- Objectives achieved: {[int(v) for v in obj_vals]}
- Items selected: {len(seed_solution)}

**Your Task:**
Generate a high-quality list of item indices (0-based) that forms a feasible and high-profit knapsack.
1. Return ~{len(seed_solution)} indices total.
2. Ensure indices are within [0, {instance.n_items - 1}].
3. Follow your UNIQUE STRATEGY to diversify the population.

**Output Format:**
Return ONLY a comma-separated list of item indices. No text, no markdown.
Example: 4, 12, 45, 102, ..."""

def parse_llm_response(response: str, n_items: int) -> List[int]:
    solution = []
    response = response.replace('```', '').strip()
    numbers = re.findall(r'\d+', response)
    for num_str in numbers:
        try:
            num = int(num_str)
            if 0 <= num < n_items and num not in solution:
                solution.append(num)
        except ValueError:
            pass
    return solution

def repair_and_expand_solution(instance: MOKPInstance, solution: List[int]) -> List[int]:
    current = solution.copy()
    if not instance.is_feasible(current):
        item_values = []
        for item in current:
            total_profit = sum(instance.profits[obj][item] for obj in range(instance.n_objectives))
            total_weight = sum(instance.weights[obj][item] for obj in range(instance.n_objectives))
            efficiency = total_profit / total_weight if total_weight > 0 else 0
            item_values.append((efficiency, item))
        item_values.sort()
        
        for _, item in item_values:
            if instance.is_feasible(current): break
            current.remove(item)
            
    wv = [random.random() for _ in range(instance.n_objectives)]
    total = sum(wv)
    wv = [w / total for w in wv]
    
    all_items = []
    for i in range(instance.n_items):
        if i not in current:
            weighted_profit = sum(wv[obj] * instance.profits[obj][i] for obj in range(instance.n_objectives))
            total_weight = sum(instance.weights[obj][i] for obj in range(instance.n_objectives))
            eff = weighted_profit / total_weight if total_weight > 0 else 0
            all_items.append((eff, i))
            
    all_items.sort(reverse=True)
    consumed = instance.evaluate(current)[1]
    
    for _, item in all_items:
        can_add = True
        for obj in range(instance.n_objectives):
            if consumed[obj] + instance.weights[obj][item] > instance.capacities[obj]:
                can_add = False
                break
        if can_add:
            current.append(item)
            for obj in range(instance.n_objectives):
                consumed[obj] += instance.weights[obj][item]
                
    return current

def generate_initial_population(instance: MOKPInstance, n_solutions: int = 10, use_llm: bool = True) -> List[List[int]]:
    solutions = []
    
    # Generate 10 DIVERSE weight vectors to create structurally different greedy seeds
    weight_vectors = []
    # Extreme points (one per objective)
    for obj in range(instance.n_objectives):
        wv = [0.0] * instance.n_objectives
        wv[obj] = 1.0
        weight_vectors.append(wv)
    # Balanced point
    weight_vectors.append([1.0 / instance.n_objectives] * instance.n_objectives)
    
    # Pairwise combinations for 3+ objectives
    if instance.n_objectives >= 3:
        import itertools
        for pair in itertools.combinations(range(instance.n_objectives), 2):
            wv = [0.1] * instance.n_objectives
            wv[pair[0]] = 0.45
            wv[pair[1]] = 0.45
            weight_vectors.append(wv)
    
    # Fill remaining with diverse random vectors
    random.seed(42)  # Deterministic for reproducibility
    while len(weight_vectors) < n_solutions:
        wv = [random.uniform(0.1, 0.9) for _ in range(instance.n_objectives)]
        total = sum(wv)
        wv = [w / total for w in wv]
        weight_vectors.append(wv)
    random.seed()  # Reset to non-deterministic
        
    for i in range(n_solutions):
        weights = weight_vectors[i % len(weight_vectors)]
        seed = instance.greedy_solution(weights)
        
        if use_llm:
            prompt = generate_llm_prompt(instance, seed, i + 1)
            response = call_ollama(prompt)
            if response:
                parsed = parse_llm_response(response, instance.n_items)
                if parsed:
                    repaired = repair_and_expand_solution(instance, parsed)
                    if repaired:
                        solutions.append(repaired)
                        print(f"  [{i+1}/10] LLM-generated + expanded ({len(repaired)} items)")
                        continue
            print(f"  [{i+1}/10] Fallback to greedy seed")
            solutions.append(seed)
        else:
            solutions.append(seed)
    return solutions

def save_solutions(solutions: List[List[int]], filepath: str, instance: MOKPInstance):
    with open(filepath, 'w') as f:
        f.write(f"# LLM-Generated Initial Solutions for {instance.n_items}.{instance.n_objectives}\n")
        f.write("# Format: One solution per line, space-separated item indices\n")
        f.write(f"# Total solutions: {len(solutions)}\n")
        
        for i, sol in enumerate(solutions):
            obj_vals, _ = instance.evaluate(sol)
            f.write(f"# Solution {i+1}: Objectives = {[int(v) for v in obj_vals]}\n")
            f.write(' '.join(map(str, sol)) + '\n')

def main():
    instances = [
        "250.2", "500.2", "750.2",
        "250.3", "500.3", "750.3",
        "250.4", "500.4", "750.4"
    ]
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    seeds_dir = os.path.join(base_dir, "seeds")
    
    os.makedirs(seeds_dir, exist_ok=True)
    
    for name in instances:
        filepath = os.path.join(data_dir, f"{name}.txt")
        if not os.path.exists(filepath):
            print(f"Data file missing: {filepath}")
            continue
            
        print(f"\\n{'='*50}\\nProcessing {name}\\n{'='*50}")
        instance = MOKPInstance(filepath)
        print(f"Size: {instance.n_items} items, {instance.n_objectives} objectives")
        
        solutions = generate_initial_population(instance, n_solutions=10, use_llm=True)
        
        output_path = os.path.join(seeds_dir, f"llm_init_{name}.txt")
        save_solutions(solutions, output_path, instance)

if __name__ == "__main__":
    main()
