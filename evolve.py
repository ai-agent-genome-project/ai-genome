"""
evolve.py — Main evolution loop.

Runs the full pipeline:
  Seeds → Breed → Express → Evaluate → Select → Breed → ...

Usage:
  python evolve.py                    # Mock mode (no API needed)
  python evolve.py --live             # Live mode (needs ANTHROPIC_API_KEY)
  python evolve.py --generations 6    # Run 6 generations
  python evolve.py --population 8     # 8 offspring per generation
"""

import argparse
import json
import os
import random
from datetime import datetime

from genome import Genome
from seeds import create_all_seeds
from expression import express, render_prompt
from breeder import breed_generation, BreedingConfig
from evaluator import evaluate_generation, EvalResult


def select_parents(results: list[EvalResult], genomes: dict[str, Genome],
                   top_k: int = 3, wildcard: bool = True) -> list[Genome]:
    """
    Select parents for the next generation.
    
    Takes top_k performers + optionally one random "wildcard" to maintain diversity.
    """
    parents = []
    for r in results[:top_k]:
        if r.genome_name in genomes:
            parents.append(genomes[r.genome_name])

    # Wildcard: random non-top performer to maintain genetic diversity
    if wildcard and len(results) > top_k:
        remaining = [r for r in results[top_k:]]
        if remaining:
            wildcard_result = random.choice(remaining)
            if wildcard_result.genome_name in genomes:
                parents.append(genomes[wildcard_result.genome_name])
                print(f"  🎲 Wildcard parent: {wildcard_result.genome_name} "
                      f"(fitness: {wildcard_result.fitness:.1f})")

    return parents


def compute_population_stats(genomes: list[Genome]) -> dict:
    """Compute diversity and convergence metrics for a generation."""
    from expression import express
    
    all_genes = {}
    for g in genomes:
        phenotype = express(g)
        for gene, val in phenotype.expressed_genes.items():
            if gene not in all_genes:
                all_genes[gene] = []
            all_genes[gene].append(val)

    stats = {}
    for gene, values in all_genes.items():
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        stats[gene] = {"mean": round(mean, 1), "variance": round(variance, 1)}

    # Overall diversity = average variance across all genes
    avg_variance = sum(s["variance"] for s in stats.values()) / len(stats)
    return {
        "gene_stats": stats,
        "avg_variance": round(avg_variance, 1),
        "population_size": len(genomes),
    }


def run_evolution(
    generations: int = 4,
    population_size: int = 6,
    top_k: int = 3,
    mock: bool = True,
    save_dir: str = "evolution_run",
    tournament_rounds: int = 20,
):
    """Run the full evolutionary loop."""
    
    os.makedirs(save_dir, exist_ok=True)
    
    print("╔══════════════════════════════════════════════════════════════════════╗")
    print("║              AI PERSONALITY EVOLUTION ENGINE v0.1                   ║")
    print("╚══════════════════════════════════════════════════════════════════════╝")
    print(f"\n  Config:")
    print(f"    Generations:     {generations}")
    print(f"    Population size: {population_size}")
    print(f"    Selection top-k: {top_k}")
    print(f"    Mode:            {'MOCK' if mock else 'LIVE'}")
    print(f"    Output dir:      {save_dir}/")
    
    # ── Initialize with seeds ────────────────────────────────────────────
    seeds = create_all_seeds()
    current_genomes = {g.name: g for g in seeds}
    
    print(f"\n  Seed personalities: {', '.join(g.name for g in seeds)}")
    
    # Save seeds
    gen_dir = os.path.join(save_dir, "gen_0_seeds")
    os.makedirs(gen_dir, exist_ok=True)
    for g in seeds:
        g.save(os.path.join(gen_dir, f"{g.name}.dna.json"))
    
    # Display seed phenotypes
    print(f"\n{'━' * 70}")
    print("  SEED PHENOTYPES")
    print(f"{'━' * 70}")
    for g in seeds:
        phenotype = express(g)
        top_traits = sorted(phenotype.traits.items(), key=lambda x: -x[1])[:3]
        active = len(phenotype.active_interactions)
        print(f"\n  {g.name}:")
        print(f"    Top traits: {', '.join(f'{t}={v:.0f}' for t,v in top_traits)}")
        print(f"    Active epistasis: {active} rules")

    # ── Evaluate seeds ───────────────────────────────────────────────────
    print(f"\n\n{'━' * 70}")
    print("  EVALUATING SEEDS")
    print(f"{'━' * 70}")
    results = evaluate_generation(seeds, mock=mock, tournament_rounds=tournament_rounds)
    
    evolution_log = []
    parents = select_parents(results, current_genomes, top_k=top_k)
    
    # ── Evolution loop ───────────────────────────────────────────────────
    for gen in range(1, generations + 1):
        print(f"\n\n{'━' * 70}")
        print(f"  GENERATION {gen}")
        print(f"{'━' * 70}")
        
        # Breed
        config = BreedingConfig()
        
        # Adaptive mutation: increase if diversity is low
        if gen > 1:
            stats = compute_population_stats(list(current_genomes.values()))
            if stats["avg_variance"] < 100:
                config.mutation_strength = 15.0
                config.mutation_rate = 0.20
                print(f"  ⚠ Low diversity (var={stats['avg_variance']:.1f}), increasing mutation rate")
            elif stats["avg_variance"] < 50:
                config.mutation_strength = 20.0
                config.mutation_rate = 0.25
                config.novel_epistasis_rate = 0.10
                print(f"  ⚠⚠ Very low diversity, aggressive mutation + novel epistasis")
        
        offspring = breed_generation(parents, gen, population_size, config)
        
        # Save offspring genomes
        gen_dir = os.path.join(save_dir, f"gen_{gen}")
        os.makedirs(gen_dir, exist_ok=True)
        for g in offspring:
            g.save(os.path.join(gen_dir, f"{g.name}.dna.json"))
        
        # Display offspring
        for g in offspring:
            phenotype = express(g)
            top_traits = sorted(phenotype.traits.items(), key=lambda x: -x[1])[:3]
            active = len(phenotype.active_interactions)
            print(f"\n  {g.name} ({g.parent_a} × {g.parent_b}):")
            print(f"    Top traits: {', '.join(f'{t}={v:.0f}' for t,v in top_traits)}")
            print(f"    Active epistasis: {active} rules")
            if phenotype.active_interactions:
                for desc in phenotype.active_interactions[:2]:
                    print(f"      ⚡ {desc}")
        
        # Evaluate
        results = evaluate_generation(offspring, mock=mock, tournament_rounds=tournament_rounds)
        
        # Log
        gen_log = {
            "generation": gen,
            "offspring": [r.genome_name for r in results],
            "fitness_scores": {r.genome_name: round(r.fitness, 2) for r in results},
            "best": results[0].genome_name,
            "best_fitness": round(results[0].fitness, 2),
        }
        
        stats = compute_population_stats(offspring)
        gen_log["diversity"] = stats["avg_variance"]
        evolution_log.append(gen_log)
        
        # Update genome registry
        current_genomes = {g.name: g for g in offspring}
        
        # Select parents for next generation
        parents = select_parents(results, current_genomes, top_k=top_k)
        
        print(f"\n  Generation {gen} best: {results[0].genome_name} "
              f"(fitness: {results[0].fitness:.1f})")
        print(f"  Population diversity: {stats['avg_variance']:.1f}")
    
    # ── Final report ─────────────────────────────────────────────────────
    print(f"\n\n{'═' * 70}")
    print("  EVOLUTION COMPLETE")
    print(f"{'═' * 70}")
    
    print(f"\n  Final top personality: {results[0].genome_name}")
    best_genome = current_genomes[results[0].genome_name]
    best_phenotype = express(best_genome)
    best_prompt = render_prompt(best_genome, best_phenotype)
    
    print(f"\n  Trait profile:")
    for trait, val in sorted(best_phenotype.traits.items(), key=lambda x: -x[1]):
        bar = "█" * int(val / 5) + "░" * (20 - int(val / 5))
        print(f"    {trait:20s} {bar} {val:.1f}")
    
    print(f"\n  Active epistasis ({len(best_phenotype.active_interactions)} rules):")
    for desc in best_phenotype.active_interactions:
        print(f"    ⚡ {desc}")
    
    print(f"\n  Lineage: ", end="")
    lineage = [best_genome.name]
    g = best_genome
    while g.parent_a:
        lineage.append(f"{g.parent_a}×{g.parent_b}")
        # Can't trace further without loading parent genomes
        break
    print(" ← ".join(lineage))
    
    # Save results
    with open(os.path.join(save_dir, "evolution_log.json"), 'w') as f:
        json.dump(evolution_log, f, indent=2)
    
    with open(os.path.join(save_dir, "best_system_prompt.txt"), 'w') as f:
        f.write(best_prompt)
    
    best_genome.save(os.path.join(save_dir, "best_genome.dna.json"))
    
    print(f"\n  Saved to {save_dir}/")
    print(f"    evolution_log.json      — generation-by-generation metrics")
    print(f"    best_genome.dna.json    — best genome (loadable)")
    print(f"    best_system_prompt.txt  — ready-to-use system prompt")
    
    # Print the system prompt
    print(f"\n{'━' * 70}")
    print("  BEST PERSONALITY — SYSTEM PROMPT")
    print(f"{'━' * 70}\n")
    print(best_prompt)
    
    return results, current_genomes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI Personality Evolution Engine")
    parser.add_argument("--live", action="store_true", help="Use live Claude API (needs ANTHROPIC_API_KEY)")
    parser.add_argument("--generations", type=int, default=6, help="Number of generations")
    parser.add_argument("--population", type=int, default=6, help="Offspring per generation")
    parser.add_argument("--top-k", type=int, default=3, help="Parents selected per generation")
    parser.add_argument("--tournament-rounds", type=int, default=20, help="Tournament rounds per eval")
    parser.add_argument("--output", type=str, default=None, help="Output directory")
    
    args = parser.parse_args()
    
    if args.output is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output = f"evolution_{timestamp}"
    
    run_evolution(
        generations=args.generations,
        population_size=args.population,
        top_k=args.top_k,
        mock=not args.live,
        save_dir=args.output,
        tournament_rounds=args.tournament_rounds,
    )
