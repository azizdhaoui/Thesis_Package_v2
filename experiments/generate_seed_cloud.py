import argparse
import random
import os

def generate_cloud(input_file, output_file, num_items, radius=0.05, num_neighbors=50):
    with open(input_file, 'r') as f:
        lines = f.readlines()
        
    solutions = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith('#'):
            continue
            
        indices = [int(x) for x in line.split()]
        solutions.append(set(indices))
        
    num_to_flip = max(1, int(num_items * radius))
    
    with open(output_file, 'w') as f:
        f.write("# LLM Seed Cloud Generated with radius {:.2f}\n".format(radius))
        sol_idx = 1
        for orig_sol in solutions:
            # Write original
            f.write(f"# Original Sol {sol_idx}\n")
            f.write(" ".join(map(str, sorted(orig_sol))) + "\n")
            
            # Write neighbors
            for n in range(num_neighbors):
                f.write(f"# Neighbor {n+1} of Sol {sol_idx}\n")
                
                # Create a neighbor by flipping num_to_flip items
                neighbor = set(orig_sol)
                items_to_flip = random.sample(range(num_items), num_to_flip)
                for item in items_to_flip:
                    if item in neighbor:
                        neighbor.remove(item)
                    else:
                        neighbor.add(item)
                
                f.write(" ".join(map(str, sorted(neighbor))) + "\n")
            sol_idx += 1
            
    print(f"Generated {len(solutions)} original seeds + {len(solutions)*num_neighbors} neighbors in {output_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, required=True, help="Input LLM seed file")
    parser.add_argument("--output", type=str, required=True, help="Output cloud file")
    parser.add_argument("--items", type=int, required=True, help="Number of total items in the instance")
    parser.add_argument("--radius", type=float, default=0.05, help="Percentage of items to flip (default 0.05)")
    parser.add_argument("--neighbors", type=int, default=50, help="Number of neighbors per seed")
    
    args = parser.parse_args()
    generate_cloud(args.input, args.output, args.items, args.radius, args.neighbors)
