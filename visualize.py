"""
visualize.py — Generate genome visualizations from .dna.json files.

Outputs:
  1. Text card — works in WhatsApp, Slack, terminal (Unicode block chars)
  2. HTML card — rich interactive visualization (saves to .html file)

Usage:
  python visualize.py path/to/genome.dna.json              # prints text card
  python visualize.py path/to/genome.dna.json --html        # also generates .html
  python visualize.py path/to/genome.dna.json --compact     # short version for chat
"""

import json
import os
import sys
import argparse
from genome import Genome, GENE_DEFINITIONS, GENE_NAMES, GeneCategory
from expression import express, render_prompt
from breeder import CHROMOSOMES


# ── TEXT VISUALIZATION ──────────────────────────────────────────────────────

def text_card(genome: Genome, compact: bool = False) -> str:
    """
    Generate a text-based genome card.
    Uses Unicode block characters — works in most terminals and chat apps.
    """
    phenotype = express(genome)
    g = phenotype.expressed_genes
    t = phenotype.traits

    lines = []

    # Header
    lines.append(f"┌{'─' * 52}┐")
    lines.append(f"│ 🧬  {genome.name:44s}   │")
    lines.append(f"│     Generation {str(genome.generation):36s}│")
    if genome.parent_a:
        lineage = f"{genome.parent_a} × {genome.parent_b}"
        lines.append(f"│     {lineage:46s}│")
    lines.append(f"├{'─' * 52}┤")

    # Phenotype
    lines.append(f"│ {'PHENOTYPE':50s} │")
    sorted_traits = sorted(t.items(), key=lambda x: -x[1])
    for trait_name, val in sorted_traits:
        filled = int(val / 5)
        bar = "█" * filled + "░" * (20 - filled)
        lines.append(f"│  {trait_name:16s} {bar} {val:5.1f}  │")

    if not compact:
        lines.append(f"├{'─' * 52}┤")

        # Genes by chromosome
        chr_labels = {
            "chr_cognitive_explore": ("🔍", "EXPLORE"),
            "chr_cognitive_process": ("⚙️ ", "PROCESS"),
            "chr_social":           ("💬", "SOCIAL"),
            "chr_communicative":    ("🗣️ ", "VOICE"),
            "chr_temporal_cultural": ("🕐", "TEMPORAL"),
            "chr_regulatory":       ("🎛️ ", "REGULATE"),
        }

        for chr_name, gene_names in CHROMOSOMES.items():
            icon, label = chr_labels.get(chr_name, ("  ", chr_name))
            lines.append(f"│ {icon} {label:48s}│")

            for gene_name in gene_names:
                locus = genome.loci[gene_name]
                a_val = locus.allele_a.value
                b_val = locus.allele_b.value
                expressed = g[gene_name]

                # Compact bar showing expressed value
                pos = int(expressed / 5)
                bar_chars = list("·" * 20)
                bar_chars[pos if pos < 20 else 19] = "●"
                # Show allele A position
                a_pos = int(a_val / 5)
                if a_pos < 20 and bar_chars[a_pos] != "●":
                    bar_chars[a_pos] = "┃"
                # Show allele B position
                b_pos = int(b_val / 5)
                if b_pos < 20 and bar_chars[b_pos] not in ("●", "┃"):
                    bar_chars[b_pos] = "╎"

                bar = "".join(bar_chars)
                defn = GENE_DEFINITIONS[gene_name]
                short_name = gene_name.replace("_", " ")[:18]
                dom = "A" if locus.allele_a.dominance >= locus.allele_b.dominance else "B"

                lines.append(
                    f"│  {short_name:18s} {bar} {expressed:4.0f} │"
                )

        # Epistasis
        if phenotype.active_interactions:
            lines.append(f"├{'─' * 52}┤")
            lines.append(f"│ {'⚡ EPISTASIS':50s} │")
            for desc in phenotype.active_interactions:
                # Wrap long descriptions
                if len(desc) > 48:
                    lines.append(f"│  {desc[:48]:48s} │")
                    lines.append(f"│  {desc[48:]:48s} │")
                else:
                    lines.append(f"│  {desc:48s}  │")

    lines.append(f"└{'─' * 52}┘")

    return "\n".join(lines)


def compact_card(genome: Genome) -> str:
    """Ultra-compact version for quick chat sharing."""
    phenotype = express(genome)
    t = phenotype.traits
    sorted_traits = sorted(t.items(), key=lambda x: -x[1])

    top3 = " · ".join(f"{n}={v:.0f}" for n, v in sorted_traits[:3])
    bot2 = " · ".join(f"{n}={v:.0f}" for n, v in sorted_traits[-2:])

    lineage = ""
    if genome.parent_a:
        lineage = f"\n  ↳ {genome.parent_a} × {genome.parent_b}"

    epistasis = len(phenotype.active_interactions)

    return (
        f"🧬 {genome.name} (gen {genome.generation}){lineage}\n"
        f"  ▲ {top3}\n"
        f"  ▼ {bot2}\n"
        f"  ⚡ {epistasis} active gene interactions"
    )


# ── HTML VISUALIZATION ──────────────────────────────────────────────────────

def html_card(genome: Genome, output_path: str = None) -> str:
    """
    Generate a rich HTML genome visualization.
    Returns the HTML string and optionally saves to file.
    """
    phenotype = express(genome)
    g = phenotype.expressed_genes
    t = phenotype.traits

    # Build the JS data object
    chromosomes_js = {}
    chr_names_nice = {
        "chr_cognitive_explore": "Cognitive — Exploration",
        "chr_cognitive_process": "Cognitive — Processing",
        "chr_social": "Social",
        "chr_communicative": "Communicative",
        "chr_temporal_cultural": "Temporal + Cultural",
        "chr_regulatory": "Regulatory",
    }
    chr_colors = {
        "chr_cognitive_explore": "var(--cognitive)",
        "chr_cognitive_process": "var(--cognitive)",
        "chr_social": "var(--social)",
        "chr_communicative": "var(--communicative)",
        "chr_temporal_cultural": "var(--communicative)",
        "chr_regulatory": "var(--regulatory)",
    }

    for chr_key, gene_names in CHROMOSOMES.items():
        nice_name = chr_names_nice.get(chr_key, chr_key)
        genes_data = {}
        for gn in gene_names:
            defn = GENE_DEFINITIONS[gn]
            locus = genome.loci[gn]
            genes_data[gn] = {
                "a": round(locus.allele_a.value),
                "b": round(locus.allele_b.value),
                "low": defn.low_label,
                "high": defn.high_label,
            }
        chromosomes_js[nice_name] = {
            "color": chr_colors.get(chr_key, "var(--text-dim)"),
            "genes": genes_data,
        }

    data_obj = {
        "name": genome.name,
        "generation": genome.generation,
        "parent_a": genome.parent_a,
        "parent_b": genome.parent_b,
        "phenotype": {k: round(v, 1) for k, v in t.items()},
        "chromosomes": chromosomes_js,
        "epistasis": [d for d in phenotype.active_interactions],
    }

    # Read the HTML template and inject data
    template_path = os.path.join(os.path.dirname(__file__), "genome_viz_template.html")

    if os.path.exists(template_path):
        with open(template_path) as f:
            html = f.read()
        # Replace the placeholder with real data
        html = html.replace("%%GENOME_DATA%%", json.dumps(data_obj, indent=2))
    else:
        # Fallback: inline minimal version
        html = _generate_inline_html(data_obj)

    if output_path:
        with open(output_path, 'w') as f:
            f.write(html)

    return html


def _generate_inline_html(data: dict) -> str:
    """Generate a self-contained HTML visualization."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{data['name']} — Genome</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=DM+Sans:wght@300;400;500;700&display=swap');
*{{margin:0;padding:0;box-sizing:border-box}}
:root{{--bg:#0a0a0f;--surface:#12121a;--surface-2:#1a1a26;--border:#2a2a3a;--text:#e8e8f0;--text-dim:#7a7a90;--accent:#00ffa3;--cognitive:#00b4d8;--social:#ff6b9d;--communicative:#ffd166;--regulatory:#c77dff;--strand-a:#00ffa3;--strand-b:#ff6b9d}}
body{{background:var(--bg);color:var(--text);font-family:'DM Sans',sans-serif;padding:40px 24px}}
.c{{max-width:900px;margin:0 auto}}
.h{{text-align:center;margin-bottom:48px}}
.n{{font-family:'Space Mono',monospace;font-size:42px;font-weight:700;background:linear-gradient(135deg,var(--accent),#00b4d8);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
.g{{display:inline-block;margin-top:8px;padding:4px 14px;border:1px solid var(--border);border-radius:20px;font-family:'Space Mono',monospace;font-size:12px;color:var(--text-dim);letter-spacing:2px;text-transform:uppercase}}
.l{{margin-top:12px;font-size:13px;color:var(--text-dim)}}
.l span{{color:var(--accent)}}
.st{{font-family:'Space Mono',monospace;font-size:11px;letter-spacing:3px;text-transform:uppercase;color:var(--text-dim);margin-bottom:20px;padding-bottom:8px;border-bottom:1px solid var(--border)}}
.pg{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:48px}}
.tc{{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:16px}}
.tn{{font-size:11px;text-transform:uppercase;letter-spacing:1.5px;color:var(--text-dim);margin-bottom:8px}}
.tv{{font-family:'Space Mono',monospace;font-size:28px;font-weight:700}}
.tb{{margin-top:8px;height:4px;background:var(--surface-2);border-radius:2px;overflow:hidden}}
.tf{{height:100%;border-radius:2px}}
.cl{{font-family:'Space Mono',monospace;font-size:10px;letter-spacing:2px;text-transform:uppercase;color:var(--text-dim);margin:20px 0 10px;display:flex;align-items:center;gap:8px}}
.d{{width:6px;height:6px;border-radius:50%}}
.gr{{display:flex;align-items:center;padding:6px 0;border-bottom:1px solid #ffffff06;gap:12px}}
.gn{{font-family:'Space Mono',monospace;font-size:11px;color:var(--text-dim);width:200px;flex-shrink:0}}
.gv{{flex:1;height:24px;position:relative}}
.ml{{position:absolute;left:50%;top:0;bottom:0;width:1px;background:var(--border)}}
.ab{{height:8px;border-radius:4px;position:absolute}}
.aa{{background:var(--strand-a);opacity:.8;top:4px}}
.ab2{{background:var(--strand-b);opacity:.5;top:12px}}
.gvl{{font-family:'Space Mono',monospace;font-size:10px;width:90px;flex-shrink:0;text-align:right;color:var(--text-dim)}}
.va{{color:var(--strand-a)}}.vb{{color:var(--strand-b)}}
.er{{display:flex;align-items:center;gap:12px;padding:12px 16px;background:var(--surface);border:1px solid var(--border);border-radius:8px;margin-bottom:8px;font-size:13px;color:var(--text-dim)}}
.ft{{text-align:center;padding-top:32px;border-top:1px solid var(--border);font-family:'Space Mono',monospace;font-size:10px;color:var(--text-dim);letter-spacing:2px;text-transform:uppercase;margin-top:48px}}
.lg{{display:flex;gap:24px;margin-bottom:20px;flex-wrap:wrap}}
.li{{display:flex;align-items:center;gap:6px;font-size:11px;color:var(--text-dim)}}
.ls{{width:12px;height:12px;border-radius:3px}}
@media(max-width:640px){{.pg{{grid-template-columns:repeat(2,1fr)}}.gn{{width:120px;font-size:10px}}.n{{font-size:28px}}}}
</style>
</head>
<body>
<div class="c" id="app"></div>
<script>
const D={json.dumps(data)};
function tc(v){{return v>=75?'var(--accent)':v>=55?'var(--cognitive)':v>=40?'var(--communicative)':'var(--social)'}}
const st=Object.entries(D.phenotype).sort((a,b)=>b[1]-a[1]);
let h='<div class="h"><div class="n">'+D.name+'</div><div class="g">Generation '+D.generation+'</div>';
if(D.parent_a)h+='<div class="l"><span>'+D.parent_a+'</span> × <span>'+D.parent_b+'</span></div>';
h+='</div><div class="st">Expressed Phenotype</div><div class="pg">';
st.forEach(([n,v])=>{{h+='<div class="tc"><div class="tn">'+n+'</div><div class="tv">'+v.toFixed(0)+'</div><div class="tb"><div class="tf" style="width:'+v+'%;background:'+tc(v)+'"></div></div></div>'}});
h+='</div><div class="st">Diploid Genome</div>';
h+='<div class="lg"><div class="li"><div class="ls" style="background:var(--strand-a)"></div>Allele A</div><div class="li"><div class="ls" style="background:var(--strand-b)"></div>Allele B</div><div class="li"><div class="ls" style="background:var(--border)"></div>Midpoint</div></div>';
Object.entries(D.chromosomes).forEach(([cn,chr])=>{{
h+='<div class="cl"><div class="d" style="background:'+chr.color+'"></div>'+cn+'</div>';
Object.entries(chr.genes).forEach(([gn,ge])=>{{
h+='<div class="gr"><div class="gn">'+gn.replace(/_/g,' ')+'</div><div class="gv"><div class="ml"></div>';
h+='<div class="ab aa" style="left:'+Math.min(ge.a,50)+'%;width:'+Math.abs(ge.a-50)+'%"></div>';
h+='<div class="ab ab2" style="left:'+Math.min(ge.b,50)+'%;width:'+Math.abs(ge.b-50)+'%"></div>';
h+='</div><div class="gvl"><span class="va">'+ge.a+'</span> / <span class="vb">'+ge.b+'</span></div></div>'}})
}});
if(D.epistasis.length){{h+='<div class="st" style="margin-top:48px">Active Epistasis</div>';D.epistasis.forEach(e=>{{h+='<div class="er">⚡ '+e+'</div>'}})}}
h+='<div class="ft">AI Personality Evolution Engine · genome v0.1</div>';
document.getElementById('app').innerHTML=h;
</script>
</body>
</html>"""


# ── MAIN ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Visualize a genome from .dna.json")
    parser.add_argument("genome_path", help="Path to .dna.json file")
    parser.add_argument("--html", action="store_true", help="Generate HTML visualization")
    parser.add_argument("--compact", action="store_true", help="Compact text card for chat")
    parser.add_argument("--output", help="Output path for HTML file")

    args = parser.parse_args()

    genome = Genome.load(args.genome_path)

    if args.compact:
        print(compact_card(genome))
    else:
        print(text_card(genome))

    if args.html:
        out_path = args.output or args.genome_path.replace(".dna.json", "_genome.html")
        html_card(genome, out_path)
        print(f"\n  💾 HTML visualization saved to {out_path}")
