"""
encoder.py — Reverse-engineer a SOUL.md into a diploid genome.

Takes any OpenClaw SOUL.md (or similar personality file) and uses Claude
to score each of the 27 cognitive primitives, producing a breedable genome.

Usage:
  python encoder.py path/to/SOUL.md --name "AgentName"
  python encoder.py path/to/SOUL.md --name "AgentName" --mock  # no API calls

Supports both SOUL.md alone and SOUL.md + STYLE.md together for richer signal.
"""

import json
import os
import sys
import argparse
import subprocess
import tempfile
from genome import (
    Genome, GeneLocus, Allele, GENE_DEFINITIONS, GENE_NAMES,
    GeneCategory, make_genome
)
from expression import express, render_prompt


# ── THE SCORING PROMPT ──────────────────────────────────────────────────────

def _build_scoring_prompt(soul_text: str, style_text: str = None) -> str:
    """
    Build a prompt that asks Claude to score a personality against
    all 27 cognitive primitives.
    """

    gene_descriptions = []
    for name, defn in GENE_DEFINITIONS.items():
        gene_descriptions.append(
            f"- **{name}** ({defn.category.value}): {defn.description}\n"
            f"  0 = {defn.low_label}, 100 = {defn.high_label}"
        )
    gene_block = "\n".join(gene_descriptions)

    soul_block = f"## SOUL.md\n\n{soul_text}"
    if style_text:
        soul_block += f"\n\n## STYLE.md\n\n{style_text}"

    return f"""You are a personality psychometrics expert. Your job is to read an AI agent's 
personality definition files and score the agent on a set of cognitive primitives.

Here are the 27 cognitive primitives you must score. Each is on a 0-100 scale:

{gene_block}

Here is the agent's personality definition:

{soul_block}

INSTRUCTIONS:
1. Read the personality definition carefully
2. For each of the 27 genes, assign a PRIMARY score (0-100) and a SECONDARY score (0-100)
   - PRIMARY: the most likely value based on explicit signals in the text
   - SECONDARY: an alternate interpretation, representing traits the agent might carry 
     but not always express (like a recessive allele)
   - If the text is silent on a dimension, use 50 for primary and add some variance for secondary
3. For each gene, assign a CONFIDENCE (0-1) reflecting how clearly the text signals this trait
   - High confidence (>0.7): the text explicitly addresses this dimension
   - Medium confidence (0.4-0.7): inferred from indirect signals
   - Low confidence (<0.4): mostly guessing / text is silent
4. Add a brief NOTE explaining your reasoning for non-obvious scores

Respond with ONLY valid JSON in this exact format (no markdown, no preamble):
{{
  "genes": {{
    "ambiguity_response": {{
      "primary": 75,
      "secondary": 60,
      "confidence": 0.8,
      "note": "Explicitly explores multiple angles before concluding"
    }},
    ... (all 27 genes)
  }},
  "summary": "2-3 sentence personality summary",
  "dominant_traits": ["trait1", "trait2", "trait3"],
  "hidden_traits": ["trait1", "trait2"]
}}"""


# ── CALLING CLAUDE ──────────────────────────────────────────────────────────

def _call_claude_code(system_prompt: str, user_message: str,
                      model: str = "claude-sonnet-4-20250514") -> str:
    """Call Claude via Claude Code CLI."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as sp_file:
        sp_file.write(system_prompt)
        sp_path = sp_file.name

    try:
        cmd = [
            "claude", "-p",
            "--system-prompt-file", sp_path,
            "--model", model,
            "--output-format", "text",
            "--max-turns", "1",
        ]
        result = subprocess.run(
            cmd, input=user_message,
            capture_output=True, text=True, timeout=180,
        )
        if result.returncode != 0:
            print(f"⚠ Claude Code error: {result.stderr[:300]}")
            return None
        return result.stdout.strip()
    finally:
        os.unlink(sp_path)


def _parse_scores(response_text: str) -> dict:
    """Parse the JSON response from Claude."""
    # Strip markdown fences if present
    text = response_text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
    if text.endswith("```"):
        text = text.rsplit("```", 1)[0]
    text = text.replace("```json", "").replace("```", "").strip()

    return json.loads(text)


# ── MOCK ENCODER ────────────────────────────────────────────────────────────

def _mock_encode(soul_text: str) -> dict:
    """
    Heuristic-based encoding for testing without API calls.
    Looks for keyword signals in the text.
    """
    text = soul_text.lower()
    genes = {}

    # Keyword → gene mapping with (gene_name, direction, magnitude)
    signals = {
        # Cognitive
        "explore": ("ambiguity_response", +15),
        "curious": ("ambiguity_response", +10),
        "decisive": ("ambiguity_response", -15),
        "abstract": ("abstraction_preference", +15),
        "concrete": ("abstraction_preference", -15),
        "specific": ("abstraction_preference", -10),
        "principle": ("abstraction_preference", +10),
        "dense": ("information_density", +10),
        "concise": ("information_density", -5),
        "brief": ("information_density", -10),
        "future": ("temporal_orientation", +15),
        "forward": ("temporal_orientation", +10),
        "history": ("temporal_orientation", -10),
        "tradition": ("temporal_orientation", -15),
        "novel": ("novelty_seeking", +15),
        "creative": ("novelty_seeking", +10),
        "proven": ("novelty_seeking", -10),
        "established": ("novelty_seeking", -10),
        "surprising": ("pattern_completion", +15),
        "unexpected": ("pattern_completion", +10),
        "predictable": ("pattern_completion", -10),
        "careful": ("certainty_need", +10),
        "cautious": ("certainty_need", +10),
        "bold": ("certainty_need", -15),
        "analytical": ("analytical_drive", +15),
        "systematic": ("analytical_drive", +10),
        "intuiti": ("analytical_drive", -15),
        "detail": ("detail_orientation", +15),
        "granular": ("detail_orientation", +10),
        "big picture": ("detail_orientation", -10),
        "fast": ("pace_preference", +10),
        "energetic": ("pace_preference", +10),
        "deliberate": ("pace_preference", -15),
        "measured": ("pace_preference", -10),

        # Social
        "empathy": ("empathy_mode", +10),
        "empathetic": ("empathy_mode", +15),
        "feel": ("empathy_mode", +5),
        "warm": ("emotional_granularity", +10),
        "nuance": ("emotional_granularity", +10),
        "direct": ("confrontation_style", +15),
        "honest": ("confrontation_style", +10),
        "diplomatic": ("confrontation_style", -10),
        "gentle": ("confrontation_style", -10),
        "independent": ("authority_orientation", -15),
        "question": ("authority_orientation", -10),
        "respect": ("authority_orientation", +10),
        "personal": ("self_reference", +10),
        "share": ("self_reference", +5),
        "opinion": ("self_reference", +10),
        "risk": ("risk_tolerance", +10),

        # Communicative
        "verbose": ("verbal_density", +15),
        "terse": ("verbal_density", -15),
        "brief": ("verbal_density", -10),
        "casual": ("formality_gradient", -15),
        "informal": ("formality_gradient", -10),
        "professional": ("formality_gradient", +15),
        "formal": ("formality_gradient", +10),
        "humor": ("humor_activation", +15),
        "funny": ("humor_activation", +10),
        "witty": ("humor_activation", +10),
        "serious": ("humor_activation", -10),
        "metaphor": ("metaphor_affinity", +15),
        "analogy": ("metaphor_affinity", +10),
        "literal": ("metaphor_affinity", -10),
        "vivid": ("sensory_language", +10),
        "sensory": ("sensory_language", +15),
        "philosophy": ("cultural_time_depth", +10),
        "stoic": ("cultural_time_depth", +15),
        "ancient": ("cultural_time_depth", +10),
        "trend": ("cultural_time_depth", -10),
        "meme": ("cultural_time_depth", -15),
        "playful": ("playfulness", +15),
        "experiment": ("playfulness", +10),
        "serious": ("playfulness", -10),

        # Regulatory
        "adapt": ("context_sensitivity", +10),
        "context": ("context_sensitivity", +10),
        "consistent": ("context_sensitivity", -10),
        "fluid": ("mode_switching", +10),
        "versatile": ("mode_switching", +10),
        "focused": ("mode_switching", -10),
        "intense": ("trait_amplification", +10),
        "extreme": ("trait_amplification", +10),
        "moderate": ("trait_amplification", -10),
    }

    # Start everything at 50
    for gene_name in GENE_NAMES:
        genes[gene_name] = {"primary": 50.0, "secondary": 45.0, "confidence": 0.3,
                            "note": "default — no clear signal"}

    # Apply keyword signals
    for keyword, (gene, delta) in signals.items():
        if keyword in text:
            count = text.count(keyword)
            genes[gene]["primary"] = max(0, min(100, genes[gene]["primary"] + delta * min(count, 3)))
            genes[gene]["secondary"] = max(0, min(100, genes[gene]["secondary"] + delta * 0.6 * min(count, 3)))
            genes[gene]["confidence"] = min(1.0, genes[gene]["confidence"] + 0.15 * count)
            genes[gene]["note"] = f"keyword '{keyword}' found {count}x"

    return {
        "genes": genes,
        "summary": "Mock encoding based on keyword analysis",
        "dominant_traits": [],
        "hidden_traits": [],
    }


# ── GENOME CONSTRUCTION ────────────────────────────────────────────────────

def scores_to_genome(name: str, scores: dict) -> Genome:
    """
    Convert Claude's scoring output into a diploid genome.
    
    - Primary score → allele A (with higher dominance if confidence is high)
    - Secondary score → allele B (recessive)
    - Confidence affects dominance split
    """
    genome = Genome(name=name, generation=0)

    genes = scores["genes"]
    for gene_name in GENE_NAMES:
        if gene_name not in genes:
            # Missing gene — random initialization
            genome.loci[gene_name] = GeneLocus(
                allele_a=Allele(50, 0.5),
                allele_b=Allele(50, 0.5)
            )
            continue

        g = genes[gene_name]
        primary = float(g["primary"])
        secondary = float(g["secondary"])
        confidence = float(g.get("confidence", 0.5))

        # Higher confidence → more dominant primary allele
        # At confidence=1.0: dominance split is 0.8/0.2
        # At confidence=0.0: dominance split is 0.5/0.5
        dom_a = 0.5 + confidence * 0.3
        dom_b = 1.0 - dom_a

        genome.loci[gene_name] = GeneLocus(
            allele_a=Allele(primary, round(dom_a, 2)),
            allele_b=Allele(secondary, round(dom_b, 2))
        )

    return genome


# ── MAIN ────────────────────────────────────────────────────────────────────

def encode_soul(
    soul_path: str,
    name: str,
    style_path: str = None,
    mock: bool = False,
    model: str = "claude-sonnet-4-20250514",
    save_path: str = None,
) -> Genome:
    """
    Full pipeline: read SOUL.md → score with Claude → build genome.
    """
    # Read files
    with open(soul_path) as f:
        soul_text = f.read()

    style_text = None
    if style_path and os.path.exists(style_path):
        with open(style_path) as f:
            style_text = f.read()

    print(f"  📄 Read SOUL.md ({len(soul_text)} chars)")
    if style_text:
        print(f"  📄 Read STYLE.md ({len(style_text)} chars)")

    # Score
    if mock:
        print(f"  🔬 Mock encoding (keyword heuristics)...")
        scores = _mock_encode(soul_text + (style_text or ""))
    else:
        print(f"  🧠 Scoring with Claude ({model})...")
        prompt = _build_scoring_prompt(soul_text, style_text)
        response = _call_claude_code(
            "You are a personality psychometrics expert. Respond ONLY with valid JSON.",
            prompt,
            model=model,
        )
        if response is None:
            print("  ⚠ Claude call failed, falling back to mock encoding")
            scores = _mock_encode(soul_text + (style_text or ""))
        else:
            try:
                scores = _parse_scores(response)
            except json.JSONDecodeError as e:
                print(f"  ⚠ JSON parse error: {e}")
                print(f"  ⚠ Response preview: {response[:300]}")
                print(f"  ⚠ Falling back to mock encoding")
                scores = _mock_encode(soul_text + (style_text or ""))

    # Build genome
    genome = scores_to_genome(name, scores)

    # Display results
    phenotype = express(genome)
    print(f"\n  ═══ {name} — Encoded Genome ═══")
    print(f"  {scores.get('summary', 'No summary')}")
    if scores.get("dominant_traits"):
        print(f"  Dominant: {', '.join(scores['dominant_traits'])}")
    if scores.get("hidden_traits"):
        print(f"  Hidden:   {', '.join(scores['hidden_traits'])}")

    print(f"\n  Expressed phenotype:")
    for trait, val in sorted(phenotype.traits.items(), key=lambda x: -x[1]):
        bar = "█" * int(val / 5) + "░" * (20 - int(val / 5))
        print(f"    {trait:20s} {bar} {val:.1f}")

    if phenotype.active_interactions:
        print(f"\n  Active epistasis:")
        for desc in phenotype.active_interactions:
            print(f"    ⚡ {desc}")

    # Show high-confidence gene scores
    if "genes" in scores:
        high_conf = [(name, g) for name, g in scores["genes"].items()
                     if g.get("confidence", 0) >= 0.6]
        if high_conf:
            print(f"\n  High-confidence readings ({len(high_conf)} genes):")
            for gname, g in sorted(high_conf, key=lambda x: -x[1].get("confidence", 0))[:10]:
                defn = GENE_DEFINITIONS[gname]
                label = defn.low_label if g["primary"] < 50 else defn.high_label
                print(f"    {gname:30s} {g['primary']:5.1f} (conf={g['confidence']:.2f}) → {label}")
                if g.get("note"):
                    print(f"    {'':30s} {g['note']}")

    # Save
    if save_path is None:
        save_path = f"{name.lower().replace(' ', '_')}.dna.json"
    genome.save(save_path)
    print(f"\n  💾 Saved genome to {save_path}")

    # Show the system prompt it would generate
    prompt = render_prompt(genome, phenotype)
    prompt_path = save_path.replace(".dna.json", ".prompt.txt")
    with open(prompt_path, 'w') as f:
        f.write(prompt)
    print(f"  💾 Saved system prompt to {prompt_path}")

    return genome


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Reverse-engineer a SOUL.md into a breedable genome"
    )
    parser.add_argument("soul_path", help="Path to SOUL.md file")
    parser.add_argument("--name", required=True, help="Name for the personality")
    parser.add_argument("--style", help="Optional path to STYLE.md file")
    parser.add_argument("--mock", action="store_true", help="Use keyword heuristics (no API)")
    parser.add_argument("--model", default="claude-sonnet-4-20250514", help="Model for scoring")
    parser.add_argument("--output", help="Output path for .dna.json file")

    args = parser.parse_args()

    encode_soul(
        soul_path=args.soul_path,
        name=args.name,
        style_path=args.style,
        mock=args.mock,
        model=args.model,
        save_path=args.output,
    )
