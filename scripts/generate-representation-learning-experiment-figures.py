#!/usr/bin/env python3
"""Render reproducible SVGs ONLY from saved chapter execution records."""
import argparse
import io
import json
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "scripts/data/representation-learning"
OUT = ROOT / "docs/public/representation-learning/figures"
plt.rcParams.update({"svg.fonttype": "path", "svg.hashsalt": "representation-learning",
                     "font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 12,
                     "axes.labelcolor": "#334155", "text.color": "#0f172a",
                     "axes.edgecolor": "#94a3b8", "figure.facecolor": "#f8fafc",
                     "axes.facecolor": "#f8fafc", "savefig.facecolor": "#f8fafc"})
BLUE, TEAL, ORANGE = "#2563eb", "#0f766e", "#b45309"


def read(slug):
    return json.loads((DATA / f"{slug}.json").read_text())


def scatter(ax, points, labels, title):
    points, labels = np.asarray(points), np.asarray(labels)
    for label, color in ((0, BLUE), (1, ORANGE)):
        p = points[labels == label]
        ax.scatter(p[:, 0], p[:, 1], s=14, alpha=.7, color=color, label=f"class {label}")
    ax.set_title(title)
    ax.set_xlabel("coordinate 1")
    ax.set_ylabel("coordinate 2")
    ax.grid(alpha=.15)


def range_bars(ax, groups, labels, colors, ylabel):
    means, lower, upper = [], [], []
    for values in groups:
        avg = np.mean(values)
        means.append(avg)
        lower.append(max(0., avg - min(values)))
        upper.append(max(0., max(values) - avg))
    ax.bar(labels, means, yerr=[lower, upper], capsize=5, color=colors, width=.55)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=.18)


def representations():
    data = read("what-is-a-representation")
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.5), layout="constrained")
    for ax, kind, title in zip(axes, ("raw", "engineered", "learned"),
                               ("Raw coordinates", "Known product feature", "Supervised encoder, seed 11")):
        scatter(ax, data[kind], data["labels"], title)
    return fig


def geometry():
    data = read("geometry-and-similarity")
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.5), layout="constrained")
    for ax, key, title in zip(axes, ("dot", "distance", "cosine"),
                             ("Dot product (larger first)", "Euclidean (smaller first)", "Cosine (larger first)")):
        ax.bar(data["names"], data[key], color=[BLUE, ORANGE, TEAL], width=.55)
        ax.set_title(title)
        ax.set_xlabel("candidate")
        ax.grid(axis="y", alpha=.18)
    return fig


def pca():
    data = read("low-dimensional-structure")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    example = data["example"]
    scatter(axes[0], example["x"], example["y"], "Training PCA directions; held-out points")
    mean, components = np.array(example["mean"]), np.array(example["axes"])
    for i, color in ((0, TEAL), (1, ORANGE)):
        d = components[i] * (7 if i == 0 else 2)
        axes[0].plot([mean[0] - d[0], mean[0] + d[0]], [mean[1] - d[1], mean[1] + d[1]],
                     c=color, lw=2, label=f"PC {i+1}")
    axes[0].set_aspect("equal", adjustable="datalim")
    axes[0].legend(fontsize=8)
    range_bars(axes[1], [[100 * r[f"pca{k}_accuracy"] for r in data["rows"]] for k in (1, 2)],
               ["PCA, k=1", "PCA, k=2"], [BLUE, TEAL], "Held-out probe accuracy (%)")
    axes[1].set_ylim(0, 105)
    axes[1].set_title("Mean and min/max over 3 data seeds")
    return fig


def evaluation():
    data = read("evaluating-representations")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    for ax, metric, title in zip(axes, ("id_test", "shift_test"),
                                ("Same-distribution test", "Shortcut correlation reversed")):
        range_bars(ax, [[100 * r[metric] for r in rs] for rs in data["rows"].values()],
                   list(data["rows"]), [BLUE, ORANGE, TEAL], "Linear probe accuracy (%)")
        ax.set_ylim(0, 105)
        ax.set_title(title)
    return fig


def autoencoders():
    data = read("autoencoders")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    for kind, color in (("ae1", BLUE), ("ae2", TEAL)):
        for i, row in enumerate(data["rows"][kind]):
            axes[0].plot([h["step"] for h in row["history"]],
                         [h["validation_mse"] for h in row["history"]], color=color,
                         alpha=.65, label=kind if i == 0 else None)
    axes[0].set(title="Validation reconstruction (all 3 seeds)", xlabel="updates", ylabel="Elementwise MSE")
    axes[0].set_yscale("log")
    axes[0].legend()
    groups = [[100 * r["test_accuracy"] for r in rs] for rs in data["rows"].values()]
    groups += [[100 * r["test_accuracy"]] for r in data["pca"].values()]
    range_bars(axes[1], groups, ["AE k=1", "AE k=2", "PCA k=1", "PCA k=2"],
               [BLUE, TEAL, "#64748b", ORANGE], "Held-out probe accuracy (%)")
    axes[1].tick_params(axis="x", labelrotation=20)
    axes[1].set_ylim(0, 105)
    axes[1].set_title("AE: mean/range; PCA: one deterministic fit")
    return fig


def method_experiment(slug, key="panels"):
    """Render the exact plot specification saved by the standalone experiment."""
    panels = read(slug)[key]
    columns = min(2,len(panels))
    rows = (len(panels)+columns-1)//columns
    fig, axes = plt.subplots(rows, columns, figsize=(6.4*columns,4.0*rows),
                             squeeze=False, layout="constrained")
    for ax,panel in zip(axes.flat,panels):
        if panel.get('kind') == 'heatmap':
            image=np.asarray(panel['z'])
            extent=None
            if panel.get('x') is not None and panel.get('y') is not None:
                # Numeric spectra use physical units, categorical matrices retain labels.
                if all(isinstance(x,(int,float)) for x in panel['x']+panel['y']):
                    xs,ys=panel['x'],panel['y']
                    dx=(xs[1]-xs[0])/2 if len(xs)>1 else .5
                    dy=(ys[1]-ys[0])/2 if len(ys)>1 else .5
                    extent=(xs[0]-dx,xs[-1]+dx,ys[0]-dy,ys[-1]+dy)
                else:
                    ax.set_xticks(range(len(panel['x'])),panel['x'],rotation=45,ha='right',fontsize=8)
                    ax.set_yticks(range(len(panel['y'])),panel['y'],fontsize=8)
            im=ax.imshow(image,aspect='auto',cmap='viridis',origin='upper' if panel.get('image') else 'lower',extent=extent,vmin=panel.get('vmin'),vmax=panel.get('vmax'))
            fig.colorbar(im,ax=ax,shrink=.75,pad=.02)
        elif panel.get('kind') == 'scatter':
            xy,labels=np.asarray(panel['points']),np.asarray(panel['labels'])
            for edge in panel.get('edges',[]):
                points=xy[edge];ax.plot(points[:,0],points[:,1],color='#cbd5e1',linewidth=.7,zorder=1)
            for k in sorted(set(labels.tolist())):
                points=xy[labels==k]
                ax.scatter(points[:,0],points[:,1],label=f'class {k}',s=12,alpha=.65,
                           color=plt.get_cmap('tab10')(int(k)%10),zorder=2)
            ax.legend(fontsize=7,ncol=2,loc='best')
            ax.grid(alpha=.15)
        elif 'groups' in panel:
            colors=[BLUE,TEAL,ORANGE,'#64748b','#7c3aed','#be185d']
            range_bars(ax,panel['groups'],panel['labels'],colors[:len(panel['groups'])],panel['ylabel'])
            ax.tick_params(axis='x',labelrotation=20)
            if 'accuracy' in panel['ylabel'].lower() or 'top-1' in panel['ylabel'].lower() or 'match' in panel['ylabel'].lower():
                ax.set_ylim(0,1.05)
            ax.grid(axis='y',alpha=.18)
        else:
            for trace in panel['traces']:
                ax.plot(trace['x'],trace['y'],label=trace['name'],linewidth=1.2,alpha=.85)
            ax.legend(fontsize=8)
            ax.grid(alpha=.15)
        ax.set_title(textwrap.fill(panel['title'],width=53),fontsize=11)
        ax.set_ylabel(panel.get('ylabel',''))
        ax.set_xlabel(panel.get('xlabel',''))
        if 'yscale' in panel:ax.set_yscale(panel['yscale'])
    for ax in list(axes.flat)[len(panels):]:ax.axis('off')
    return fig


def market_timeline():
    """Draw the actual first window support saved by the chapter experiment."""
    example = read("market-data-and-targets")["example"]
    start, decision, target = example["input_start"], example["t"], example["target"]
    fig, ax = plt.subplots(figsize=(10, 2.5), layout="constrained")
    ax.plot([start, target], [0, 0], color="#94a3b8", linewidth=2)
    ax.plot([start, decision], [0, 0], color=TEAL, linewidth=10, solid_capstyle="butt")
    ax.plot([decision, target], [0, 0], color=ORANGE, linewidth=2, linestyle="--")
    for x, label, color in ((start, "input begins", TEAL), (decision, "decision after receipt", BLUE),
                             (target, "future label only", ORANGE)):
        ax.scatter([x], [0], s=70, color=color, zorder=3)
        ax.text(x, .18, label, ha="center", fontsize=11, color=color)
    ax.set_xticks([start, decision, target], [f"row {start}", f"row {decision}", f"row {target}"])
    ax.set(ylim=(-.4, .65), yticks=[], xlabel="Snapshot row within the synthetic session",
           title="Observed input ends before the future target")
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.margins(x=.14)
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    figures = {"what-is-a-representation": representations, "geometry-and-similarity": geometry,
               "low-dimensional-structure": pca, "evaluating-representations": evaluation,
               "autoencoders": autoencoders, "market-data-timeline": market_timeline}
    for slug in ("denoising-representations", "masked-modeling", "predictive-learning",
                 "contrastive-learning", "noncontrastive-learning", "compression-and-coding",
                 "unrolled-white-box-models", "token-embeddings", "contextual-representations",
                 "sentence-embeddings", "domain-adaptation", "semantic-retrieval",
                 "market-data-and-targets", "order-book-features",
                 "sequence-representations", "temporal-generalization",
                 "visual-representations", "tabular-representations", "graph-representations",
                 "audio-representations", "multimodal-representations", "state-and-dynamics",
                 "reproducible-experiments", "performance-and-cost", "representation-systems",
                 "frontier-research"):
        figures[slug] = lambda slug=slug: method_experiment(slug)
    for path in sorted(DATA.glob('*.json')):
        if 'views' in json.loads(path.read_text()):
            figures[path.stem + '-before-after'] = lambda slug=path.stem: method_experiment(slug,'views')
    OUT.mkdir(parents=True, exist_ok=True)
    for slug, draw in figures.items():
        fig = draw()
        buffer = io.StringIO()
        fig.savefig(buffer, format="svg", metadata={"Date": None, "Creator": "Representation learning chapter experiments"})
        plt.close(fig)
        svg = "\n".join(line.rstrip() for line in buffer.getvalue().splitlines()) + "\n"
        target = OUT / (f"{slug}.svg" if slug == "market-data-timeline" or slug.endswith('-before-after') else f"{slug}-experiment.svg")
        if args.check:
            if not target.is_file() or target.read_text() != svg:
                raise ValueError(f"Stale figure: {slug}")
        else:
            target.write_text(svg)
        print(f"{'Checked' if args.check else 'Generated'} {target.name}")


if __name__ == "__main__":
    main()
