import sys
import random

def load_mokp(filename):
    with open(filename, 'r') as f:
        lines = [l.strip() for l in f if l.strip()]
    nf, ni = map(int, lines[0].split())
    capacities = []
    weights = [[] for _ in range(nf)]
    profits = [[] for _ in range(nf)]
    
    idx = 1
    for f_idx in range(nf):
        capacities.append(float(lines[idx]))
        idx += 1
        for i in range(ni):
            idx += 1 # skip item index
            weights[f_idx].append(int(lines[idx]))
            idx += 1
            profits[f_idx].append(int(lines[idx]))
            idx += 1
            
    return nf, ni, capacities, weights, profits

def generate_smart_neighbors(instance_name="250.3"):
    nf, ni, capacities, weights, profits = load_mokp(f"data/{instance_name}.txt")
    
    seeds = []
    with open(f"seeds/llm_init_{instance_name}.txt", "r") as f:
        for line in f:
            if not line.startswith("#") and line.strip():
                seeds.append([int(x) for x in line.strip().split()])
                
    # Calculate profit/weight ratios for greedy addition
    ratios = []
    for i in range(ni):
        tot_prof = sum(profits[f][i] for f in range(nf))
        tot_weight = sum(weights[f][i] / capacities[f] for f in range(nf))
        ratios.append((i, tot_prof / tot_weight if tot_weight > 0 else 0))
        
    all_smarts = []
    random.seed(42) # Deterministic runs
    
    for seed in seeds:
        all_smarts.append(seed) # keep the original intact
        # Generate 5 smart neighbors for each seed
        for n_idx in range(5):
            neighbor = set(seed)
            # 1. Remove 3 to 8 items randomly to create 'space'
            num_remove = random.randint(3, 8)
            to_remove = random.sample(list(neighbor), num_remove)
            for item in to_remove:
                neighbor.remove(item)
                
            # 2. Add some slight variation to the greedy sorting to ensure distinct neighbors
            # For each neighbor, we lightly jitter the greedy ratio
            jittered_ratios = [(i, r * random.uniform(0.9, 1.1)) for i, r in ratios]
            jittered_ratios.sort(key=lambda x: x[1], reverse=True)
                
            # Calculate remaining capacity
            rem_cap = list(capacities)
            for item in neighbor:
                for f in range(nf):
                    rem_cap[f] -= weights[f][item]
                    
            # 3. Greedily add new items
            for item, _ in jittered_ratios:
                if item in neighbor:
                    continue
                can_add = True
                for f in range(nf):
                    if rem_cap[f] < weights[f][item]:
                        can_add = False
                        break
                if can_add:
                    neighbor.add(item)
                    for f in range(nf):
                        rem_cap[f] -= weights[f][item]
                        
            all_smarts.append(list(neighbor))
            
    with open(f"seeds/llm_smart_cloud_{instance_name}.txt", "w") as f:
        f.write("# Smart LLM generated neighbors (Greedy Repacking Structure)\n")
        f.write(f"# Total: {len(all_smarts)}\n")
        idx = 1
        for n in all_smarts:
            f.write(f"# Sol {idx}\n")
            f.write(" ".join(map(str, sorted(n))) + "\n")
            idx += 1
            
    print(f"Smart neighbors generated for {instance_name}: {len(all_smarts)} total seeds.")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        generate_smart_neighbors(sys.argv[1])
    else:
        # Batch generate for all relevant instances
        target_instances = ["250.2", "250.3", "250.4", "500.2", "500.3", "500.4", "750.2", "750.3", "750.4"]
        for inst in target_instances:
            try:
                generate_smart_neighbors(inst)
            except FileNotFoundError:
                print(f"Skipping {inst}: No initial seeds found.")
