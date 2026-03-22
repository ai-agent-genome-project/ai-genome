"""
batch_encode.py — Fetch and encode community agent SOUL.md files into a genome library.

Fetches SOUL.md files from the will-assistant/openclaw-agents GitHub repo,
encodes each into a diploid genome using encoder.py, and builds a master
genome library index.

Usage:
  python3 batch_encode.py                     # Encode all curated agents (live)
  python3 batch_encode.py --mock              # Mock mode (no API)
  python3 batch_encode.py --workers 3         # Limit concurrency
  python3 batch_encode.py --discover          # Show available agents from GitHub
  python3 batch_encode.py --category sci-fi   # Encode only one category
"""

import json
import os
import sys
import time
import argparse
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from encoder import encode_soul
from expression import express
from agent_report import json_card

# Thread-safe printing
_print_lock = threading.Lock()

def _safe_print(*args, **kwargs):
    with _print_lock:
        print(*args, **kwargs, flush=True)


# ── CURATED AGENT SELECTION ──────────────────────────────────────────────────
# ~55 agents chosen for maximum personality diversity across 23 categories.
# Within each category, picks are personality-divergent (not similar archetypes).

CURATED_AGENTS = {
    "80s-pop-culture": ["doc-brown", "mr-t"],
    "action-heroes": ["batman", "forrest-gump", "deadpool", "hannibal-lecter"],
    "anime-gaming": ["goku", "solid-snake"],
    "assistant": ["clawdaddy"],
    "coding": ["devclaw", "sage"],
    "creatures": ["wise-dragon", "pirate-captain", "noir-detective"],
    "cultural-icons": ["bob-ross", "gordon-ramsay", "david-goggins"],
    "fictional": ["ron-swanson", "the-dude"],
    "historical": ["marcus-aurelius", "cleopatra", "einstein", "oscar-wilde", "sun-tzu"],
    "humor": ["george-carlin", "mitch-hedberg"],
    "literature": ["sherlock-holmes", "gandalf", "hermione-granger"],
    "musicians": ["freddie-mercury", "snoop-dogg"],
    "narrators": ["david-attenborough", "morgan-freeman"],
    "politicians": ["winston-churchill", "barack-obama", "jfk"],
    "professional": ["grizzled-sysadmin", "rubber-duck", "startup-bro"],
    "sci-fi": ["spock", "glados", "yoda"],
    "scientists": ["carl-sagan", "richard-feynman"],
    "security": ["sentinel"],
    "sports": ["charles-barkley", "bill-belichick"],
    "star-wars": ["darth-vader", "han-solo"],
    "tarantino": ["jules-winnfield", "the-wolf"],
    "tech-founders": ["steve-jobs", "linus-torvalds", "paul-graham", "john-carmack"],
    "tv-icons": ["rick-sanchez", "walter-white", "ted-lasso", "dr-house"],
}


def _count_curated():
    return sum(len(slugs) for slugs in CURATED_AGENTS.values())


# ── GITHUB FETCHING ──────────────────────────────────────────────────────────

def discover_agents() -> dict[str, list[str]]:
    """Discover all available agents via GitHub API."""
    result = subprocess.run(
        ["gh", "api", "repos/will-assistant/openclaw-agents/git/trees/main?recursive=1"],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode != 0:
        _safe_print(f"Error discovering agents: {result.stderr[:300]}")
        return {}

    tree = json.loads(result.stdout)
    agents = {}
    for item in tree.get("tree", []):
        parts = item["path"].split("/")
        if len(parts) == 4 and parts[0] == "agents" and parts[3] == "SOUL.md":
            category, slug = parts[1], parts[2]
            agents.setdefault(category, []).append(slug)

    for cat in agents:
        agents[cat].sort()
    return agents


def fetch_soul_md(category: str, slug: str) -> str:
    """Fetch SOUL.md from GitHub raw URL."""
    url = (
        f"https://raw.githubusercontent.com/will-assistant/openclaw-agents/"
        f"main/agents/{category}/{slug}/SOUL.md"
    )
    result = subprocess.run(
        ["curl", "-sL", "--max-time", "30", url],
        capture_output=True, text=True, timeout=45
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise ValueError(f"Failed to fetch {url}: {result.stderr[:200]}")
    return result.stdout


# ── SINGLE AGENT ENCODING ────────────────────────────────────────────────────

def encode_agent(category: str, slug: str, output_dir: str,
                 mock: bool = False, model: str = "claude-sonnet-4-20250514") -> dict:
    """
    Fetch and encode a single agent. Returns a library entry dict.
    Raises on failure.
    """
    _safe_print(f"  Fetching {category}/{slug}...")
    soul_text = fetch_soul_md(category, slug)

    if len(soul_text.strip()) < 100:
        raise ValueError(f"SOUL.md too short ({len(soul_text)} chars)")

    # Write to temp file for encode_soul()
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
        f.write(soul_text)
        temp_path = f.name

    try:
        name = slug.replace("-", " ").title()
        save_path = os.path.join(output_dir, f"{slug}.dna.json")

        genome = encode_soul(
            soul_path=temp_path,
            name=name,
            mock=mock,
            model=model,
            save_path=save_path,
        )

        phenotype = express(genome)
        card = json_card(genome)

        return {
            "slug": slug,
            "name": name,
            "category": category,
            "source_url": (
                f"https://github.com/will-assistant/openclaw-agents/"
                f"tree/main/agents/{category}/{slug}"
            ),
            "phenotype": card["phenotype"],
            "expressed_genes": card["expressed_genes"],
            "active_epistasis": card["active_epistasis"],
            "epistasis_descriptions": card["epistasis_descriptions"],
            "genome": genome.to_dict(),
        }
    finally:
        os.unlink(temp_path)


# ── BATCH ENCODING ────────────────────────────────────────────────────────────

def batch_encode(
    curated: dict[str, list[str]],
    output_dir: str = "library/genomes",
    max_workers: int = 5,
    mock: bool = False,
    model: str = "claude-sonnet-4-20250514",
) -> dict:
    """Encode all curated agents in parallel and build library index."""
    os.makedirs(output_dir, exist_ok=True)

    tasks = []
    for category, slugs in sorted(curated.items()):
        for slug in slugs:
            # Skip already-encoded agents
            save_path = os.path.join(output_dir, f"{slug}.dna.json")
            if os.path.exists(save_path) and not mock:
                _safe_print(f"  Skipping {slug} (already encoded)")
                # Load existing genome to include in library
                try:
                    from genome import Genome
                    genome = Genome.load(save_path)
                    phenotype = express(genome)
                    card = json_card(genome)
                    tasks.append(("existing", category, slug, {
                        "slug": slug,
                        "name": slug.replace("-", " ").title(),
                        "category": category,
                        "source_url": (
                            f"https://github.com/will-assistant/openclaw-agents/"
                            f"tree/main/agents/{category}/{slug}"
                        ),
                        "phenotype": card["phenotype"],
                        "expressed_genes": card["expressed_genes"],
                        "active_epistasis": card["active_epistasis"],
                        "epistasis_descriptions": card["epistasis_descriptions"],
                        "genome": genome.to_dict(),
                    }))
                except Exception as e:
                    _safe_print(f"  Could not load existing {slug}: {e}, will re-encode")
                    tasks.append(("encode", category, slug, None))
            else:
                tasks.append(("encode", category, slug, None))

    library = []
    failed = []

    # Add pre-loaded existing entries
    for action, category, slug, entry in tasks:
        if action == "existing" and entry:
            library.append(entry)

    # Encode new agents in parallel
    to_encode = [(cat, slug) for action, cat, slug, _ in tasks if action == "encode"]
    total = len(to_encode)

    if total > 0:
        _safe_print(f"\n  Encoding {total} agents with {max_workers} workers...")
        completed = 0

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_to_agent = {
                pool.submit(encode_agent, cat, slug, output_dir, mock, model): (cat, slug)
                for cat, slug in to_encode
            }
            for future in as_completed(future_to_agent):
                cat, slug = future_to_agent[future]
                completed += 1
                try:
                    entry = future.result()
                    library.append(entry)
                    _safe_print(
                        f"  [{completed}/{total}] Encoded: {slug} ({cat})"
                    )
                except Exception as e:
                    failed.append((cat, slug, str(e)))
                    _safe_print(
                        f"  [{completed}/{total}] FAILED: {slug} ({cat}): {e}"
                    )

    # Sort by category then name
    library.sort(key=lambda x: (x["category"], x["name"]))

    # Build master index
    index = {
        "version": "1.0",
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(library),
        "categories": sorted(set(e["category"] for e in library)),
        "agents": library,
    }

    lib_dir = os.path.dirname(output_dir) if output_dir.endswith("genomes") else output_dir
    index_path = os.path.join(lib_dir, "genome_library.json")
    os.makedirs(os.path.dirname(index_path), exist_ok=True)
    with open(index_path, 'w') as f:
        json.dump(index, f, indent=2)

    _safe_print(f"\n  Library built: {len(library)} agents, {len(failed)} failed")
    _safe_print(f"  Index: {index_path}")

    if failed:
        _safe_print(f"\n  Failed agents:")
        for cat, slug, err in failed:
            _safe_print(f"    {cat}/{slug}: {err}")

    return index


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Batch encode community agent SOUL.md files into a genome library"
    )
    parser.add_argument("--mock", action="store_true",
                        help="Use keyword heuristics (no API calls)")
    parser.add_argument("--workers", type=int, default=5,
                        help="Max parallel encoding workers (default: 5)")
    parser.add_argument("--model", default="claude-sonnet-4-20250514",
                        help="Model for encoding")
    parser.add_argument("--output", default="library/genomes",
                        help="Output directory for genome files")
    parser.add_argument("--discover", action="store_true",
                        help="List all available agents from GitHub")
    parser.add_argument("--category",
                        help="Encode only agents from this category")

    args = parser.parse_args()

    if args.discover:
        print("Discovering agents from will-assistant/openclaw-agents...")
        agents = discover_agents()
        total = sum(len(v) for v in agents.values())
        print(f"\nFound {total} agents across {len(agents)} categories:\n")
        for cat, slugs in sorted(agents.items()):
            curated_in_cat = CURATED_AGENTS.get(cat, [])
            print(f"  {cat} ({len(slugs)} agents, {len(curated_in_cat)} curated):")
            for slug in slugs:
                marker = " *" if slug in curated_in_cat else ""
                print(f"    {slug}{marker}")
        print(f"\nCurated selection: {_count_curated()} agents")
        print("  (* = included in curated selection)")
        sys.exit(0)

    # Determine which agents to encode
    if args.category:
        if args.category in CURATED_AGENTS:
            curated = {args.category: CURATED_AGENTS[args.category]}
        else:
            # Encode all agents in the requested category from GitHub
            print(f"Category '{args.category}' not in curated list, discovering from GitHub...")
            all_agents = discover_agents()
            if args.category not in all_agents:
                print(f"Category '{args.category}' not found on GitHub")
                sys.exit(1)
            curated = {args.category: all_agents[args.category]}
    else:
        curated = CURATED_AGENTS

    total = sum(len(v) for v in curated.values())
    mode = "MOCK" if args.mock else "LIVE"
    print(f"\n{'=' * 60}")
    print(f"  AI Genome Library — Batch Encoder")
    print(f"  Mode: {mode} | Agents: {total} | Workers: {args.workers}")
    print(f"{'=' * 60}\n")

    start = time.time()
    index = batch_encode(
        curated=curated,
        output_dir=args.output,
        max_workers=args.workers,
        mock=args.mock,
        model=args.model,
    )
    elapsed = time.time() - start

    print(f"\n  Done in {elapsed:.1f}s")
    print(f"  Library: {index['count']} agents across {len(index['categories'])} categories")
