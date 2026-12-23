"""Compare extracted products with the hand-made ground truth and print a score."""
import json
from pathlib import Path

FIELDS = ["name", "size_mm", "finishes"]


def field_matches(predicted, truth, field):
    """True if one field of a predicted entry equals the same field in the truth."""
    if field == "finishes":
        # Order doesn't matter for finishes: ["MATT", "POLISH"] equals ["POLISH", "MATT"].
        return sorted(predicted.get(field) or []) == sorted(truth[field])
    return predicted.get(field) == truth[field]


def count_matches(predicted, truth):
    return sum(field_matches(predicted, truth, field) for field in FIELDS)


def evaluate(predicted_entries, truth_entries):
    """Pair each truth entry with its closest predicted entry and count correct fields."""
    unused = list(predicted_entries)
    results = []

    for truth in truth_entries:
        best = max(unused, key=lambda p: count_matches(p, truth), default=None)
        if best is not None:
            unused.remove(best)
        hits = {field: best is not None and field_matches(best, truth, field) for field in FIELDS}
        results.append((truth, hits))

    correct = sum(sum(hits.values()) for _, hits in results)
    total = len(truth_entries) * len(FIELDS)
    return correct, total, results, unused


def print_report(correct, total, results, extra):
    for truth, hits in results:
        marks = "  ".join(f"{field}:{'OK' if ok else 'X'}" for field, ok in hits.items())
        print(f"{truth['name']:<25} {truth['size_mm']:<10} {marks}")
    if extra:
        print(f"\nExtra entries not in the ground truth: {len(extra)}")
        for entry in extra:
            print("  ", entry.get("name"))
    print(f"\nField accuracy: {correct}/{total} = {correct / total:.0%}")


def run_all(parser_name):
    """Score one parser on every ground-truth file and return (correct, total)."""
    from .pdf_reader import page_to_image, ocr_image
    from . import rule_parser, layout_parser

    all_correct = all_total = 0
    for truth_file in sorted(Path("ground_truth").glob("*.json")):
        # "catalogue_3_p10.json" -> pdf "samples/catalogue_3.pdf", page 10
        catalogue, page_part = truth_file.stem.rsplit("_p", 1)
        pdf, page = f"samples/{catalogue}.pdf", int(page_part)
        truth = json.loads(truth_file.read_text())

        image = page_to_image(pdf, page)
        text = ocr_image(image)
        if parser_name == "rule":
            predicted = rule_parser.parse_page(text, page)
        else:
            predicted = layout_parser.parse_page(pdf, page, image, text)

        print(f"--- {truth_file.name} ---")
        correct, total, results, extra = evaluate(predicted, truth)
        print_report(correct, total, results, extra)
        all_correct += correct
        all_total += total
    return all_correct, all_total


if __name__ == "__main__":
    summary = {}
    for name in ["rule", "layout"]:
        print(f"\n========== {name} parser ==========")
        summary[name] = run_all(name)

    print("\n========== SUMMARY ==========")
    for name, (correct, total) in summary.items():
        print(f"{name:<8} {correct}/{total} = {correct / total:.0%}")