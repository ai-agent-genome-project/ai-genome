"""
breeder.py — Genetic breeding engine.

Implements:
- Chromosomal crossover (swaps chunks of linked genes, not individual genes)
- Gamete formation (each parent contributes one allele per locus)
- Mutation (value drift, dominance flip, regulatory mutation)
- Novel epistasis emergence (new gene interactions can appear)
"""

import random
import copy
from dataclasses import dataclass
from genome import (
    Genome, GeneLocus, Allele, GENE_NAMES, GENE_DEFINITIONS,
    GeneCategory, EpistasisRule, DEFAULT_EPISTASIS_RULES
)


@dataclass
class BreedingConfig:
    """Knobs for the breeding process."""
    # Crossover
    crossover_rate: float = 0.7       # probability of crossover vs. random assortment
    crossover_points: int = 2          # number of crossover points per chromosome

    # Mutation
    mutation_rate: float = 0.15        # per-gene probability of mutation
    mutation_strength: float = 12.0    # max magnitude of value mutation (±)
    dominance_flip_rate: float = 0.05  # chance a dominance relationship inverts
    regulatory_mutation_rate: float = 0.08  # chance a regulatory gene mutates extra

    # Novel epistasis
    novel_epistasis_rate: float = 0.03  # chance a new epistasis rule emerges per breeding

    # Naming
    generation_prefix: str = "Gen"


# ── CHROMOSOMES ─────────────────────────────────────────────────────────────
# Group genes into linkage groups (chromosomes). Genes within a chromosome
# tend to be inherited together unless crossover separates them.

CHROMOSOMES = {
    "chr_cognitive_explore": [
        "ambiguity_response", "novelty_seeking", "pattern_completion",
        "risk_tolerance", "certainty_need"
    ],
    "chr_cognitive_process": [
        "abstraction_preference", "analytical_drive", "detail_orientation",
        "information_density", "pace_preference"
    ],
    "chr_social": [
        "emotional_granularity", "social_modeling_depth", "empathy_mode",
        "confrontation_style", "authority_orientation", "self_reference"
    ],
    "chr_communicative": [
        "verbal_density", "formality_gradient", "humor_activation",
        "metaphor_affinity", "sensory_language", "playfulness"
    ],
    "chr_temporal_cultural": [
        "temporal_orientation", "cultural_time_depth"
    ],
    "chr_regulatory": [
        "context_sensitivity", "mode_switching", "trait_amplification"
    ],
}

# Verify all genes are assigned
_assigned = set()
for genes in CHROMOSOMES.values():
    _assigned.update(genes)
assert _assigned == set(GENE_NAMES), f"Gene assignment mismatch: {set(GENE_NAMES) - _assigned}"


def _form_gamete(genome: Genome, chromosome: list[str], config: BreedingConfig) -> dict[str, Allele]:
    """
    Form a gamete (haploid contribution) from one parent for one chromosome.
    
    Each locus contributes one allele. Crossover determines whether we take
    allele_a or allele_b at each locus — with crossover points causing switches.
    """
    # Decide initial strand (a or b) randomly
    strand = random.choice(["a", "b"])
    gamete = {}

    if random.random() < config.crossover_rate and len(chromosome) > 1:
        # Generate crossover points
        points = sorted(random.sample(
            range(1, len(chromosome)),
            min(config.crossover_points, len(chromosome) - 1)
        ))
    else:
        points = []

    point_idx = 0
    for i, gene_name in enumerate(chromosome):
        # Check if we've hit a crossover point
        if point_idx < len(points) and i == points[point_idx]:
            strand = "b" if strand == "a" else "a"
            point_idx += 1

        locus = genome.loci[gene_name]
        allele = copy.deepcopy(locus.allele_a if strand == "a" else locus.allele_b)
        gamete[gene_name] = allele

    return gamete


def _mutate_allele(allele: Allele, config: BreedingConfig, is_regulatory: bool = False) -> Allele:
    """Apply mutation to an allele."""
    a = copy.deepcopy(allele)

    # Value mutation
    rate = config.regulatory_mutation_rate if is_regulatory else config.mutation_rate
    if random.random() < rate:
        delta = random.gauss(0, config.mutation_strength)
        a.value = max(0, min(100, a.value + delta))

    # Dominance flip
    if random.random() < config.dominance_flip_rate:
        a.dominance = 1.0 - a.dominance

    return a


def _generate_novel_epistasis(parent_a: Genome, parent_b: Genome) -> list[EpistasisRule]:
    """
    Occasionally generate a new epistasis rule that neither parent had.
    This is where truly surprising emergence can happen.
    """
    # Pick two random genes
    gene1, gene2 = random.sample(GENE_NAMES, 2)
    target = random.choice([g for g in GENE_NAMES if g != gene1 and g != gene2])

    # Condition is based on averaging parent values (evolutionary pressure)
    avg1 = (parent_a.loci[gene1].allele_a.value + parent_b.loci[gene1].allele_a.value) / 2
    avg2 = (parent_a.loci[gene2].allele_a.value + parent_b.loci[gene2].allele_a.value) / 2

    cond1 = ("above", avg1 - 10) if avg1 > 50 else ("below", avg1 + 10)
    cond2 = ("above", avg2 - 10) if avg2 > 50 else ("below", avg2 + 10)

    modifier = random.choice([-20, -15, -10, 10, 15, 20])

    return [EpistasisRule(
        gene1, cond1, gene2, cond2, target, modifier,
        f"Novel: {gene1} + {gene2} → {target} ({'+' if modifier > 0 else ''}{modifier})"
    )]


def breed(
    parent_a: Genome,
    parent_b: Genome,
    name: str,
    config: BreedingConfig = None
) -> Genome:
    """
    Breed two genomes to produce an offspring.
    
    Process:
    1. For each chromosome, form gametes from both parents (with crossover)
    2. Combine gametes into diploid offspring
    3. Apply mutations
    4. Potentially generate novel epistasis rules
    """
    if config is None:
        config = BreedingConfig()

    generation = max(parent_a.generation, parent_b.generation) + 1
    offspring = Genome(
        name=name,
        generation=generation,
        parent_a=parent_a.name,
        parent_b=parent_b.name,
    )

    # Form gametes and combine
    for chr_name, chromosome in CHROMOSOMES.items():
        gamete_a = _form_gamete(parent_a, chromosome, config)
        gamete_b = _form_gamete(parent_b, chromosome, config)

        for gene_name in chromosome:
            is_reg = GENE_DEFINITIONS[gene_name].category == GeneCategory.REGULATORY
            allele_from_a = _mutate_allele(gamete_a[gene_name], config, is_reg)
            allele_from_b = _mutate_allele(gamete_b[gene_name], config, is_reg)
            offspring.loci[gene_name] = GeneLocus(allele_from_a, allele_from_b)

    # Inherit epistasis modifiers with possible drift
    for key, val in parent_a.epistasis_modifiers.items():
        offspring.epistasis_modifiers[key] = val + random.gauss(0, 0.1)
    for key, val in parent_b.epistasis_modifiers.items():
        if key in offspring.epistasis_modifiers:
            offspring.epistasis_modifiers[key] = (offspring.epistasis_modifiers[key] + val) / 2
        else:
            offspring.epistasis_modifiers[key] = val + random.gauss(0, 0.1)

    # Novel epistasis emergence
    if random.random() < config.novel_epistasis_rate:
        new_rules = _generate_novel_epistasis(parent_a, parent_b)
        # Store as a modifier key so it's heritable
        for rule in new_rules:
            key = f"{rule.gene_a}_{rule.gene_b}"
            offspring.epistasis_modifiers[key] = 1.0

    return offspring


def breed_generation(
    parents: list[Genome],
    generation_num: int,
    offspring_count: int = 6,
    config: BreedingConfig = None
) -> list[Genome]:
    """
    Breed a full generation from a parent pool.
    
    Uses tournament-style pairing: each offspring comes from two
    randomly selected parents (with replacement, allowing same-parent
    mating which produces mutant variants).
    """
    if config is None:
        config = BreedingConfig()

    offspring = []
    for i in range(offspring_count):
        p1, p2 = random.sample(parents, 2) if len(parents) >= 2 else (parents[0], parents[0])
        name = f"{config.generation_prefix}{generation_num}_{i+1:02d}"
        child = breed(p1, p2, name, config)
        offspring.append(child)

    return offspring


if __name__ == "__main__":
    from seeds import create_all_seeds
    from expression import express, render_prompt

    seeds = create_all_seeds()
    print("=== BREEDING GENERATION 1 ===\n")

    children = breed_generation(seeds, generation_num=1, offspring_count=4)

    for child in children:
        phenotype = express(child)
        print(child.summary())
        print()
        print(phenotype.summary())
        print("\n" + "─" * 80 + "\n")
