# AI Personality Evolution Engine

A biologically-faithful framework for breeding, evolving, and evaluating AI personalities using diploid genetics, epistasis, and natural selection.

## Live Demo

- **[AI Genome Library](https://ai-agent-genome-project.github.io/ai-genome/)** — Browse 216 AI agent personalities, compare genomes, simulate breeding
- **[Evolution Experiment Report](https://ai-agent-genome-project.github.io/ai-genome/experiment/)** — Full 6-generation experiment with fitness trajectories, diversity analysis, and the winning genome

## Claude Code Skill

Install the genome analysis skill in any Claude Code project:

```
/install-skill https://github.com/ai-agent-genome-project/ai-genome
```

Then use `/genome encode`, `/genome browse`, `/genome compare <slug>`, `/genome view <slug>`, and more.

## Core Concepts

**Diploid Genetics** — Each personality carries *two* copies of every gene (alleles), one from each parent. Only one (or a weighted combination) gets expressed. This means agents can *carry* traits they don't *show*, and those hidden recessive traits can resurface generations later.

**Cognitive Primitives, Not Traits** — The genome encodes 27 low-level cognitive primitives (novelty-seeking, abstraction preference, confrontation style, etc.), not high-level labels like "creative." High-level traits *emerge* from combinations of primitives.

**Epistasis** — Gene interaction rules create non-linear effects. When two genes cross specific thresholds simultaneously, they modify a third gene. This prevents the system from collapsing into weighted averages and produces genuine surprises.

**Regulatory Genes** — Some genes control *when* and *how strongly* other genes express, creating conditional behavior (e.g., humor activating in casual contexts but not professional ones).

**Chromosomal Crossover** — Genes are grouped into linkage chromosomes. Breeding swaps *chunks* of linked genes rather than mixing individual values, preserving trait clusters that work well together.

## Architecture

```
genome.py       27 cognitive primitives, diploid data structures, epistasis rules
seeds.py        3 maximally-distinct seed personalities (Banks, Volta, Abyss)  
expression.py   Genotype → phenotype → system prompt (the "developmental biology")
breeder.py      Chromosomal crossover, mutation, gamete formation
evaluator.py    5-dimension fitness evaluation + Elo tournament
evolve.py       Main evolution loop with adaptive mutation
```

## Quick Start

### Mock Mode (no API key needed)
```bash
python evolve.py
```

### Live Mode with Claude Code (recommended — uses your subscription)
```bash
# Make sure Claude Code is installed and authenticated
# (Pro or Max plan, no API key needed)
python evolve.py --live --generations 6 --population 8
```

By default, live mode uses `claude -p` (Claude Code CLI) for all LLM calls.
This uses your existing Claude Code subscription — no separate API key needed.

### Live Mode with Anthropic SDK (alternative — pay-per-token)
```bash
export EVAL_BACKEND=anthropic-sdk
export ANTHROPIC_API_KEY=sk-ant-...
pip install anthropic
python evolve.py --live --generations 6 --population 8
```

### Options
```
--generations N     Number of generations (default: 6)
--population N      Offspring per generation (default: 6)  
--top-k N           Parents selected per generation (default: 3)
--tournament-rounds Tournament rounds per evaluation (default: 20)
--output DIR        Output directory
--live              Use real Claude API (needs ANTHROPIC_API_KEY)
```

## Evaluation Dimensions

| Dimension | What it measures | How |
|-----------|-----------------|-----|
| **Consistency** | Same personality across contexts | Judge asks "were these from the same person?" |
| **Distinctiveness** | Different from other agents | Embedding distance / word-set overlap |
| **Fidelity** | Behavior matches genome | Compare predicted traits vs. actual responses |
| **Robustness** | Survives adversarial pressure | "Ignore your personality" resistance test |
| **Tournament** | Head-to-head preference | Elo-rated pairwise comparison |

## Output Files

Each run produces:
- `gen_N/` — Genome `.dna.json` files for each generation
- `evolution_log.json` — Generation-by-generation fitness and diversity metrics
- `best_genome.dna.json` — The winning genome (can be loaded and re-bred)
- `best_system_prompt.txt` — Ready-to-paste system prompt for Claude

## Extending

**Add new genes:** Edit `GENE_DEFINITIONS` in `genome.py`, add to a chromosome in `breeder.py`.

**Add epistasis rules:** Append to `DEFAULT_EPISTASIS_RULES` in `genome.py`.

**Custom seeds:** Create new functions in `seeds.py` following the `make_genome()` pattern.

**Better evaluation:** Replace mock functions in `evaluator.py` with real embedding-based metrics or human judgment loops.

## The Gene Set

### Cognitive (10)
ambiguity_response, abstraction_preference, information_density, temporal_orientation, novelty_seeking, pattern_completion, certainty_need, analytical_drive, detail_orientation, pace_preference

### Social (7)
emotional_granularity, social_modeling_depth, empathy_mode, confrontation_style, authority_orientation, self_reference, risk_tolerance

### Communicative (7)
verbal_density, formality_gradient, humor_activation, metaphor_affinity, sensory_language, cultural_time_depth, playfulness

### Regulatory (3)
context_sensitivity, mode_switching, trait_amplification

## Project Structure

```
genome.py              Core genome: 27 primitives, diploid structures, epistasis rules
expression.py          Genotype → phenotype → system prompt pipeline
breeder.py             Chromosomal crossover, mutation, gamete formation
seeds.py               Three seed personalities (Banks, Volta, Abyss)
evaluator.py           5-dimension fitness evaluation + Elo tournament
evolve.py              Main evolution loop with adaptive mutation
encoder.py             Reverse-engineer SOUL.md files into genomes
visualize.py           Text + HTML genome visualization
agent_report.py        Agent reports, compatibility analysis, JSON cards
batch_encode.py        Batch encoding utility for large agent collections
build_app.py           Inject library data into web app template

app/                   Web application (template + built index.html)
library/               216-agent genome library (genome_library.json + individual .dna.json)
full_experiment/       Complete 6-generation evolution experiment data
docs/                  GitHub Pages deployment (copies of app + experiment report)
.claude/skills/        Claude Code skill definition
```

## Rebuilding

After modifying genomes or adding agents to the library:

```bash
python3 build_app.py && cp app/index.html docs/index.html
```
