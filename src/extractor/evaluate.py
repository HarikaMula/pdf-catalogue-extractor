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


if __name__ == "__main__":
    from .pdf_reader import page_to_image, ocr_image
    from . import rule_parser, layout_parser

    pdf, page = "samples/catalogue_3.pdf", 10
    truth = json.loads(Path("ground_truth/catalogue_3_p10.json").read_text())
    image = page_to_image(pdf, page)
    text = ocr_image(image)

    print("=== Rule-based parser ===")
    print_report(*evaluate(rule_parser.parse_page(text, page), truth))

    print("\n=== Layout-aware parser ===")
    print_report(*evaluate(layout_parser.parse_page(pdf, page, image, text), truth))