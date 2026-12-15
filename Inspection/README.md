
# Inspection (Part 3)

This module checks whether the items detected by the YOLO
model match the expected packing list. It identifies missing,
extra and unexpected items in a package.

## Files

| File | Description |
| --- | --- |
| inspector.py | Main inspection logic and evaluation |
| packing_list.json | Required items and quantities |
| demo.py | Example inspection scenarios |
| test_inspector.py | Unit tests |
| __init__.py | Imports for the inspection module |

## Packing List

A correct package should contain:

- 2 pencils
- 1 eraser
- 1 ruler

The dataset also includes pencil sharpener. It is treated
as an optional item by default.

## How It Works

1. Receive detections from the YOLO model.
2. Check the detection format.
3. Filter out low-confidence detections.
4. Remove overlapping boxes if NMS is enabled.
5. Count the detected items.
6. Compare the counts with the packing list.
7. Return the package status and any errors.

The default confidence threshold is 0.50.
Different thresholds can also be used for each class.

NMS compares boxes across classes and may suppress
different objects if their boxes overlap too much.

## Helper Functions

- `inspect_package()` checks whether a package is correct.
- `detections_from_yolo()` converts YOLO predictions into
  the format used by the inspection module.
- `counts_from_yolo_label()` reads item counts from
  dataset label files.
- `evaluate_inspections()` calculates inspection accuracy
  and confusion matrix counts for multiple packages.

The exact count metric compares required items only.
The evaluation function returns results as a dictionary.

## How to Run

Run the demo from the project root:

```bash
python3 -m Inspection.demo
```

Run the unit tests:

```bash
python3 -m unittest Inspection.test_inspector -v
```

The demo uses simulated detections.

## Example Results

- Correct package: all required items are present.
- Incorrect package: 1 pencil missing.
- Incorrect package: 1 extra ruler.
