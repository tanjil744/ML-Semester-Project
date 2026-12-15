import sys
import os

# Allow running from the project root as  python Inspection/demo.py
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from Inspection.inspector import evaluate_inspections, inspect_package


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def make_detection(class_name, confidence=0.92, x1=10, y1=10, x2=120, y2=200):
    """Build a minimal but valid detection dict."""
    return {
        "class_name": class_name,
        "confidence": confidence,
        "bbox": [x1, y1, x2, y2],
    }


def print_report(title, result):
    """Pretty-print one inspection result."""
    exp = result["expected_counts"]
    det = result["detected_counts"]
    opt = result["optional_items_detected"]
    unx = result["unexpected_items"]
    skp = result["skipped_low_confidence"]
    sup = result["suppressed_duplicates"]

    width = max(
        60,
        len(f"  Scenario : {title}  "),
        len(f"  OK  {result['message']}  ") + 2,
    )
    bar = "─" * width

    def _box_line(text):
        print(f"│{text:<{width}}│")

    print(f"\n┌{bar}┐")
    _box_line(f"  Scenario : {title}")
    print(f"├{bar}┤")

    all_items = sorted(set(list(exp) + list(det) + list(opt) + list(unx)))
    _box_line(f"  {'Item':<20} {'Expected':>8}  {'Detected':>8}")
    _box_line(f"  {'----':<20} {'--------':>8}  {'--------':>8}")
    for item in all_items:
        e = exp.get(item, "opt" if item in opt else "—")
        if item in det:
            d = det[item]
        elif item in opt:
            d = opt[item]
        else:
            d = unx.get(item, 0)

        if item in opt:
            marker = "  ○"
        elif item in unx:
            marker = "  ?"
        else:
            marker = "  ✓" if e == d else "  ✗"
        _box_line(f"  {item:<20} {str(e):>8}  {str(d):>8} {marker}")

    if skp:
        _box_line(f"  (skipped {skp} low-confidence detection(s))")
    if sup:
        _box_line(f"  (suppressed {sup} overlapping duplicate box(es))")

    print(f"├{bar}┤")
    status_icon = "✅" if result["is_correct"] else "❌"
    _box_line(f"  {status_icon}  {result['message']}")
    print(f"└{bar}┘")


# ---------------------------------------------------------------------------
# Scenarios
# ---------------------------------------------------------------------------

SCENARIOS = [
    (
        "Scenario 1 — Correct package",
        [
            make_detection("pencil"),
            make_detection("pencil"),
            make_detection("eraser"),
            make_detection("ruler"),
        ],
        {},
    ),
    (
        "Scenario 2 — One pencil missing",
        [
            make_detection("pencil"),        # only one
            make_detection("eraser"),
            make_detection("ruler"),
        ],
        {},
    ),
    (
        "Scenario 3 — Extra ruler added",
        [
            make_detection("pencil"),
            make_detection("pencil"),
            make_detection("eraser"),
            make_detection("ruler"),
            make_detection("ruler"),         # extra ruler
        ],
        {},
    ),
    (
        "Scenario 4 — Mixed: pencil missing + extra eraser",
        [
            make_detection("pencil"),        # one pencil instead of two
            make_detection("eraser"),
            make_detection("eraser"),        # extra eraser
            make_detection("ruler"),
        ],
        {},
    ),
    (
        "Scenario 5 — Unexpected item (scissors) in package",
        [
            make_detection("pencil"),
            make_detection("pencil"),
            make_detection("eraser"),
            make_detection("ruler"),
            make_detection("scissors"),      # not in packing list or optional
        ],
        {},
    ),
    (
        "Scenario 6 — Low-confidence detections filtered out",
        [
            make_detection("pencil", confidence=0.90),
            make_detection("pencil", confidence=0.30),   # below 0.50 → skipped
            make_detection("eraser", confidence=0.85),
            make_detection("ruler",  confidence=0.20),   # below 0.50 → skipped
        ],
        {},
    ),
    (
        "Scenario 7 — Empty package (nothing detected)",
        [],
        {},
    ),
    (
        "Scenario 8 — Optional pencil sharpener present (still valid)",
        [
            make_detection("pencil"),
            make_detection("pencil"),
            make_detection("eraser"),
            make_detection("ruler"),
            make_detection("pencil sharpener", confidence=0.88),
        ],
        {},
    ),
    (
        "Scenario 9 — Overlapping box NMS + per-class threshold",
        [
            make_detection("pencil", confidence=0.91, x1=10, y1=10, x2=40, y2=200),
            make_detection("pencil", confidence=0.90, x1=50, y1=10, x2=80, y2=200),
            make_detection("eraser", confidence=0.38, x1=100, y1=100, x2=150, y2=140),
            # Overlapping lower-confidence duplicate on the same eraser box
            make_detection("eraser", confidence=0.35, x1=102, y1=102, x2=148, y2=138),
            make_detection("ruler", confidence=0.89, x1=200, y1=10, x2=240, y2=260),
        ],
        {
            "confidence_threshold": {"eraser": 0.30, "default": 0.50},
            "iou_threshold": 0.50,
        },
    ),
]


def main():
    print("\n" + "=" * 62)
    print("  PACKING INSPECTION — EXAMPLE OUTPUTS  (Part 3 Demo)")
    print("=" * 62)

    for title, detections, kwargs in SCENARIOS:
        result = inspect_package(detections, **kwargs)
        print_report(title, result)

    eval_summary = evaluate_inspections([
        {
            "detections": SCENARIOS[0][1],
            "ground_truth_counts": {"pencil": 2, "eraser": 1, "ruler": 1},
        },
        {
            "detections": SCENARIOS[1][1],
            "ground_truth_counts": {"pencil": 2, "eraser": 1, "ruler": 1},
        },
        {
            "detections": SCENARIOS[7][1],
            "ground_truth_counts": {
                "pencil": 2, "eraser": 1, "ruler": 1, "pencil sharpener": 1
            },
        },
    ])
    print(
        f"\nSample batch inspection accuracy: "
        f"{eval_summary['correct_predictions']}/{eval_summary['total_packages']} "
        f"({eval_summary['inspection_accuracy']:.1%})"
    )
    print("Demo complete.\n")


if __name__ == "__main__":
    main()
