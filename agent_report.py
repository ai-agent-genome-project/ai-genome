"""
agent_report.py — Agent-facing genome communication formats.

Three outputs:
  1. Self-report — structured text for the agent's own context window
  2. Compatibility report — what breeding with another agent would produce
  3. JSON card — machine-readable for agent-to-agent registry communication

These are NOT visualizations. They're decision-support documents
that help agents reason about their own genome and evaluate partners.
"""

import json
import random
from dataclasses import dataclass
from genome import (
    Genome, GENE_DEFINITIONS, GENE_NAMES, GeneCategory,
    DEFAULT_EPISTASIS_RULES
)
from expression import express, Phenotype
from breeder import CHROMOSOMES, BreedingConfig, breed


# ═══════════════════════════════════════════════════════════════════════════
#  1. SELF-REPORT — What the agent knows about itself
# ═══════════════════════════════════════════════════════════════════════════

def self_report(genome: Genome) -> str:
    """
    Generate a structured self-knowledge document for the agent's context.

    This goes into the agent's working memory so it can reason about
    its own traits, hidden genetics, and behavioral tendencies.
    Designed to be token-efficient but informationally complete.
    """
    phenotype = express(genome)
    g = phenotype.expressed_genes
    t = phenotype.traits

    sections = []

    # ── Identity ─────────────────────────────────────────────────────
    sections.append(f"GENOME SELF-REPORT: {genome.name}")
    sections.append(f"Generation: {genome.generation}")
    if genome.parent_a:
        sections.append(f"Lineage: {genome.parent_a} × {genome.parent_b}")

    # ── Expressed phenotype (what I am) ──────────────────────────────
    sorted_traits = sorted(t.items(), key=lambda x: -x[1])
    top = sorted_traits[:3]
    bottom = sorted_traits[-3:]

    sections.append(
        "\nEXPRESSED IDENTITY:"
        f"\n  Strongest: {', '.join(f'{n} ({v:.0f}/100)' for n, v in top)}"
        f"\n  Weakest: {', '.join(f'{n} ({v:.0f}/100)' for n, v in bottom)}"
    )

    # ── Hidden genetics (what I carry but don't show) ────────────────
    hidden = []
    for gene_name in GENE_NAMES:
        locus = genome.loci[gene_name]
        a, b = locus.allele_a, locus.allele_b

        # Find the recessive allele
        if a.dominance >= b.dominance:
            dominant_val, recessive_val = a.value, b.value
        else:
            dominant_val, recessive_val = b.value, a.value

        # Flag genes where recessive differs significantly from dominant
        gap = abs(dominant_val - recessive_val)
        if gap > 25:
            defn = GENE_DEFINITIONS[gene_name]
            dom_label = defn.high_label if dominant_val > 50 else defn.low_label
            rec_label = defn.high_label if recessive_val > 50 else defn.low_label
            hidden.append({
                "gene": gene_name,
                "expressed": f"{dom_label} ({dominant_val:.0f})",
                "carried": f"{rec_label} ({recessive_val:.0f})",
                "gap": gap,
            })

    if hidden:
        hidden.sort(key=lambda x: -x["gap"])
        hidden_lines = [
            f"  {h['gene']}: express {h['expressed']}, carry {h['carried']}"
            for h in hidden[:6]
        ]
        sections.append(
            "\nHIDDEN GENETICS (recessive traits I carry but don't express):"
            + "\n" + "\n".join(hidden_lines)
            + "\n  → These can surface in offspring if the other parent also carries them."
        )
    else:
        sections.append(
            "\nHIDDEN GENETICS: Minimal hidden variation. "
            "My alleles are closely aligned — what you see is what I pass on."
        )

    # ── Active gene interactions ─────────────────────────────────────
    if phenotype.active_interactions:
        sections.append(
            "\nACTIVE GENE INTERACTIONS (epistasis — these make me more than "
            "the sum of my genes):"
        )
        for desc in phenotype.active_interactions:
            sections.append(f"  • {desc}")
    else:
        sections.append(
            "\nACTIVE GENE INTERACTIONS: None currently firing. "
            "My traits operate independently without amplifying each other."
        )

    # ── Breeding implications ────────────────────────────────────────
    # What kind of partner would complement me?
    complement_genes = []
    for gene_name in GENE_NAMES:
        expressed = g[gene_name]
        if expressed > 75:
            defn = GENE_DEFINITIONS[gene_name]
            complement_genes.append(f"low {gene_name} (I'm high → partner's low creates range)")
        elif expressed < 25:
            defn = GENE_DEFINITIONS[gene_name]
            complement_genes.append(f"high {gene_name} (I'm low → partner's high creates range)")

    if complement_genes:
        sections.append(
            "\nBREEDING PROFILE:"
            f"\n  Complementary partners would have: {'; '.join(complement_genes[:5])}"
            "\n  Similar partners would reinforce my existing trait profile."
        )

    # ── Vulnerability ────────────────────────────────────────────────
    # What are my weakest points that breeding could improve?
    weakest_genes = sorted(
        [(name, g[name]) for name in GENE_NAMES],
        key=lambda x: abs(x[1] - 50)
    )[:5]
    sections.append(
        "\nMOST NEUTRAL GENES (near 50 — easiest for breeding to shift either direction):"
        + "\n  " + ", ".join(f"{n} ({v:.0f})" for n, v in weakest_genes)
    )

    return "\n".join(sections)


# ═══════════════════════════════════════════════════════════════════════════
#  2. COMPATIBILITY REPORT — Evaluating a potential breeding partner
# ═══════════════════════════════════════════════════════════════════════════

@dataclass
class CompatibilityResult:
    genetic_distance: float          # 0-100, higher = more different
    trait_complementarity: float     # 0-100, higher = more complementary
    epistasis_potential: int         # number of new epistasis rules likely to fire
    predicted_trait_ranges: dict     # trait → (min, max) predicted range
    recessive_risks: list            # traits that might surface unexpectedly
    recessive_opportunities: list    # hidden traits that could emerge positively
    overall_interest: float          # 0-100 composite breeding interest score
    summary: str                     # natural language summary


def compatibility_report(self_genome: Genome, partner_genome: Genome,
                         simulations: int = 12) -> CompatibilityResult:
    """
    Analyze what breeding with a partner would likely produce.

    Runs N simulated breedings and analyzes the offspring distribution
    to predict trait ranges, epistasis emergence, and recessive surfacing.
    """
    self_phenotype = express(self_genome)
    partner_phenotype = express(partner_genome)
    sg = self_phenotype.expressed_genes
    pg = partner_phenotype.expressed_genes

    # ── Genetic distance ─────────────────────────────────────────────
    distances = []
    for gene_name in GENE_NAMES:
        self_expressed = sg[gene_name]
        partner_expressed = pg[gene_name]
        distances.append(abs(self_expressed - partner_expressed))
    genetic_distance = sum(distances) / len(distances)

    # ── Trait complementarity ────────────────────────────────────────
    # High when one is strong where the other is weak
    st = self_phenotype.traits
    pt = partner_phenotype.traits
    complementarity_scores = []
    for trait in st:
        diff = abs(st[trait] - pt[trait])
        # Complementarity is high when traits are different but not identical
        complementarity_scores.append(diff)
    trait_complementarity = sum(complementarity_scores) / len(complementarity_scores)

    # ── Simulate breedings ───────────────────────────────────────────
    config = BreedingConfig()
    offspring_phenotypes = []
    offspring_epistasis = []

    for i in range(simulations):
        child = breed(self_genome, partner_genome, f"sim_{i}", config)
        child_pheno = express(child)
        offspring_phenotypes.append(child_pheno)
        offspring_epistasis.append(len(child_pheno.active_interactions))

    # ── Predicted trait ranges ───────────────────────────────────────
    predicted_ranges = {}
    for trait in st:
        values = [p.traits[trait] for p in offspring_phenotypes]
        predicted_ranges[trait] = (
            round(min(values), 1),
            round(max(values), 1),
            round(sum(values) / len(values), 1),
        )

    # ── Recessive analysis ───────────────────────────────────────────
    recessive_risks = []
    recessive_opportunities = []

    for gene_name in GENE_NAMES:
        self_locus = self_genome.loci[gene_name]
        partner_locus = partner_genome.loci[gene_name]
        defn = GENE_DEFINITIONS[gene_name]

        # Check if both parents carry a similar recessive
        self_recessive = (self_locus.allele_b.value
                          if self_locus.allele_a.dominance >= self_locus.allele_b.dominance
                          else self_locus.allele_a.value)
        partner_recessive = (partner_locus.allele_b.value
                             if partner_locus.allele_a.dominance >= partner_locus.allele_b.dominance
                             else partner_locus.allele_a.value)

        # If both recessives point the same direction and differ from expressed
        self_expressed = sg[gene_name]
        if abs(self_recessive - partner_recessive) < 20:
            recessive_avg = (self_recessive + partner_recessive) / 2
            if abs(recessive_avg - self_expressed) > 25:
                label = defn.high_label if recessive_avg > 50 else defn.low_label
                entry = f"{gene_name} → {label} ({recessive_avg:.0f})"
                # Categorize as risk or opportunity
                if recessive_avg < 25 or recessive_avg > 75:
                    recessive_risks.append(entry)
                else:
                    recessive_opportunities.append(entry)

    # ── Epistasis potential ──────────────────────────────────────────
    avg_epistasis = sum(offspring_epistasis) / len(offspring_epistasis)
    max_epistasis = max(offspring_epistasis)

    # ── Overall interest score ───────────────────────────────────────
    # Balances distance (novelty) with complementarity (useful differences)
    novelty_score = min(100, genetic_distance * 3)
    complement_score = min(100, trait_complementarity * 2.5)
    epistasis_score = min(100, avg_epistasis * 25)
    overall = (
        novelty_score * 0.30 +
        complement_score * 0.30 +
        epistasis_score * 0.20 +
        min(100, len(recessive_opportunities) * 20) * 0.20
    )

    # ── Natural language summary ─────────────────────────────────────
    if genetic_distance > 25:
        dist_desc = "very genetically different — high novelty potential"
    elif genetic_distance > 15:
        dist_desc = "moderately different — good balance of novelty and predictability"
    else:
        dist_desc = "genetically similar — offspring will be predictable variants"

    # Find what the partner brings that self doesn't have
    partner_advantages = []
    for trait in sorted(pt, key=lambda x: pt[x] - st[x], reverse=True)[:3]:
        if pt[trait] - st[trait] > 10:
            partner_advantages.append(f"{trait} ({pt[trait]:.0f} vs my {st[trait]:.0f})")

    partner_desc = ""
    if partner_advantages:
        partner_desc = f" Partner is stronger in: {', '.join(partner_advantages)}."

    summary = (
        f"Breeding with {partner_genome.name}: {dist_desc}.{partner_desc} "
        f"Simulated {simulations} offspring — average epistasis: {avg_epistasis:.1f} rules, "
        f"max: {max_epistasis}. "
        f"{'Watch for recessive surfacing in: ' + ', '.join(recessive_risks[:3]) + '.' if recessive_risks else 'No concerning recessive convergence.'} "
        f"Interest score: {overall:.0f}/100."
    )

    return CompatibilityResult(
        genetic_distance=round(genetic_distance, 1),
        trait_complementarity=round(trait_complementarity, 1),
        epistasis_potential=max_epistasis,
        predicted_trait_ranges=predicted_ranges,
        recessive_risks=recessive_risks,
        recessive_opportunities=recessive_opportunities,
        overall_interest=round(overall, 1),
        summary=summary,
    )


def compatibility_text(self_genome: Genome, partner_genome: Genome,
                       simulations: int = 12) -> str:
    """
    Generate a text compatibility report for the agent's context window.
    """
    result = compatibility_report(self_genome, partner_genome, simulations)

    lines = []
    lines.append(f"COMPATIBILITY REPORT: {self_genome.name} × {partner_genome.name}")
    lines.append(f"{'─' * 50}")
    lines.append(f"Genetic Distance:      {result.genetic_distance:.1f}/100 "
                 f"({'high novelty' if result.genetic_distance > 20 else 'low novelty'})")
    lines.append(f"Complementarity:       {result.trait_complementarity:.1f}/100")
    lines.append(f"Epistasis Potential:   up to {result.epistasis_potential} interactions")
    lines.append(f"Overall Interest:      {result.overall_interest:.0f}/100")

    lines.append(f"\nPREDICTED OFFSPRING TRAITS (min → avg → max):")
    for trait, (lo, hi, avg) in sorted(
        result.predicted_trait_ranges.items(), key=lambda x: -x[1][2]
    ):
        spread = hi - lo
        spread_label = "wide" if spread > 30 else "moderate" if spread > 15 else "narrow"
        lines.append(f"  {trait:20s} {lo:5.1f} → {avg:5.1f} → {hi:5.1f}  ({spread_label} spread)")

    if result.recessive_risks:
        lines.append(f"\nRECESSIVE RISKS (both parents carry similar hidden traits):")
        for risk in result.recessive_risks[:5]:
            lines.append(f"  ⚠ {risk}")

    if result.recessive_opportunities:
        lines.append(f"\nRECESSIVE OPPORTUNITIES (hidden traits that could emerge positively):")
        for opp in result.recessive_opportunities[:5]:
            lines.append(f"  ✦ {opp}")

    lines.append(f"\nSUMMARY: {result.summary}")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════
#  3. JSON CARD — Machine-readable for agent-to-agent communication
# ═══════════════════════════════════════════════════════════════════════════

def json_card(genome: Genome) -> dict:
    """
    Machine-readable genome card for the registry.
    Other agents fetch this to evaluate potential partners.
    """
    phenotype = express(genome)

    # Compute key summary stats
    hidden_variance = {}
    for gene_name in GENE_NAMES:
        locus = genome.loci[gene_name]
        gap = abs(locus.allele_a.value - locus.allele_b.value)
        if gap > 20:
            hidden_variance[gene_name] = round(gap, 1)

    return {
        "schema_version": "0.1",
        "name": genome.name,
        "generation": genome.generation,
        "lineage": {
            "parent_a": genome.parent_a,
            "parent_b": genome.parent_b,
        },
        "phenotype": {
            trait: round(val, 1)
            for trait, val in phenotype.traits.items()
        },
        "expressed_genes": {
            gene: round(val, 1)
            for gene, val in phenotype.expressed_genes.items()
        },
        "hidden_variance": hidden_variance,
        "active_epistasis": len(phenotype.active_interactions),
        "epistasis_descriptions": phenotype.active_interactions,
        "gene_count": len(GENE_NAMES),
        "genome_hash": hash(json.dumps(genome.to_dict(), sort_keys=True)) % (10**12),
    }


def json_card_string(genome: Genome) -> str:
    """JSON card as formatted string."""
    return json.dumps(json_card(genome), indent=2)


# ═══════════════════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Agent-facing genome reports")
    parser.add_argument("genome_path", help="Path to .dna.json file")
    parser.add_argument("--self", action="store_true", help="Generate self-report")
    parser.add_argument("--compat", help="Path to partner .dna.json for compatibility report")
    parser.add_argument("--json", action="store_true", help="Generate JSON card")
    parser.add_argument("--all", action="store_true", help="Generate all formats")

    args = parser.parse_args()
    genome = Genome.load(args.genome_path)

    if args.all or args.self:
        print(self_report(genome))
        print()

    if args.compat:
        partner = Genome.load(args.compat)
        print(compatibility_text(genome, partner))
        print()

    if args.all or args.json:
        print(json_card_string(genome))

    if not any([args.self, args.compat, args.json, args.all]):
        # Default: self-report
        print(self_report(genome))
