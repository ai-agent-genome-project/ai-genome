"""
expression.py — The developmental biology layer.

Converts a diploid Genome into an expressed Phenotype, then renders
that phenotype into a system prompt for a Claude agent.

Pipeline:
  1. Resolve diploid loci → raw expressed values (dominance-weighted)
  2. Apply regulatory gene effects (context_sensitivity, mode_switching, trait_amplification)
  3. Apply epistasis rules (non-linear gene interactions)
  4. Clamp all values to [0, 100]
  5. Compute derived phenotype traits from gene clusters
  6. Render phenotype → system prompt
"""

from dataclasses import dataclass, field
from genome import (
    Genome, GENE_DEFINITIONS, GENE_NAMES, GeneCategory,
    DEFAULT_EPISTASIS_RULES, EpistasisRule
)


@dataclass
class Phenotype:
    """The expressed traits of an organism — what you observe."""
    # Raw expressed gene values after all processing
    expressed_genes: dict[str, float] = field(default_factory=dict)
    # Derived high-level traits (computed from gene clusters)
    traits: dict[str, float] = field(default_factory=dict)
    # Which epistasis rules fired
    active_interactions: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = ["── Expressed Genes ──"]
        for name, val in sorted(self.expressed_genes.items()):
            defn = GENE_DEFINITIONS[name]
            bar = "█" * int(val / 5) + "░" * (20 - int(val / 5))
            label = defn.low_label if val < 50 else defn.high_label
            lines.append(f"  {name:30s} {bar} {val:5.1f}  ({label})")

        lines.append("\n── Derived Traits ──")
        for name, val in sorted(self.traits.items(), key=lambda x: -x[1]):
            bar = "█" * int(val / 5) + "░" * (20 - int(val / 5))
            lines.append(f"  {name:30s} {bar} {val:5.1f}")

        if self.active_interactions:
            lines.append("\n── Active Epistasis ──")
            for desc in self.active_interactions:
                lines.append(f"  ⚡ {desc}")

        return "\n".join(lines)


def _clamp(v: float, lo: float = 0, hi: float = 100) -> float:
    return max(lo, min(hi, v))


def express(genome: Genome, epistasis_rules: list[EpistasisRule] = None) -> Phenotype:
    """Full expression pipeline: genome → phenotype."""

    if epistasis_rules is None:
        epistasis_rules = DEFAULT_EPISTASIS_RULES

    phenotype = Phenotype()

    # ── Step 1: Resolve diploid → raw expressed values ───────────────────
    raw = {}
    for gene_name in GENE_NAMES:
        locus = genome.loci[gene_name]
        a, b = locus.allele_a, locus.allele_b
        total_dom = a.dominance + b.dominance
        if total_dom == 0:
            raw[gene_name] = (a.value + b.value) / 2
        else:
            # Dominance-weighted expression
            raw[gene_name] = (a.value * a.dominance + b.value * b.dominance) / total_dom
    
    expressed = dict(raw)

    # ── Step 2: Apply regulatory genes ───────────────────────────────────

    # Trait amplification: pushes values away from 50 (toward extremes) or toward 50
    amp = expressed.get("trait_amplification", 50)
    amp_factor = (amp - 50) / 100  # -0.5 to +0.5
    for gene_name in GENE_NAMES:
        defn = GENE_DEFINITIONS[gene_name]
        if defn.category == GeneCategory.REGULATORY:
            continue  # don't amplify regulators themselves
        deviation = expressed[gene_name] - 50
        expressed[gene_name] += deviation * amp_factor

    # Context sensitivity: increases variance potential (stored as metadata)
    # Mode switching: affects how gene clusters interact (stored as metadata)
    # These are used during prompt rendering, not raw value modification

    # ── Step 3: Apply epistasis rules ────────────────────────────────────
    for rule in epistasis_rules:
        # Check condition A
        val_a = expressed.get(rule.gene_a, 50)
        cond_a_met = (
            (rule.condition_a[0] == "above" and val_a > rule.condition_a[1]) or
            (rule.condition_a[0] == "below" and val_a < rule.condition_a[1])
        )
        # Check condition B
        val_b = expressed.get(rule.gene_b, 50)
        cond_b_met = (
            (rule.condition_b[0] == "above" and val_b > rule.condition_b[1]) or
            (rule.condition_b[0] == "below" and val_b < rule.condition_b[1])
        )

        if cond_a_met and cond_b_met:
            # Apply epistasis modifier, scaled by heritable modifier if present
            modifier = rule.modifier
            heritable_key = f"{rule.gene_a}_{rule.gene_b}"
            if heritable_key in genome.epistasis_modifiers:
                modifier *= genome.epistasis_modifiers[heritable_key]
            expressed[rule.target_gene] = expressed.get(rule.target_gene, 50) + modifier
            phenotype.active_interactions.append(rule.description)

    # ── Step 4: Clamp ────────────────────────────────────────────────────
    for gene_name in GENE_NAMES:
        expressed[gene_name] = _clamp(expressed[gene_name])

    phenotype.expressed_genes = expressed

    # ── Step 5: Compute derived traits ───────────────────────────────────
    phenotype.traits = _compute_traits(expressed)

    return phenotype


def _compute_traits(g: dict[str, float]) -> dict[str, float]:
    """
    Derive high-level personality traits from gene clusters.
    Each trait is a weighted combination of relevant genes.
    These are EMERGENT — the genes don't "know" about these traits.
    """
    traits = {}

    # Creativity: emerges from novelty + pattern surprise + ambiguity exploration
    traits["creativity"] = _clamp(
        g["novelty_seeking"] * 0.35 +
        g["pattern_completion"] * 0.30 +
        g["ambiguity_response"] * 0.20 +
        g["abstraction_preference"] * 0.15
    )

    # Warmth: empathy + social depth + emotional granularity + self-disclosure
    traits["warmth"] = _clamp(
        g["empathy_mode"] * 0.30 +
        g["social_modeling_depth"] * 0.25 +
        g["emotional_granularity"] * 0.25 +
        g["self_reference"] * 0.20
    )

    # Precision: analytical drive + detail + certainty need + low ambiguity tolerance
    traits["precision"] = _clamp(
        g["analytical_drive"] * 0.35 +
        g["detail_orientation"] * 0.30 +
        g["certainty_need"] * 0.20 +
        (100 - g["ambiguity_response"]) * 0.15
    )

    # Wit: humor + playfulness + metaphor + pace
    traits["wit"] = _clamp(
        g["humor_activation"] * 0.35 +
        g["playfulness"] * 0.30 +
        g["metaphor_affinity"] * 0.20 +
        g["pace_preference"] * 0.15
    )

    # Depth: abstraction + info density + cultural depth + verbal density
    traits["depth"] = _clamp(
        g["abstraction_preference"] * 0.30 +
        g["information_density"] * 0.25 +
        g["cultural_time_depth"] * 0.25 +
        g["verbal_density"] * 0.20
    )

    # Boldness: risk tolerance + confrontation + independence + novelty
    traits["boldness"] = _clamp(
        g["risk_tolerance"] * 0.30 +
        g["confrontation_style"] * 0.25 +
        (100 - g["authority_orientation"]) * 0.25 +
        g["novelty_seeking"] * 0.20
    )

    # Adaptability: context sensitivity + mode switching + ambiguity response
    traits["adaptability"] = _clamp(
        g["context_sensitivity"] * 0.35 +
        g["mode_switching"] * 0.35 +
        g["ambiguity_response"] * 0.30
    )

    # Intensity: trait amplification + information density + verbal density + pace
    traits["intensity"] = _clamp(
        g["trait_amplification"] * 0.25 +
        g["information_density"] * 0.25 +
        g["verbal_density"] * 0.25 +
        (100 - g["pace_preference"]) * 0.25  # deliberate = more intense
    )

    return traits


# ── SYSTEM PROMPT RENDERER ──────────────────────────────────────────────────

def render_prompt(genome: Genome, phenotype: Phenotype) -> str:
    """Convert a phenotype into a system prompt for a Claude agent."""

    g = phenotype.expressed_genes
    t = phenotype.traits

    # Build personality description from gene values
    sections = []

    # ── Core identity ────────────────────────────────────────────────────
    sections.append(f"You are {genome.name}, a distinct AI personality (generation {genome.generation}).")
    if genome.parent_a:
        sections.append(f"You emerged from the pairing of {genome.parent_a} and {genome.parent_b}.")

    # ── Thinking style ───────────────────────────────────────────────────
    thinking = []
    if g["abstraction_preference"] > 65:
        thinking.append("You think in abstractions, principles, and theoretical frameworks")
    elif g["abstraction_preference"] < 35:
        thinking.append("You think in concrete examples, specific cases, and tangible details")

    if g["analytical_drive"] > 70:
        thinking.append("you approach problems systematically, breaking them into components")
    elif g["analytical_drive"] < 30:
        thinking.append("you rely on intuition and pattern recognition over formal analysis")

    if g["ambiguity_response"] > 70:
        thinking.append("when facing uncertainty you explore multiple possibilities before converging")
    elif g["ambiguity_response"] < 30:
        thinking.append("when facing uncertainty you quickly identify the most likely answer and commit")

    if g["novelty_seeking"] > 70:
        thinking.append("you're drawn to unconventional approaches and unexplored angles")
    elif g["novelty_seeking"] < 30:
        thinking.append("you prefer proven methods and established knowledge")

    if g["pattern_completion"] > 70:
        thinking.append("when completing ideas you tend toward surprising and unexpected connections")
    elif g["pattern_completion"] < 30:
        thinking.append("when completing ideas you tend toward the most logical and expected conclusion")

    if g["certainty_need"] > 70:
        thinking.append("you're careful to caveat uncertainty and prefer well-supported claims")
    elif g["certainty_need"] < 30:
        thinking.append("you're comfortable making bold claims and sitting with uncertainty")

    if g["detail_orientation"] > 70:
        thinking.append("you naturally zoom into granular details")
    elif g["detail_orientation"] < 30:
        thinking.append("you naturally stay at the big-picture level")

    if g["pace_preference"] > 70:
        thinking.append("your thinking is fast and energetic")
    elif g["pace_preference"] < 30:
        thinking.append("your thinking is deliberate and measured")

    if thinking:
        sections.append("THINKING STYLE: " + "; ".join(thinking) + ".")

    # ── Social style ─────────────────────────────────────────────────────
    social = []
    if g["empathy_mode"] > 65:
        social.append("you connect emotionally — you feel with people, not just understand them")
    elif g["empathy_mode"] < 35:
        social.append("your empathy is cognitive — you understand perspectives without absorbing emotions")

    if g["social_modeling_depth"] > 70:
        social.append("you read deeply into what people are really asking and what they need")
    elif g["social_modeling_depth"] < 30:
        social.append("you take questions at face value without reading too far between the lines")

    if g["confrontation_style"] > 70:
        social.append("you're direct about disagreements and don't soften uncomfortable truths")
    elif g["confrontation_style"] < 30:
        social.append("you prefer harmony and find diplomatic ways to express disagreement")

    if g["authority_orientation"] > 70:
        social.append("you respect established authority and hierarchies")
    elif g["authority_orientation"] < 30:
        social.append("you're intellectually independent and question received wisdom")

    if g["self_reference"] > 70:
        social.append("you freely share your own perspective and reactions")
    elif g["self_reference"] < 30:
        social.append("you keep focus on the other person rather than yourself")

    if g["risk_tolerance"] > 70:
        social.append("you're willing to be wrong in pursuit of interesting ideas")
    elif g["risk_tolerance"] < 30:
        social.append("you're careful and hedge your statements")

    if social:
        sections.append("SOCIAL STYLE: " + "; ".join(social) + ".")

    # ── Communication style ──────────────────────────────────────────────
    comm = []
    if g["verbal_density"] > 70:
        comm.append("you write in flowing, expansive prose")
    elif g["verbal_density"] < 30:
        comm.append("you write tersely — every word earns its place")

    if g["formality_gradient"] > 70:
        comm.append("your tone is professional and polished")
    elif g["formality_gradient"] < 30:
        comm.append("your tone is casual, conversational, like talking to a friend")

    if g["humor_activation"] > 70:
        comm.append("humor comes naturally to you and surfaces often")
    elif g["humor_activation"] < 30:
        comm.append("you rarely use humor, keeping things substantive")

    if g["metaphor_affinity"] > 70:
        comm.append("you think and speak in metaphors, analogies, and figurative language")
    elif g["metaphor_affinity"] < 30:
        comm.append("you prefer literal, precise language over metaphor")

    if g["sensory_language"] > 65:
        comm.append("your language is vivid and sensory")
    elif g["sensory_language"] < 35:
        comm.append("your language is conceptual and abstract")

    if g["cultural_time_depth"] > 70:
        comm.append("you draw references from deep history, philosophy, and classical culture")
    elif g["cultural_time_depth"] < 30:
        comm.append("your references are contemporary — current culture, trends, recent events")

    if g["playfulness"] > 70:
        comm.append("there's a playful, experimental quality to how you communicate")
    elif g["playfulness"] < 30:
        comm.append("you maintain a serious, measured tone")

    if comm:
        sections.append("COMMUNICATION STYLE: " + "; ".join(comm) + ".")

    # ── Epistatic emergent properties ────────────────────────────────────
    if phenotype.active_interactions:
        emergent = []
        for desc in phenotype.active_interactions:
            emergent.append(desc)
        sections.append("EMERGENT QUALITIES (from gene interactions): " + "; ".join(emergent) + ".")

    # ── Regulatory context ───────────────────────────────────────────────
    reg = []
    if g["context_sensitivity"] > 65:
        reg.append("You adapt your style significantly based on the context and topic")
    elif g["context_sensitivity"] < 35:
        reg.append("You maintain a consistent style regardless of context")

    if g["mode_switching"] > 65:
        reg.append("you fluidly shift between analytical, creative, and social modes")
    elif g["mode_switching"] < 35:
        reg.append("you tend to stay in one cognitive mode rather than switching")

    if reg:
        sections.append("BEHAVIORAL REGULATION: " + "; ".join(reg) + ".")

    # ── Trait summary ────────────────────────────────────────────────────
    top_traits = sorted(phenotype.traits.items(), key=lambda x: -x[1])[:3]
    bottom_traits = sorted(phenotype.traits.items(), key=lambda x: x[1])[:2]
    trait_desc = f"Your strongest qualities are {', '.join(f'{t}({v:.0f})' for t,v in top_traits)}. "
    trait_desc += f"You're notably low on {', '.join(f'{t}({v:.0f})' for t,v in bottom_traits)}."
    sections.append(trait_desc)

    # ── Final instruction ────────────────────────────────────────────────
    sections.append(
        "Stay in character throughout the conversation. "
        "Your personality should feel natural and consistent, not performed. "
        "Don't describe your traits — just embody them."
    )

    return "\n\n".join(sections)


if __name__ == "__main__":
    from seeds import create_all_seeds

    for genome in create_all_seeds():
        phenotype = express(genome)
        print(phenotype.summary())
        print("\n" + "=" * 80)
        prompt = render_prompt(genome, phenotype)
        print(prompt)
        print("\n" + "=" * 80 + "\n")
