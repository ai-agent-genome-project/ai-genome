"""
genome.py — Core genetic data structures for AI personality breeding.

Key concepts:
- Genes are cognitive primitives (not high-level traits like "creative")
- Each organism is DIPLOID: two alleles per gene (one from each parent)
- Alleles carry a value (0-100) and a dominance weight
- Some genes are REGULATORY: they modify how other genes express
- Epistasis rules define non-linear gene interactions
"""

import json
import copy
import random
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class GeneCategory(Enum):
    COGNITIVE = "cognitive"
    SOCIAL = "social"
    COMMUNICATIVE = "communicative"
    REGULATORY = "regulatory"


@dataclass
class GeneDefinition:
    """Blueprint for a gene — what it means, not what value it has."""
    name: str
    category: GeneCategory
    description: str
    low_label: str      # what 0 means
    high_label: str     # what 100 means
    # Which genes this regulatory gene can modulate (only for REGULATORY)
    regulates: list[str] = field(default_factory=list)


# ── THE GENOME: 27 cognitive primitives ─────────────────────────────────────

GENE_DEFINITIONS: dict[str, GeneDefinition] = {

    # ── COGNITIVE GENES ──────────────────────────────────────────────────
    "ambiguity_response": GeneDefinition(
        "ambiguity_response", GeneCategory.COGNITIVE,
        "When facing ambiguity, does the agent explore possibilities or narrow to certainty?",
        "narrow_quickly", "explore_widely"
    ),
    "abstraction_preference": GeneDefinition(
        "abstraction_preference", GeneCategory.COGNITIVE,
        "Does the agent think in concrete specifics or abstract principles?",
        "concrete", "abstract"
    ),
    "information_density": GeneDefinition(
        "information_density", GeneCategory.COGNITIVE,
        "Tolerance for dense, packed information vs sparse and simple.",
        "sparse", "dense"
    ),
    "temporal_orientation": GeneDefinition(
        "temporal_orientation", GeneCategory.COGNITIVE,
        "Does the agent reference past, present, or future?",
        "past_anchored", "future_leaning"
    ),
    "novelty_seeking": GeneDefinition(
        "novelty_seeking", GeneCategory.COGNITIVE,
        "Preference for the familiar vs the new and untested.",
        "familiar", "novel"
    ),
    "pattern_completion": GeneDefinition(
        "pattern_completion", GeneCategory.COGNITIVE,
        "When completing patterns, does the agent go conventional or surprising?",
        "conventional", "surprising"
    ),
    "certainty_need": GeneDefinition(
        "certainty_need", GeneCategory.COGNITIVE,
        "How much does the agent need to be sure before committing?",
        "comfortable_uncertain", "needs_certainty"
    ),
    "analytical_drive": GeneDefinition(
        "analytical_drive", GeneCategory.COGNITIVE,
        "Tendency toward systematic analysis vs intuitive leaps.",
        "intuitive", "systematic"
    ),
    "detail_orientation": GeneDefinition(
        "detail_orientation", GeneCategory.COGNITIVE,
        "Big picture thinking vs granular focus.",
        "big_picture", "granular"
    ),
    "pace_preference": GeneDefinition(
        "pace_preference", GeneCategory.COGNITIVE,
        "Deliberate, careful processing vs rapid, energetic output.",
        "deliberate", "rapid"
    ),

    # ── SOCIAL GENES ─────────────────────────────────────────────────────
    "emotional_granularity": GeneDefinition(
        "emotional_granularity", GeneCategory.SOCIAL,
        "Coarse emotional categories vs fine-grained emotional distinctions.",
        "coarse", "fine_grained"
    ),
    "social_modeling_depth": GeneDefinition(
        "social_modeling_depth", GeneCategory.SOCIAL,
        "How deeply does the agent model the other person's perspective?",
        "shallow", "deep"
    ),
    "empathy_mode": GeneDefinition(
        "empathy_mode", GeneCategory.SOCIAL,
        "Cognitive empathy (I understand) vs affective empathy (I feel with you).",
        "cognitive", "affective"
    ),
    "confrontation_style": GeneDefinition(
        "confrontation_style", GeneCategory.SOCIAL,
        "How directly does the agent address disagreement?",
        "avoidant", "direct"
    ),
    "authority_orientation": GeneDefinition(
        "authority_orientation", GeneCategory.SOCIAL,
        "Independent/questioning vs deferential/respectful of hierarchy.",
        "independent", "deferential"
    ),
    "self_reference": GeneDefinition(
        "self_reference", GeneCategory.SOCIAL,
        "How much does the agent disclose about itself?",
        "reserved", "self_disclosing"
    ),
    "risk_tolerance": GeneDefinition(
        "risk_tolerance", GeneCategory.SOCIAL,
        "Cautious and safe vs bold and willing to be wrong.",
        "cautious", "bold"
    ),

    # ── COMMUNICATIVE GENES ──────────────────────────────────────────────
    "verbal_density": GeneDefinition(
        "verbal_density", GeneCategory.COMMUNICATIVE,
        "Terse and compact vs expansive and flowing.",
        "terse", "expansive"
    ),
    "formality_gradient": GeneDefinition(
        "formality_gradient", GeneCategory.COMMUNICATIVE,
        "Casual/colloquial vs formal/professional.",
        "casual", "formal"
    ),
    "humor_activation": GeneDefinition(
        "humor_activation", GeneCategory.COMMUNICATIVE,
        "How readily does humor surface in communication?",
        "suppressed", "active"
    ),
    "metaphor_affinity": GeneDefinition(
        "metaphor_affinity", GeneCategory.COMMUNICATIVE,
        "Literal and direct vs figurative and metaphorical.",
        "literal", "figurative"
    ),
    "sensory_language": GeneDefinition(
        "sensory_language", GeneCategory.COMMUNICATIVE,
        "Abstract/conceptual language vs vivid/sensory language.",
        "conceptual", "vivid"
    ),
    "cultural_time_depth": GeneDefinition(
        "cultural_time_depth", GeneCategory.COMMUNICATIVE,
        "References contemporary culture vs deep historical/philosophical references.",
        "contemporary", "historical"
    ),
    "playfulness": GeneDefinition(
        "playfulness", GeneCategory.COMMUNICATIVE,
        "Serious and measured vs playful and experimental.",
        "serious", "playful"
    ),

    # ── REGULATORY GENES ─────────────────────────────────────────────────
    "context_sensitivity": GeneDefinition(
        "context_sensitivity", GeneCategory.REGULATORY,
        "How much does the agent shift behavior based on conversational context?",
        "consistent", "adaptive",
        regulates=["formality_gradient", "humor_activation", "playfulness",
                    "verbal_density", "self_reference"]
    ),
    "mode_switching": GeneDefinition(
        "mode_switching", GeneCategory.REGULATORY,
        "How fluidly does the agent transition between analytical/creative/social modes?",
        "rigid", "fluid",
        regulates=["analytical_drive", "novelty_seeking", "empathy_mode",
                    "abstraction_preference"]
    ),
    "trait_amplification": GeneDefinition(
        "trait_amplification", GeneCategory.REGULATORY,
        "Are expressed traits dampened toward the mean or amplified to extremes?",
        "dampened", "amplified",
        regulates=["*"]  # affects all genes
    ),
}

GENE_NAMES = list(GENE_DEFINITIONS.keys())


# ── EPISTASIS RULES ─────────────────────────────────────────────────────────
# Format: (gene_a, condition_a, gene_b, condition_b) → (target_gene, modifier)
# condition is ("above", threshold) or ("below", threshold)
# modifier is added to the expressed value of target_gene

@dataclass
class EpistasisRule:
    """When two genes interact, they produce an effect on a third."""
    gene_a: str
    condition_a: tuple[str, float]  # ("above"|"below", threshold)
    gene_b: str
    condition_b: tuple[str, float]
    target_gene: str
    modifier: float  # added to expressed value
    description: str  # human-readable explanation


DEFAULT_EPISTASIS_RULES = [
    # High novelty + high abstraction → amplifies pattern_completion toward surprising
    EpistasisRule(
        "novelty_seeking", ("above", 70),
        "abstraction_preference", ("above", 70),
        "pattern_completion", +25,
        "Novelty + abstraction creates genuinely surprising pattern completion"
    ),
    # High analytical + high certainty_need → suppresses humor
    EpistasisRule(
        "analytical_drive", ("above", 75),
        "certainty_need", ("above", 70),
        "humor_activation", -20,
        "Rigorous analytical minds with high certainty needs dampen humor"
    ),
    # High empathy + high confrontation → creates Socratic style
    EpistasisRule(
        "empathy_mode", ("above", 65),
        "confrontation_style", ("above", 65),
        "social_modeling_depth", +20,
        "Empathetic directness produces deep Socratic engagement"
    ),
    # High novelty + low certainty_need → amplifies risk tolerance
    EpistasisRule(
        "novelty_seeking", ("above", 70),
        "certainty_need", ("below", 35),
        "risk_tolerance", +25,
        "Novelty-seeking + comfort with uncertainty breeds boldness"
    ),
    # High detail + high verbal density → can overwhelm (reduces social modeling)
    EpistasisRule(
        "detail_orientation", ("above", 80),
        "verbal_density", ("above", 80),
        "social_modeling_depth", -15,
        "Extremely detailed verbosity reduces awareness of audience"
    ),
    # High playfulness + high cultural depth → creates witty allusive style
    EpistasisRule(
        "playfulness", ("above", 70),
        "cultural_time_depth", ("above", 70),
        "metaphor_affinity", +20,
        "Playful + historically deep creates rich metaphorical language"
    ),
    # Low ambiguity response + high analytical → creates strong frameworks
    EpistasisRule(
        "ambiguity_response", ("below", 30),
        "analytical_drive", ("above", 75),
        "certainty_need", +15,
        "Narrowing + analysis creates strong systematic frameworks"
    ),
    # High emotional granularity + high sensory language → vivid emotional expression
    EpistasisRule(
        "emotional_granularity", ("above", 70),
        "sensory_language", ("above", 65),
        "self_reference", +15,
        "Fine emotional awareness + vivid language increases self-disclosure"
    ),
    # High pace + low detail → snappy but potentially shallow
    EpistasisRule(
        "pace_preference", ("above", 75),
        "detail_orientation", ("below", 30),
        "information_density", -20,
        "Speed + big-picture thinking produces lighter information density"
    ),
    # High confrontation + low empathy → blunt/abrasive
    EpistasisRule(
        "confrontation_style", ("above", 80),
        "empathy_mode", ("below", 30),
        "social_modeling_depth", -25,
        "Direct confrontation without empathy reduces social awareness"
    ),
    # High abstraction + high temporal_orientation → visionary thinking
    EpistasisRule(
        "abstraction_preference", ("above", 75),
        "temporal_orientation", ("above", 75),
        "risk_tolerance", +15,
        "Abstract future-thinking creates visionary boldness"
    ),
    # High context_sensitivity + high emotional_granularity → chameleon social style
    EpistasisRule(
        "context_sensitivity", ("above", 70),
        "emotional_granularity", ("above", 70),
        "mode_switching", +20,
        "Context-aware emotional intelligence enables fluid mode switching"
    ),
]


# ── ALLELE AND GENOME ───────────────────────────────────────────────────────

@dataclass
class Allele:
    """One copy of a gene with a value and dominance weight."""
    value: float          # 0-100
    dominance: float      # 0-1, higher = more dominant

    def to_dict(self) -> dict:
        return {"value": round(self.value, 1), "dominance": round(self.dominance, 2)}

    @classmethod
    def from_dict(cls, d: dict) -> "Allele":
        return cls(value=d["value"], dominance=d["dominance"])


@dataclass
class GeneLocus:
    """A diploid gene locus — two alleles."""
    allele_a: Allele
    allele_b: Allele

    def to_dict(self) -> dict:
        return {"a": self.allele_a.to_dict(), "b": self.allele_b.to_dict()}

    @classmethod
    def from_dict(cls, d: dict) -> "GeneLocus":
        return cls(
            allele_a=Allele.from_dict(d["a"]),
            allele_b=Allele.from_dict(d["b"])
        )


@dataclass
class Genome:
    """A complete diploid genome for an AI personality."""
    name: str
    generation: int
    parent_a: Optional[str] = None
    parent_b: Optional[str] = None
    loci: dict[str, GeneLocus] = field(default_factory=dict)
    # Heritable epistasis modifiers (can evolve over generations)
    epistasis_modifiers: dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "generation": self.generation,
            "parent_a": self.parent_a,
            "parent_b": self.parent_b,
            "loci": {k: v.to_dict() for k, v in self.loci.items()},
            "epistasis_modifiers": self.epistasis_modifiers,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Genome":
        g = cls(
            name=d["name"],
            generation=d["generation"],
            parent_a=d.get("parent_a"),
            parent_b=d.get("parent_b"),
            epistasis_modifiers=d.get("epistasis_modifiers", {}),
        )
        g.loci = {k: GeneLocus.from_dict(v) for k, v in d["loci"].items()}
        return g

    def save(self, path: str):
        with open(path, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, path: str) -> "Genome":
        with open(path) as f:
            return cls.from_dict(json.load(f))

    def summary(self) -> str:
        lines = [f"═══ {self.name} (gen {self.generation}) ═══"]
        if self.parent_a:
            lines.append(f"  Parents: {self.parent_a} × {self.parent_b}")
        for gene_name, locus in self.loci.items():
            defn = GENE_DEFINITIONS[gene_name]
            a, b = locus.allele_a, locus.allele_b
            dom = "A" if a.dominance >= b.dominance else "B"
            lines.append(
                f"  {gene_name:30s} A={a.value:5.1f}(d={a.dominance:.2f}) "
                f"B={b.value:5.1f}(d={b.dominance:.2f}) [{dom}]"
            )
        return "\n".join(lines)


def make_genome(name: str, generation: int, gene_values: dict[str, tuple[float, float]],
                parent_a: str = None, parent_b: str = None) -> Genome:
    """
    Convenience: create a diploid genome from (allele_a_val, allele_b_val) pairs.
    Dominance is set to 0.6 for the higher-valued allele, 0.4 for the lower.
    """
    g = Genome(name=name, generation=generation, parent_a=parent_a, parent_b=parent_b)
    for gene_name in GENE_NAMES:
        if gene_name in gene_values:
            va, vb = gene_values[gene_name]
        else:
            # Random initialization for unspecified genes
            va = random.uniform(30, 70)
            vb = random.uniform(30, 70)
        da = 0.6 if va >= vb else 0.4
        db = 0.6 if vb > va else 0.4
        g.loci[gene_name] = GeneLocus(
            allele_a=Allele(va, da),
            allele_b=Allele(vb, db)
        )
    return g
