"""
generate_charts.py — Create Medium-ready chart images for the blog post.
Dark theme matching the experiment report aesthetic.
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import json
import os

# ── THEME ────────────────────────────────────────────────────────────────────
BG = '#08080d'
SURFACE = '#101018'
BORDER = '#2a2a3a'
TEXT = '#e4e4ef'
TEXT_MID = '#a0a0b8'
TEXT_DIM = '#6a6a82'
ACCENT = '#00ffa3'
COGNITIVE = '#00b4d8'
SOCIAL = '#ff6b9d'
COMMUNICATIVE = '#ffd166'
REGULATORY = '#c77dff'
DANGER = '#ff4466'

OUT = 'medium_images'

plt.rcParams.update({
    'figure.facecolor': BG,
    'axes.facecolor': SURFACE,
    'axes.edgecolor': BORDER,
    'axes.labelcolor': TEXT_MID,
    'xtick.color': TEXT_DIM,
    'ytick.color': TEXT_DIM,
    'text.color': TEXT,
    'grid.color': BORDER,
    'grid.alpha': 0.5,
    'font.family': 'sans-serif',
    'font.size': 13,
})


def save(fig, name, dpi=200):
    fig.savefig(os.path.join(OUT, name), dpi=dpi, bbox_inches='tight',
                facecolor=BG, edgecolor='none', pad_inches=0.3)
    plt.close(fig)
    print(f"  Saved {name}")


# ═══════════════════════════════════════════════════════════════════════════════
# 1. FITNESS TRAJECTORY
# ═══════════════════════════════════════════════════════════════════════════════

def chart_fitness():
    gens = [1, 2, 3, 4, 5, 6]
    best =    [84.1, 82.3, 81.6, 78.7, 79.3, 76.2]
    avg =     [76.5, 79.0, 77.4, 75.8, 76.2, 70.4]
    worst =   [65.3, 73.6, 69.3, 67.3, 70.3, 64.6]

    fig, ax = plt.subplots(figsize=(10, 5.5))

    # Shaded region between best and worst
    ax.fill_between(gens, worst, best, color=ACCENT, alpha=0.06)

    # Lines
    ax.plot(gens, best, color=ACCENT, linewidth=3, marker='o', markersize=9,
            markerfacecolor=ACCENT, markeredgecolor=BG, markeredgewidth=2,
            label='Best', zorder=5)
    ax.plot(gens, avg, color=COGNITIVE, linewidth=2, alpha=0.5,
            marker='s', markersize=6, label='Average')
    ax.plot(gens, worst, color=SOCIAL, linewidth=1.5, linestyle='--',
            alpha=0.4, label='Worst')

    # Annotate best scores
    for i, (g, b) in enumerate(zip(gens, best)):
        weight = 'bold' if i == 0 else 'normal'
        size = 14 if i == 0 else 11
        ax.annotate(f'{b}', (g, b), textcoords='offset points',
                    xytext=(0, 14), ha='center', fontsize=size,
                    fontweight=weight, color=ACCENT)

    # Highlight Gen1
    ax.annotate('HYBRID VIGOR', (1, 84.1), textcoords='offset points',
                xytext=(60, 25), ha='center', fontsize=10, color=ACCENT,
                fontstyle='italic', alpha=0.7,
                arrowprops=dict(arrowstyle='->', color=ACCENT, alpha=0.4))

    ax.set_xlabel('Generation', fontsize=13, labelpad=10)
    ax.set_ylabel('Fitness Score', fontsize=13, labelpad=10)
    ax.set_xticks(gens)
    ax.set_xticklabels([f'Gen {g}' for g in gens])
    ax.set_ylim(58, 92)
    ax.grid(True, axis='y', linestyle='--', alpha=0.3)
    ax.legend(loc='upper right', framealpha=0.3, edgecolor=BORDER,
              facecolor=SURFACE, fontsize=11)
    ax.set_title('Fitness Trajectory Across 6 Generations',
                 fontsize=16, fontweight='bold', pad=15, color=TEXT)

    save(fig, '01_fitness_trajectory.png')


# ═══════════════════════════════════════════════════════════════════════════════
# 2. DIVERSITY TRAJECTORY
# ═══════════════════════════════════════════════════════════════════════════════

def chart_diversity():
    gens = [1, 2, 3, 4, 5, 6]
    diversity = [197, 202, 264, 155, 211, 208]
    colors = [REGULATORY, REGULATORY, REGULATORY, DANGER, REGULATORY, REGULATORY]

    fig, ax = plt.subplots(figsize=(10, 5.5))

    # Area fill
    ax.fill_between(gens, 0, diversity, color=REGULATORY, alpha=0.08)

    # Line
    ax.plot(gens, diversity, color=REGULATORY, linewidth=2.5,
            marker='o', markersize=10, zorder=5)

    # Color the collapse point differently
    for i, (g, d, c) in enumerate(zip(gens, diversity, colors)):
        ax.plot(g, d, 'o', color=c, markersize=10, markeredgecolor=BG,
                markeredgewidth=2, zorder=6)
        weight = 'bold' if i in [2, 3] else 'normal'
        size = 14 if i in [2, 3] else 11
        color = c if i == 3 else REGULATORY
        ax.annotate(f'{d}', (g, d), textcoords='offset points',
                    xytext=(0, 14), ha='center', fontsize=size,
                    fontweight=weight, color=color)

    # Annotations
    ax.annotate('PEAK\nDIVERSITY', (3, 264), textcoords='offset points',
                xytext=(50, 5), ha='center', fontsize=10,
                color=REGULATORY, fontstyle='italic', alpha=0.8,
                arrowprops=dict(arrowstyle='->', color=REGULATORY, alpha=0.4))

    ax.annotate('COLLAPSE\nmutation rate\n10% → 25%', (4, 155),
                textcoords='offset points', xytext=(55, -30), ha='center',
                fontsize=10, color=DANGER, fontstyle='italic', alpha=0.8,
                arrowprops=dict(arrowstyle='->', color=DANGER, alpha=0.5))

    ax.set_xlabel('Generation', fontsize=13, labelpad=10)
    ax.set_ylabel('Gene Variance (Diversity)', fontsize=13, labelpad=10)
    ax.set_xticks(gens)
    ax.set_xticklabels([f'Gen {g}' for g in gens])
    ax.set_ylim(80, 310)
    ax.grid(True, axis='y', linestyle='--', alpha=0.3)
    ax.set_title('Population Diversity Across 6 Generations',
                 fontsize=16, fontweight='bold', pad=15, color=TEXT)

    save(fig, '02_diversity_trajectory.png')


# ═══════════════════════════════════════════════════════════════════════════════
# 3. WINNER TRAIT PROFILE (Gen1_02)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_winner():
    traits = ['Creativity', 'Boldness', 'Warmth', 'Wit', 'Depth',
              'Adaptability', 'Intensity', 'Precision']
    values = [89, 85, 81, 76, 71, 68, 61, 36]
    colors = [ACCENT, ACCENT, COGNITIVE, COGNITIVE, COGNITIVE,
              COMMUNICATIVE, COMMUNICATIVE, SOCIAL]

    fig, ax = plt.subplots(figsize=(10, 5))

    bars = ax.barh(traits[::-1], values[::-1], color=colors[::-1],
                   height=0.65, edgecolor='none', alpha=0.85)

    # Value labels
    for bar, val in zip(bars, values[::-1]):
        ax.text(bar.get_width() + 1.5, bar.get_y() + bar.get_height()/2,
                f'{val}', va='center', fontsize=13, fontweight='bold',
                color=TEXT)

    ax.set_xlim(0, 105)
    ax.set_xlabel('Score (0-100)', fontsize=12, labelpad=10)
    ax.grid(True, axis='x', linestyle='--', alpha=0.2)
    ax.set_title('Gen1_02 — The Winner\nBanks × Abyss  |  Fitness: 84.1  |  3 Epistasis Rules',
                 fontsize=15, fontweight='bold', pad=15, color=TEXT)

    # Add a subtle reference line at 50
    ax.axvline(x=50, color=TEXT_DIM, linestyle=':', alpha=0.3)
    ax.text(50, -0.6, 'median', ha='center', fontsize=9, color=TEXT_DIM, alpha=0.6)

    save(fig, '03_winner_profile.png')


# ═══════════════════════════════════════════════════════════════════════════════
# 4. THREE SEEDS COMPARISON (Radar / Spider chart)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_seeds():
    traits = ['Creativity', 'Warmth', 'Precision', 'Wit',
              'Depth', 'Boldness', 'Adaptability', 'Intensity']

    # Approximate seed trait profiles from gene values
    banks = [82, 78, 28, 72, 25, 75, 70, 45]
    volta = [20, 30, 85, 18, 68, 55, 35, 72]
    abyss = [70, 22, 48, 40, 88, 78, 42, 80]

    n = len(traits)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    ax.set_facecolor(SURFACE)
    fig.patch.set_facecolor(BG)

    for data, color, name, alpha in [
        (banks, ACCENT, 'Banks', 0.25),
        (volta, COGNITIVE, 'Volta', 0.2),
        (abyss, REGULATORY, 'Abyss', 0.2),
    ]:
        values = data + data[:1]
        ax.plot(angles, values, color=color, linewidth=2.5, label=name)
        ax.fill(angles, values, color=color, alpha=alpha)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(traits, fontsize=11, color=TEXT_MID)
    ax.set_ylim(0, 100)
    ax.set_yticks([25, 50, 75, 100])
    ax.set_yticklabels(['25', '50', '75', '100'], fontsize=9, color=TEXT_DIM)
    ax.spines['polar'].set_color(BORDER)
    ax.grid(color=BORDER, alpha=0.4)

    ax.legend(loc='upper right', bbox_to_anchor=(1.25, 1.1),
              framealpha=0.3, edgecolor=BORDER, facecolor=SURFACE,
              fontsize=12)
    ax.set_title('The Three Seed Personalities',
                 fontsize=16, fontweight='bold', pad=25, color=TEXT)

    save(fig, '04_three_seeds.png')


# ═══════════════════════════════════════════════════════════════════════════════
# 5. 217-AGENT TRAIT DISTRIBUTIONS (Box/Violin plot)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_trait_distributions():
    lib = json.load(open('library/genome_library.json'))
    agents = lib['agents']

    traits = ['boldness', 'precision', 'intensity', 'creativity',
              'adaptability', 'wit', 'depth', 'warmth']
    labels = ['Boldness', 'Precision', 'Intensity', 'Creativity',
              'Adaptability', 'Wit', 'Depth', 'Warmth']
    colors = [ACCENT, COGNITIVE, COMMUNICATIVE, ACCENT,
              COGNITIVE, COMMUNICATIVE, REGULATORY, SOCIAL]

    data = [[a['phenotype'][t] for a in agents] for t in traits]

    fig, ax = plt.subplots(figsize=(12, 6))

    parts = ax.violinplot(data, positions=range(len(traits)), showmeans=True,
                          showmedians=True, showextrema=False)

    for i, pc in enumerate(parts['bodies']):
        pc.set_facecolor(colors[i])
        pc.set_alpha(0.3)
        pc.set_edgecolor(colors[i])

    parts['cmeans'].set_color(TEXT)
    parts['cmeans'].set_linewidth(1.5)
    parts['cmedians'].set_color(ACCENT)
    parts['cmedians'].set_linewidth(2)

    # Add scatter for individual points
    for i, d in enumerate(data):
        jitter = np.random.normal(0, 0.08, len(d))
        ax.scatter([i + j for j in jitter], d, color=colors[i],
                   alpha=0.15, s=12, edgecolors='none')

    # Mean labels
    for i, d in enumerate(data):
        mean = np.mean(d)
        ax.text(i, 103, f'{mean:.0f}', ha='center', fontsize=10,
                fontweight='bold', color=colors[i])

    ax.set_xticks(range(len(traits)))
    ax.set_xticklabels(labels, fontsize=12)
    ax.set_ylim(-5, 112)
    ax.set_ylabel('Score (0-100)', fontsize=12, labelpad=10)
    ax.grid(True, axis='y', linestyle='--', alpha=0.2)
    ax.axhline(y=50, color=TEXT_DIM, linestyle=':', alpha=0.3)
    ax.set_title('Trait Distributions Across 217 Personalities',
                 fontsize=16, fontweight='bold', pad=15, color=TEXT)

    # Annotation
    ax.annotate('Boldness skews\nhigh (mean 70)\n= designer bias',
                xy=(0, 70), xytext=(-0.3, 90),
                fontsize=9, color=ACCENT, fontstyle='italic', alpha=0.8,
                arrowprops=dict(arrowstyle='->', color=ACCENT, alpha=0.4))

    save(fig, '05_trait_distributions.png')


# ═══════════════════════════════════════════════════════════════════════════════
# 6. CATEGORY FINGERPRINTS (Heatmap)
# ═══════════════════════════════════════════════════════════════════════════════

def chart_category_fingerprints():
    lib = json.load(open('library/genome_library.json'))
    agents = lib['agents']

    traits = ['creativity', 'warmth', 'precision', 'wit',
              'depth', 'boldness', 'adaptability', 'intensity']
    trait_labels = ['Creativity', 'Warmth', 'Precision', 'Wit',
                    'Depth', 'Boldness', 'Adaptability', 'Intensity']

    # Group by category
    categories = {}
    for a in agents:
        categories.setdefault(a['category'], []).append(a)

    # Filter to categories with 4+ agents
    cats = sorted([c for c in categories if len(categories[c]) >= 4])
    cat_labels = [c.replace('-', ' ').title() for c in cats]

    # Build matrix
    matrix = []
    for cat in cats:
        row = []
        for t in traits:
            vals = [a['phenotype'][t] for a in categories[cat]]
            row.append(np.mean(vals))
        matrix.append(row)

    matrix = np.array(matrix)

    fig, ax = plt.subplots(figsize=(12, 8))

    im = ax.imshow(matrix, cmap='RdYlGn', aspect='auto', vmin=20, vmax=90)

    ax.set_xticks(range(len(traits)))
    ax.set_xticklabels(trait_labels, fontsize=11, rotation=30, ha='right')
    ax.set_yticks(range(len(cats)))
    ax.set_yticklabels(cat_labels, fontsize=11)

    # Add value text
    for i in range(len(cats)):
        for j in range(len(traits)):
            val = matrix[i, j]
            color = BG if val > 60 else TEXT
            ax.text(j, i, f'{val:.0f}', ha='center', va='center',
                    fontsize=9, fontweight='bold', color=color)

    cbar = plt.colorbar(im, ax=ax, shrink=0.8, pad=0.02)
    cbar.set_label('Average Score', color=TEXT_MID, fontsize=11)
    cbar.ax.yaxis.set_tick_params(color=TEXT_DIM)
    plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color=TEXT_DIM)

    ax.set_title('Category Trait Fingerprints — 217 Agents',
                 fontsize=16, fontweight='bold', pad=15, color=TEXT)

    save(fig, '06_category_heatmap.png')


# ═══════════════════════════════════════════════════════════════════════════════
# 7. GEN1_02 vs SHAKESPEARE COMPARISON
# ═══════════════════════════════════════════════════════════════════════════════

def chart_gen102_vs_shakespeare():
    traits = ['Creativity', 'Boldness', 'Warmth', 'Wit',
              'Depth', 'Adaptability', 'Intensity', 'Precision']
    gen102 = [89, 85, 81, 76, 71, 68, 61, 36]
    shakespeare = [91, 88, 79, 92, 70, 76, 62, 28]

    n = len(traits)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    ax.set_facecolor(SURFACE)
    fig.patch.set_facecolor(BG)

    gen102_v = gen102 + gen102[:1]
    shak_v = shakespeare + shakespeare[:1]

    ax.plot(angles, gen102_v, color=ACCENT, linewidth=2.5, label='Gen1_02 (bred)')
    ax.fill(angles, gen102_v, color=ACCENT, alpha=0.2)
    ax.plot(angles, shak_v, color=COMMUNICATIVE, linewidth=2.5,
            linestyle='--', label='Shakespeare (encoded)')
    ax.fill(angles, shak_v, color=COMMUNICATIVE, alpha=0.15)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(traits, fontsize=11, color=TEXT_MID)
    ax.set_ylim(0, 100)
    ax.set_yticks([25, 50, 75, 100])
    ax.set_yticklabels(['25', '50', '75', '100'], fontsize=9, color=TEXT_DIM)
    ax.spines['polar'].set_color(BORDER)
    ax.grid(color=BORDER, alpha=0.4)

    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1),
              framealpha=0.3, edgecolor=BORDER, facecolor=SURFACE, fontsize=12)
    ax.set_title('Gen1_02 vs Shakespeare\nTrait Difference: 5.1 points',
                 fontsize=16, fontweight='bold', pad=25, color=TEXT)

    save(fig, '07_gen102_vs_shakespeare.png')


# ═══════════════════════════════════════════════════════════════════════════════
# 8. EXPRESSION PIPELINE DIAGRAM
# ═══════════════════════════════════════════════════════════════════════════════

def chart_pipeline():
    fig, ax = plt.subplots(figsize=(14, 3))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 3)
    ax.axis('off')

    steps = [
        ('DNA', '27 genes\n2 alleles each', ACCENT, 1),
        ('Resolve\nDominance', 'weighted\nblending', COGNITIVE, 3.4),
        ('Regulatory\nGenes', 'amplify or\ndampen', REGULATORY, 5.8),
        ('Epistasis', '12 non-linear\ninteractions', COMMUNICATIVE, 8.2),
        ('8 Emergent\nTraits', 'creativity, warmth\nboldness...', ACCENT, 10.6),
        ('System\nPrompt', 'natural language\npersonality', SOCIAL, 13),
    ]

    for name, desc, color, x in steps:
        # Box
        rect = plt.Rectangle((x - 0.9, 0.5), 1.8, 2, linewidth=2,
                              edgecolor=color, facecolor=SURFACE,
                              alpha=0.9, zorder=3)
        ax.add_patch(rect)
        ax.text(x, 1.85, name, ha='center', va='center', fontsize=11,
                fontweight='bold', color=color, zorder=4)
        ax.text(x, 1.05, desc, ha='center', va='center', fontsize=8,
                color=TEXT_DIM, zorder=4)

    # Arrows
    for i in range(len(steps) - 1):
        x1 = steps[i][3] + 0.9
        x2 = steps[i+1][3] - 0.9
        ax.annotate('', xy=(x2, 1.5), xytext=(x1, 1.5),
                    arrowprops=dict(arrowstyle='->', color=TEXT_DIM,
                                    lw=2, alpha=0.6))

    ax.set_title('The Expression Pipeline: From DNA to Personality',
                 fontsize=14, fontweight='bold', pad=10, color=TEXT)

    save(fig, '08_pipeline.png')


# ═══════════════════════════════════════════════════════════════════════════════
# RUN ALL
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    print("Generating Medium post charts...")
    chart_fitness()
    chart_diversity()
    chart_winner()
    chart_seeds()
    chart_trait_distributions()
    chart_category_fingerprints()
    chart_gen102_vs_shakespeare()
    chart_pipeline()
    print(f"\nDone! {len(os.listdir(OUT))} images in {OUT}/")
