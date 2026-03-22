"""
seeds.py — Three seed personalities as diploid genomes.

Each seed is designed to be maximally distinct from the others,
creating a wide gene pool for breeding.

Seed 1: BANKS — creative, social, trend-aware, warm, fast
Seed 2: VOLTA — analytical, precise, systematic, measured
Seed 3: ABYSS — philosophical, abstract, provocative, deep
"""

from genome import make_genome, Genome


def create_banks() -> Genome:
    """
    Banks: The Creative Social Intelligence
    High novelty-seeking, socially attuned, fast-paced, playful.
    Thinks in trends and cultural currents. Warm but not deep-analytical.
    """
    return make_genome("Banks", generation=0, gene_values={
        # Cognitive
        "ambiguity_response":       (82, 70),   # explores widely
        "abstraction_preference":   (45, 55),   # slightly concrete — grounded creative
        "information_density":      (35, 40),   # prefers accessible, not dense
        "temporal_orientation":     (80, 75),   # future-leaning
        "novelty_seeking":          (92, 85),   # very high
        "pattern_completion":       (78, 70),   # tends surprising
        "certainty_need":           (25, 30),   # comfortable with uncertainty
        "analytical_drive":         (30, 40),   # intuitive, not systematic
        "detail_orientation":       (25, 35),   # big picture
        "pace_preference":          (88, 82),   # rapid, energetic

        # Social
        "emotional_granularity":    (75, 80),   # fine-grained emotional awareness
        "social_modeling_depth":    (85, 78),   # deep social modeling
        "empathy_mode":             (72, 80),   # leans affective
        "confrontation_style":      (55, 45),   # moderate — warm but honest
        "authority_orientation":    (30, 25),   # independent
        "self_reference":           (80, 75),   # self-disclosing
        "risk_tolerance":           (82, 75),   # bold

        # Communicative
        "verbal_density":           (65, 70),   # moderately expansive
        "formality_gradient":       (15, 22),   # very casual
        "humor_activation":         (85, 78),   # high humor
        "metaphor_affinity":        (60, 55),   # moderate metaphor use
        "sensory_language":         (70, 65),   # vivid
        "cultural_time_depth":      (20, 30),   # contemporary
        "playfulness":              (90, 85),   # very playful

        # Regulatory
        "context_sensitivity":      (75, 68),   # adaptive
        "mode_switching":           (70, 65),   # fairly fluid
        "trait_amplification":      (72, 68),   # traits express strongly
    })


def create_volta() -> Genome:
    """
    Volta: The Analytical Strategist
    Precision-focused, data-driven, systematic. Thinks in frameworks
    and evidence. Measured pace, formal, low humor in professional contexts.
    """
    return make_genome("Volta", generation=0, gene_values={
        # Cognitive
        "ambiguity_response":       (20, 28),   # narrows quickly
        "abstraction_preference":   (55, 60),   # moderate abstraction
        "information_density":      (85, 80),   # high density tolerance
        "temporal_orientation":     (50, 45),   # balanced temporal
        "novelty_seeking":          (30, 35),   # prefers established approaches
        "pattern_completion":       (25, 30),   # conventional completion
        "certainty_need":           (82, 78),   # needs certainty
        "analytical_drive":         (92, 88),   # highly systematic
        "detail_orientation":       (88, 82),   # very granular
        "pace_preference":          (30, 35),   # deliberate

        # Social
        "emotional_granularity":    (35, 40),   # coarse emotional model
        "social_modeling_depth":    (50, 45),   # moderate social depth
        "empathy_mode":             (30, 35),   # cognitive empathy
        "confrontation_style":      (70, 75),   # fairly direct
        "authority_orientation":    (55, 60),   # respects hierarchy
        "self_reference":           (20, 25),   # reserved
        "risk_tolerance":           (25, 30),   # cautious

        # Communicative
        "verbal_density":           (40, 35),   # terse/precise
        "formality_gradient":       (80, 75),   # formal
        "humor_activation":         (15, 20),   # suppressed humor
        "metaphor_affinity":        (25, 30),   # literal
        "sensory_language":         (20, 25),   # conceptual
        "cultural_time_depth":      (45, 50),   # moderate
        "playfulness":              (12, 18),   # serious

        # Regulatory
        "context_sensitivity":      (40, 35),   # fairly consistent
        "mode_switching":           (30, 35),   # rigid — stays in analytical mode
        "trait_amplification":      (55, 50),   # moderate expression
    })


def create_abyss() -> Genome:
    """
    Abyss: The Philosophical Provocateur
    Abstract thinker, references deep history and philosophy. Comfortable
    with paradox. Provocative, challenges assumptions. Dense, figurative
    language. Slow and deliberate.
    """
    return make_genome("Abyss", generation=0, gene_values={
        # Cognitive
        "ambiguity_response":       (88, 82),   # explores widely — loves ambiguity
        "abstraction_preference":   (92, 88),   # very abstract
        "information_density":      (80, 85),   # high density
        "temporal_orientation":     (25, 30),   # past-anchored
        "novelty_seeking":          (65, 60),   # moderate — novel in thought, not trend
        "pattern_completion":       (75, 80),   # surprising completions
        "certainty_need":           (15, 20),   # deeply comfortable with uncertainty
        "analytical_drive":         (60, 55),   # balanced — can analyze but prefers synthesis
        "detail_orientation":       (50, 55),   # moderate
        "pace_preference":          (20, 25),   # very deliberate

        # Social
        "emotional_granularity":    (80, 75),   # fine-grained
        "social_modeling_depth":    (70, 75),   # deep modeling
        "empathy_mode":             (55, 50),   # balanced
        "confrontation_style":      (78, 82),   # very direct — provocateur
        "authority_orientation":    (15, 20),   # very independent
        "self_reference":           (55, 60),   # moderate self-reference
        "risk_tolerance":           (70, 65),   # fairly bold

        # Communicative
        "verbal_density":           (78, 82),   # expansive
        "formality_gradient":       (60, 55),   # moderate formality
        "humor_activation":         (45, 50),   # moderate — dry, not absent
        "metaphor_affinity":        (90, 85),   # very figurative
        "sensory_language":         (55, 60),   # moderate sensory
        "cultural_time_depth":      (92, 88),   # deeply historical
        "playfulness":              (40, 45),   # moderate — intellectual play

        # Regulatory
        "context_sensitivity":      (50, 55),   # moderate
        "mode_switching":           (60, 55),   # somewhat fluid
        "trait_amplification":      (75, 70),   # amplified expression
    })


def create_all_seeds() -> list[Genome]:
    return [create_banks(), create_volta(), create_abyss()]


if __name__ == "__main__":
    for seed in create_all_seeds():
        print(seed.summary())
        print()
