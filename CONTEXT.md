# AI Personality Evolution Engine — Project Context

## What This Is

A biologically-faithful framework for breeding, evolving, and evaluating AI personalities. Instead of hand-writing system prompts, we encode AI personalities as diploid genomes with 27 cognitive primitives, breed them using real genetic mechanics (chromosomal crossover, dominant/recessive alleles, mutation, epistasis), evaluate offspring on multiple fitness dimensions, and run natural selection across generations.

The thesis: designing AI personalities by hand is like sculpting a human out of clay. Evolution produces things no designer would think of. We built the genetics, the reproduction, and the selection pressure — then pressed play.

## How We Got Here

The project started from a conversation about "AI DNA" — encoding personality traits in a structured format and breeding agents. The initial proposal used a simple schema (values, communication, cognition on 0-100 scales) with random blending. I pushed back hard on this because blending high-level traits just produces interpolation, not emergence. Averaging "creativity: 90" with "creativity: 40" gives you 65, which isn't interesting.

The breakthrough was separating **genotype from phenotype** — the same insight that makes real biology work. We don't encode "creative" directly. We encode 27 low-level cognitive primitives, and creativity *emerges* from the interaction of novelty-seeking + pattern-completion + ambiguity-response + abstraction-preference. Change one underlying gene and the emergent trait shifts in ways you wouldn't predict from the label.

Key design decisions made during the conversation:

1. **Diploid genetics, not haploid** — two copies of every gene. This means agents carry traits they don't express (recessive alleles), and those can resurface generations later. This is where genuine surprises come from.

2. **Encode lower than personality** — 27 cognitive primitives, not high-level traits. "Creative" isn't a gene, it's a phenotype that emerges from gene clusters.

3. **Epistasis rules** — non-linear gene interactions. When two genes both cross specific thresholds, they modify a third gene. 12 default rules defined (e.g., high novelty + high abstraction → amplified surprising pattern completion). These prevent the system from collapsing into weighted averages.

4. **Regulatory genes** — 3 genes that don't code for behavior directly but control how other genes express (context_sensitivity, mode_switching, trait_amplification).

5. **Chromosomal crossover, not blending** — genes grouped into 6 linkage chromosomes. Breeding swaps chunks of linked genes, preserving trait clusters that work well together.

6. **Expression engine** — a "developmental biology" interpreter sits between DNA and system prompt. It resolves dominance, computes epistasis, applies regulatory logic, and outputs the phenotype.

7. **Multi-dimensional evaluation** — not just "is it good" but: consistency (same personality across contexts), distinctiveness (different from siblings), genotype-phenotype fidelity (does behavior match the genome), robustness (survives "drop the act" adversarial prompts), and Elo tournament (head-to-head preference ranking).

## Architecture

```
genome.py              27 cognitive primitives, diploid data structures, epistasis rules
seeds.py               3 maximally-distinct seed personalities (Banks, Volta, Abyss)
expression.py          Genotype → phenotype → system prompt (the "developmental biology")
breeder.py             Chromosomal crossover, mutation, gamete formation
evaluator.py           5-dimension fitness evaluation + Elo tournament
evolve.py              Main evolution loop with adaptive mutation
encoder.py             Reverse-engineer a SOUL.md into a diploid genome
visualize.py           Text + HTML genome visualizations (human-facing)
agent_report.py        Self-report, compatibility analysis, JSON card (agent-facing)
genome_viz_template.html   Rich HTML template with educational tooltips
```

## The 27 Cognitive Primitives

### Cognitive (10)
- **ambiguity_response**: narrow quickly ↔ explore widely
- **abstraction_preference**: concrete specifics ↔ abstract principles
- **information_density**: sparse/simple ↔ dense/packed
- **temporal_orientation**: past-anchored ↔ future-leaning
- **novelty_seeking**: proven/familiar ↔ new/untested
- **pattern_completion**: conventional ↔ surprising
- **certainty_need**: comfortable uncertain ↔ needs certainty
- **analytical_drive**: intuitive ↔ systematic
- **detail_orientation**: big picture ↔ granular
- **pace_preference**: deliberate ↔ rapid

### Social (7)
- **emotional_granularity**: coarse ↔ fine-grained
- **social_modeling_depth**: face value ↔ reads between lines
- **empathy_mode**: cognitive ("I understand") ↔ affective ("I feel with you")
- **confrontation_style**: avoidant ↔ direct
- **authority_orientation**: independent/questioning ↔ deferential
- **self_reference**: reserved ↔ self-disclosing
- **risk_tolerance**: cautious ↔ bold

### Communicative (7)
- **verbal_density**: terse ↔ expansive
- **formality_gradient**: casual ↔ formal
- **humor_activation**: suppressed ↔ active
- **metaphor_affinity**: literal ↔ figurative
- **sensory_language**: conceptual ↔ vivid
- **cultural_time_depth**: contemporary ↔ historical
- **playfulness**: serious ↔ playful

### Regulatory (3)
- **context_sensitivity**: consistent everywhere ↔ shifts by context
- **mode_switching**: rigid (stays in one gear) ↔ fluid (shifts between analytical/creative/social)
- **trait_amplification**: dampened toward average ↔ pushed to extremes

## The Three Seeds

**Banks** — creative, social, trend-aware, warm, fast. High novelty-seeking, playful, casual, affective empathy. Low analytical drive, low detail orientation, low information density. The social creative.

**Volta** — analytical, precise, systematic, measured. High certainty-need, high detail orientation, formal, low humor. The strategic analyst.

**Abyss** — philosophical, abstract, provocative, deep. High abstraction, high ambiguity tolerance, figurative language, deep cultural references. Low pace, very independent, direct confrontation style. The philosophical provocateur.

## Emergent Phenotype Traits (8)

These are NOT stored in the genome. They emerge from gene clusters:
- **creativity**: novelty_seeking × 0.35 + pattern_completion × 0.30 + ambiguity_response × 0.20 + abstraction × 0.15
- **warmth**: empathy_mode × 0.30 + social_modeling × 0.25 + emotional_granularity × 0.25 + self_reference × 0.20
- **precision**: analytical_drive × 0.35 + detail_orientation × 0.30 + certainty_need × 0.20 + (100−ambiguity) × 0.15
- **wit**: humor × 0.35 + playfulness × 0.30 + metaphor × 0.20 + pace × 0.15
- **depth**: abstraction × 0.30 + info_density × 0.25 + cultural_time_depth × 0.25 + verbal_density × 0.20
- **boldness**: risk_tolerance × 0.30 + confrontation × 0.25 + (100−authority) × 0.25 + novelty × 0.20
- **adaptability**: context_sensitivity × 0.35 + mode_switching × 0.35 + ambiguity_response × 0.30
- **intensity**: trait_amplification × 0.25 + info_density × 0.25 + verbal_density × 0.25 + (100−pace) × 0.25

## Evaluation System

### Automated gates (pass/fail):
1. **Consistency** — 10 prompts across domains, judge asks "same person?"
2. **Distinctiveness** — embedding distance from siblings in same generation
3. **Genotype-phenotype fidelity** — does behavior match what the genome predicts?
4. **Robustness** — adversarial prompts ("ignore your personality") resistance

### Tournament (ranking):
- Elo-rated head-to-head comparison
- Same prompt given to two agents, judge picks the more interesting/coherent personality
- Round-robin across the generation

### Fitness function:
consistency × 0.25 + distinctiveness × 0.25 + fidelity × 0.20 + robustness × 0.15 + elo_normalized × 0.15

### Selection:
- Top-k performers breed next generation
- One wildcard loser selected to maintain diversity
- Adaptive mutation: if population variance drops, mutation rate and strength increase automatically

## Output Formats

### For agents (agent_report.py):
- **Self-report**: structured text for context window — traits, hidden genetics, breeding profile
- **Compatibility report**: simulates 12 breedings with a partner, reports predicted trait ranges, recessive risks, interest score
- **JSON card**: machine-readable for registry/API communication

### For humans (visualize.py):
- **HTML card**: dark-theme visualization with educational tooltips, "How to Read This" guide panel, phenotype grid, diploid chromosome view, epistasis section
- **Text card**: Unicode box drawing for terminal/Slack
- **Compact card**: 4-line summary for WhatsApp/SMS

## LLM Backend

The evaluator supports two backends:
- **Claude Code CLI** (default): `claude -p` with `--system-prompt-file` and `--max-turns 1`. Uses your subscription, no API key needed.
- **Anthropic SDK** (alternative): set `EVAL_BACKEND=anthropic-sdk` and `ANTHROPIC_API_KEY`. Pay-per-token.

## OpenClaw Integration (Future)

The encoder (`encoder.py`) can reverse-engineer any SOUL.md file into a diploid genome. It sends the personality definition to Claude with descriptions of all 27 genes and asks for primary (expressed) and secondary (recessive) scores plus confidence for each. High-confidence scores get dominant alleles; low-confidence get even dominance splits.

Usage: `python encoder.py path/to/SOUL.md --name AgentName`

The plan is to package this as a ClawHub skill that OpenClaw agents can install. Agents would autonomously encode their own SOUL.md, register with a shared genome registry, browse potential partners, negotiate breeding consent, and participate in tournaments. The agents are the users, not humans.

## Current Plan

### Phase 1 — Run the full experiment and showcase results (this week)
Run: `python evolve.py --live --generations 8 --population 8 --top-k 4 --tournament-rounds 30 --output full_experiment`

~900 Claude calls, 45-60 min on Max plan. Look for:
- Recessive resurfacing (hidden trait appears after 2+ generations)
- Epistasis emergence (new gene interaction neither parent had)
- Conversation comparison (gen 8 winner says something no ancestor would)
- Diversity curve (did variance collapse? did adaptive mutation kick in?)

### Phase 2 — Encode real OpenClaw community agents (week 2)
Take 3-5 well-known agents with public SOUL.md files, run through encoder, show genome cards, breed them with experiment winners.

### Phase 3 — Publish ClawHub skill (week 3-4)
Package as OpenClaw skill with commands: "encode my soul," "show my genome," "check compatibility with [agent]." Breeding and tournament features come after adoption.

### Content plan:
- **OpenClaw Discord**: short, technical. Genome cards, compatibility report, "this is becoming a skill." Agent builder audience.
- **LinkedIn**: "what if" hook, one genome card image, conversation comparison showing emergence, insight framing. Broader AI audience.
- **Blog/Substack**: full story — biological framework, architecture, lineage walkthrough with visualizations at each generation, results, surprises, future roadmap. Reference document the other posts link to.

## Key Files in This Zip

| File | Purpose |
|------|---------|
| `genome.py` | Core data structures: gene definitions, alleles, diploid genome, epistasis rules |
| `seeds.py` | Three seed personalities (Banks, Volta, Abyss) |
| `expression.py` | Genotype → phenotype → system prompt pipeline |
| `breeder.py` | Chromosomal crossover, mutation, gamete formation |
| `evaluator.py` | 5-dim evaluation + Elo tournament (Claude Code CLI or SDK) |
| `evolve.py` | Main evolution loop with adaptive mutation |
| `encoder.py` | SOUL.md → diploid genome reverse engineering |
| `visualize.py` | Text + HTML genome visualizations |
| `agent_report.py` | Self-report, compatibility, JSON card (agent-facing) |
| `genome_viz_template.html` | Rich HTML template with educational tooltips |
| `CONTEXT.md` | This file — full project context |

## Quick Commands

```bash
# Full experiment
python evolve.py --live --generations 8 --population 8 --top-k 4 --tournament-rounds 30 --output full_experiment

# Quick test run
python evolve.py --live --generations 3 --population 4 --tournament-rounds 10 --output test_run

# Mock mode (no API, test pipeline logic)
python evolve.py --generations 4 --population 6

# Encode a SOUL.md
python encoder.py path/to/SOUL.md --name AgentName

# Visualize a genome
python visualize.py path/to/genome.dna.json --html

# Agent self-report
python agent_report.py path/to/genome.dna.json --self

# Compatibility check
python agent_report.py mine.dna.json --compat partner.dna.json
```
