"""python -m invoice_ai            compare the approaches
python -m invoice_ai --demo     show one accepted and one reviewed invoice"""
import argparse
import json
from pathlib import Path

from .extract import FIELDS, flexible_extractor, template_extractor
from .pipeline import process
from .synthetic import make_dataset


def evaluate(dataset, extractor, use_checks):
    right = accepted = wrong_accepted = 0
    for text, truth in dataset:
        result = process(text, extractor)
        right += sum(result["fields"][f] == truth[f] for f in FIELDS)
        # without checks, an invoice is accepted whenever every field was read
        ok = result["route"] == "accept" if use_checks else None not in result["fields"].values()
        accepted += ok
        wrong_accepted += ok and result["fields"] != truth
    n = len(dataset)
    return {"field_accuracy": right / (n * len(FIELDS)), "automatic": accepted / n,
            "wrong_accepted": wrong_accepted}


SETUPS = (("Fixed template", template_extractor, False),
          ("Flexible extraction", flexible_extractor, False),
          ("Flexible extraction + checks", flexible_extractor, True))


def draw(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3), sharey=True)
    for ax, key, scale, unit, title in (
            (axes[0], "automatic", 100, "%", "Processed without a person"),
            (axes[1], "wrong_accepted", 1, "", "Invoices accepted with an error")):
        for y, (name, r) in enumerate(rows):
            ax.barh(y, r[key] * scale, height=0.5, color="#257de0" if y == 2 else "#9aa5b1")
            ax.text(r[key] * scale, y, f"  {r[key] * scale:.0f}{unit}", va="center", color="#191919")
        ax.set_title(title, loc="left", fontsize=11, color="#666666")
        ax.set_yticks(range(3), [r[0] for r in rows])
        ax.set_xticks([])
        ax.margins(x=0.2)
        ax.set_xlim(left=0)
        ax.tick_params(length=0)
        ax.spines[["top", "right", "bottom"]].set_visible(False)
    axes[0].invert_yaxis()
    fig.suptitle("Checks trade some automation for far fewer hidden errors", x=0.01, ha="left", fontsize=13)
    fig.tight_layout()
    fig.savefig(path, dpi=150)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--chart", action="store_true", help="redraw docs/comparison.png")
    args = parser.parse_args()
    data = make_dataset()
    if args.demo:
        for route in ("accept", "review"):
            text = next(t for t, _ in data if process(t)["route"] == route)
            print(text, json.dumps(process(text), indent=2), sep="\n\n", end="\n\n")
    else:
        rows = [(name, evaluate(data, ex, checks)) for name, ex, checks in SETUPS]
        print("| Approach | Field accuracy | Processed automatically | Accepted with an error |")
        print("| --- | --- | --- | --- |")
        for name, r in rows:
            print(f"| {name} | {r['field_accuracy']:.1%} | {r['automatic']:.1%} | {r['wrong_accepted']} of {len(data)} |")
        if args.chart:
            draw(rows, Path(__file__).resolve().parent.parent / "docs" / "comparison.png")
