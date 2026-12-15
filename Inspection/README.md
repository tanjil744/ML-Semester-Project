# Inspection

This module reads object detections from the model, filters and counts each item, and checks whether the package contents match the expected packing list.

## Files

| File | Description |
|------|-------------|
| `inspector.py` | Main inspection logic, YOLO/label adapters, and batch evaluation |
| `packing_list.json` | Expected required items in one package |
| `test_inspector.py` | Unit tests |
| `demo.py` | Example outputs using simulated detections |

## Dataset & Packing List Alignment

The trained YOLO model (`model_training/data.yaml`) detects four classes:
`eraser`, `pencil`, `pencil sharpener`, and `ruler`.

The required kit in `packing_list.json` is:

```json
{
  "pencil": 2,
  "eraser": 1,
  "ruler": 1
}
```

- **`pencil sharpener`** is treated as an allowed **optional item** by default (`DEFAULT_OPTIONAL_ITEMS`), matching the project specification (`README.md`, `model_training/README.md`, and `model_training/predict.py`). Detected sharpeners are recorded under `optional_items_detected` without failing a valid kit. Pass `optional_items=()` to `inspect_package()` for strict mode.
- **Per-class confidence & NMS:** `confidence_threshold` accepts either a scalar `float` (default `0.50`) or a `dict` mapping class names to thresholds (with optional `"default"` fallback). Passing `iou_threshold` suppresses overlapping duplicate boxes.

## Integration Helpers

- `detections_from_yolo(result, class_names=None)` — converts an Ultralytics `Results` object into the standard `list[dict]` format expected by `inspect_package()` (with zero third-party imports inside `Inspection`).
- `counts_from_yolo_label(label_path, class_names=None)` — parses a YOLO `.txt` label file into ground-truth class counts.
- `evaluate_inspections(records, ...)` — computes package-completeness `inspection_accuracy` and confusion counts (`true_positive_complete`, `true_negative_incomplete`, `false_positive_complete`, `false_negative_incomplete`) for `results/final_evaluation.csv`.

## How to run

Run the demo:
```bash
python Inspection/demo.py
```

Run the tests:
```bash
python Inspection/test_inspector.py
```

## Output example

```
Correct package: all required items are present.
Incorrect package: 1 pencil missing.
Incorrect package: 1 extra ruler.
```
