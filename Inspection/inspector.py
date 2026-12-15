"""
inspector.py — Rule-based stationery package inspection logic
=============================================================
Compares object-detection outputs against the expected packing list
(``packing_list.json``) and produces a structured pass/fail report.

Aligned with the 4-class stationery dataset (``model_training/data.yaml``):
    0: eraser
    1: pencil
    2: pencil sharpener  (detected, optional — not required in current kit)
    3: ruler

Public API
----------
- ``load_packing_list(filepath=None)``
- ``inspect_package(detections, confidence_threshold=0.50, ...)``
- ``detections_from_yolo(result, class_names=None)``
- ``counts_from_yolo_label(label_path, class_names=None)``
- ``evaluate_inspections(records, ...)``

Report dictionary fields returned by ``inspect_package``
--------------------------------------------------------
- ``status`` (str): ``"correct"`` or ``"incorrect"``.
- ``is_correct`` (bool): ``True`` when all required counts match and no
  unexpected items are present.
- ``expected_counts`` (dict[str, int]): Required item quantities.
- ``detected_counts`` (dict[str, int]): Accepted detections per required item.
- ``optional_items_detected`` (dict[str, int]): Accepted detections for
  known optional items (e.g. ``"pencil sharpener"``).
- ``unexpected_items`` (dict[str, int]): Accepted detections for items that
  are neither required nor optional.
- ``error_messages`` (list[str]): Human-readable discrepancy descriptions.
- ``message`` (str): Single-line summary verdict.
- ``skipped_low_confidence`` (int): Count of detections below threshold.
- ``suppressed_duplicates`` (int): Count of overlapping detections suppressed
  when ``iou_threshold`` is enabled.
- ``accepted_detections`` (list[dict]): Normalized detections that passed
  filtering and were counted.
- ``skipped_detections`` (list[dict]): Normalized detections rejected for
  low confidence.
"""

from collections.abc import Iterable
import json
import math
from pathlib import Path


# ---------------------------------------------------------------------------
# Dataset settings
# ---------------------------------------------------------------------------
_PACKING_LIST_FILE = Path(__file__).with_name("packing_list.json")

# Default confidence threshold — detections below this are ignored
DEFAULT_CONFIDENCE_THRESHOLD = 0.50

# Canonical class mapping matching model_training/data.yaml and predict.py
DEFAULT_CLASS_NAMES = {
    0: "eraser",
    1: "pencil",
    2: "pencil sharpener",
    3: "ruler",
}

# Known dataset classes that are optional / not required in the standard kit
DEFAULT_OPTIONAL_ITEMS = frozenset({"pencil sharpener"})

_INVARIANT_PLURALS = frozenset({"scissors"})


# ---------------------------------------------------------------------------
# Public helper: load and validate packing_list.json
# ---------------------------------------------------------------------------

def load_packing_list(filepath=None):
    """Load the expected item counts from a JSON file.

    Parameters
    ----------
    filepath : str or Path, optional
        Path to a packing list JSON file.  Defaults to the
        ``packing_list.json`` that lives next to this module.

    Returns
    -------
    dict[str, int]
        Mapping of item name → expected count (all values ≥ 0).

    Raises
    ------
    FileNotFoundError
        If the JSON file does not exist.
    ValueError
        If the file content is not a valid packing list.
    """
    path = Path(filepath) if filepath else _PACKING_LIST_FILE

    if not path.is_file():
        raise FileNotFoundError(
            f"Packing list not found: {path}\n"
            "Create a packing_list.json next to inspector.py, e.g.:\n"
            '  {"pencil": 2, "eraser": 1, "ruler": 1}'
        )

    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    if not isinstance(data, dict) or not data:
        raise ValueError(
            "packing_list.json must be a non-empty JSON object, e.g. "
            '{"pencil": 2, "eraser": 1, "ruler": 1}'
        )

    for name, qty in data.items():
        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                f"Item names must be non-empty strings; got: {name!r}"
            )
        if type(qty) is not int or qty < 0:
            # type() used deliberately — bool is a subclass of int
            raise ValueError(
                f"Quantity for '{name}' must be a non-negative integer; "
                f"got: {qty!r}"
            )

    return dict(data)


# ---------------------------------------------------------------------------
# Internal validation and normalization helpers
# ---------------------------------------------------------------------------

def _validate_probability(value, label):
    """Validate that value is a finite number in [0.0, 1.0] (not bool)."""
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
        or not (0.0 <= value <= 1.0)
    ):
        raise ValueError(
            f"{label} must be a finite float in [0, 1]; got: {value!r}"
        )
    return float(value)


def _normalize_thresholds(confidence_threshold):
    """Return (default_threshold, per_class_thresholds) from scalar or dict."""
    if isinstance(confidence_threshold, dict):
        if not confidence_threshold:
            raise ValueError(
                "'confidence_threshold' dict must not be empty."
            )
        default_thresh = DEFAULT_CONFIDENCE_THRESHOLD
        per_class = {}
        for raw_name, raw_val in confidence_threshold.items():
            if not isinstance(raw_name, str) or not raw_name.strip():
                raise ValueError(
                    "Class keys in 'confidence_threshold' must be non-empty "
                    f"strings; got: {raw_name!r}"
                )
            key = raw_name.strip().lower()
            val = _validate_probability(
                raw_val, f"'confidence_threshold[{raw_name!r}]'"
            )
            if key == "default":
                default_thresh = val
            else:
                per_class[key] = val
        return default_thresh, per_class

    default_thresh = _validate_probability(
        confidence_threshold, "'confidence_threshold'"
    )
    return default_thresh, {}


def _normalize_optional_items(optional_items):
    """Return a frozenset of lowercase optional item names."""
    if optional_items is None:
        return DEFAULT_OPTIONAL_ITEMS

    if isinstance(optional_items, (str, bytes, dict)) or not isinstance(
        optional_items, Iterable
    ):
        raise ValueError(
            "'optional_items' must be an iterable of item name strings; "
            f"got {type(optional_items).__name__}."
        )

    normalized = set()
    for item in optional_items:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(
                "Every entry in 'optional_items' must be a non-empty string; "
                f"got: {item!r}"
            )
        normalized.add(item.strip().lower())
    return frozenset(normalized)


def _validate_detection(detection):
    """Validate and return a normalized copy of a single detection dict."""
    if not isinstance(detection, dict):
        raise ValueError(
            f"Each detection must be a dict; got {type(detection).__name__}."
        )

    name = detection.get("class_name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(
            "Every detection must have a non-empty string 'class_name'. "
            f"Got: {name!r}"
        )

    conf = _validate_probability(
        detection.get("confidence"), f"'confidence' for '{name}'"
    )

    bbox = detection.get("bbox")
    if (
        not isinstance(bbox, (list, tuple))
        or len(bbox) != 4
        or any(
            not isinstance(v, (int, float))
            or isinstance(v, bool)
            or not math.isfinite(v)
            for v in bbox
        )
        or bbox[2] <= bbox[0]
        or bbox[3] <= bbox[1]
    ):
        raise ValueError(
            f"'bbox' for '{name}' must be finite [x1, y1, x2, y2] with "
            f"x2 > x1 and y2 > y1; got: {bbox!r}"
        )

    return {
        "class_name": name.strip(),
        "confidence": conf,
        "bbox": [float(v) for v in bbox],
    }


def _compute_iou(box_a, box_b):
    """Compute Intersection-over-Union for two [x1, y1, x2, y2] boxes."""
    inter_x1 = max(box_a[0], box_b[0])
    inter_y1 = max(box_a[1], box_b[1])
    inter_x2 = min(box_a[2], box_b[2])
    inter_y2 = min(box_a[3], box_b[3])

    inter_w = max(0.0, inter_x2 - inter_x1)
    inter_h = max(0.0, inter_y2 - inter_y1)
    inter_area = inter_w * inter_h
    if inter_area == 0.0:
        return 0.0

    area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
    area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
    union = area_a + area_b - inter_area
    return inter_area / union if union > 0.0 else 0.0


def _deduplicate_detections(detections, iou_threshold):
    """Suppress overlapping detections greedily by confidence."""
    ranked = sorted(
        enumerate(detections),
        key=lambda pair: pair[1]["confidence"],
        reverse=True,
    )
    kept_indices = []
    for idx, det in ranked:
        if all(
            _compute_iou(det["bbox"], detections[k]["bbox"]) <= iou_threshold
            for k in kept_indices
        ):
            kept_indices.append(idx)

    kept_set = set(kept_indices)
    kept = [det for idx, det in enumerate(detections) if idx in kept_set]
    suppressed = len(detections) - len(kept)
    return kept, suppressed


def _pluralise(count, singular):
    """Return singular or pluralized item name depending on count."""
    if count == 1 or singular.lower() in _INVARIANT_PLURALS:
        return singular
    if singular.endswith(("x", "z", "ch", "sh", "s")):
        return singular + "es"
    return singular + "s"


def _build_error_messages(expected, detected, unexpected):
    """Produce a list of human-readable error strings."""
    errors = []

    for item in sorted(expected):
        exp = expected[item]
        det = detected.get(item, 0)
        diff = exp - det

        if diff > 0:
            errors.append(f"{diff} {_pluralise(diff, item)} missing")
        elif diff < 0:
            extra = -diff
            errors.append(f"{extra} extra {_pluralise(extra, item)}")

    for item in sorted(unexpected):
        count = unexpected[item]
        errors.append(f"{count} unexpected {_pluralise(count, item)}")

    return errors


def _scalar_to_number(value):
    """Convert scalar, 1-element list/tuple, or tensor-like to Python number."""
    if hasattr(value, "item"):
        return value.item()
    if isinstance(value, (list, tuple)):
        if len(value) != 1:
            raise ValueError(f"Expected scalar value, got {value!r}")
        return _scalar_to_number(value[0])
    return value


def _resolve_class_name(class_id, class_names):
    """Look up class_id in a dict or sequence mapping."""
    if isinstance(class_names, dict):
        if class_id in class_names:
            return str(class_names[class_id])
        if str(class_id) in class_names:
            return str(class_names[str(class_id)])
        return f"class_{class_id}"

    if isinstance(class_names, (list, tuple)):
        if 0 <= class_id < len(class_names):
            return str(class_names[class_id])
        return f"class_{class_id}"

    return f"class_{class_id}"


# ---------------------------------------------------------------------------
# Main public inspection function
# ---------------------------------------------------------------------------

def inspect_package(
    detections,
    confidence_threshold=DEFAULT_CONFIDENCE_THRESHOLD,
    packing_list_path=None,
    optional_items=None,
    iou_threshold=None,
):
    """Check a list of model detections against the expected packing list.

    Parameters
    ----------
    detections : list[dict]
        Output from the object-detection model. Each element must be a dict
        with keys ``class_name`` (str), ``confidence`` (float in [0, 1]),
        and ``bbox`` ([x1, y1, x2, y2]).
    confidence_threshold : float or dict[str, float], optional
        Detections whose confidence is strictly below the applicable threshold
        are ignored. A dict maps lowercase class names to thresholds (with
        optional ``"default"`` fallback; defaults to 0.50).
    packing_list_path : str or Path, optional
        Override the default ``packing_list.json`` location.
    optional_items : iterable[str], optional
        Class names allowed in a package without being required or flagged as
        unexpected. Defaults to ``DEFAULT_OPTIONAL_ITEMS``
        (``{"pencil sharpener"}``). Pass ``()`` for strict mode.
    iou_threshold : float, optional
        If provided (in [0, 1]), apply greedy confidence-ranked NMS across all
        accepted detections to suppress overlapping duplicate boxes.

    Returns
    -------
    dict
        Structured inspection report (see module docstring for all fields).
    """
    if not isinstance(detections, list):
        raise ValueError(
            f"'detections' must be a list; got {type(detections).__name__}."
        )

    default_thresh, per_class_thresh = _normalize_thresholds(
        confidence_threshold
    )
    optional_set = _normalize_optional_items(optional_items)

    if iou_threshold is not None:
        iou_threshold = _validate_probability(
            iou_threshold, "'iou_threshold'"
        )

    expected_counts = load_packing_list(packing_list_path)

    # Canonical lowercase -> packing list key lookup
    canonical_expected = {
        item.strip().lower(): item for item in expected_counts
    }
    optional_allowed = optional_set - set(canonical_expected)

    accepted_raw = []
    skipped_detections = []

    for raw_detection in detections:
        norm = _validate_detection(raw_detection)
        key = norm["class_name"].lower()

        if key in canonical_expected:
            norm["class_name"] = canonical_expected[key]
        elif key in optional_allowed:
            norm["class_name"] = key

        item_thresh = per_class_thresh.get(key, default_thresh)
        if norm["confidence"] < item_thresh:
            skipped_detections.append(norm)
        else:
            accepted_raw.append(norm)

    suppressed_duplicates = 0
    if iou_threshold is not None and accepted_raw:
        accepted_detections, suppressed_duplicates = _deduplicate_detections(
            accepted_raw, iou_threshold
        )
    else:
        accepted_detections = accepted_raw

    detected_counts = {item: 0 for item in expected_counts}
    optional_items_detected = {}
    unexpected_items = {}

    for det in accepted_detections:
        item = det["class_name"]
        key = item.lower()
        if item in detected_counts:
            detected_counts[item] += 1
        elif key in optional_allowed:
            optional_items_detected[key] = (
                optional_items_detected.get(key, 0) + 1
            )
        else:
            unexpected_items[item] = unexpected_items.get(item, 0) + 1

    error_messages = _build_error_messages(
        expected_counts, detected_counts, unexpected_items
    )

    if error_messages:
        status = "incorrect"
        message = "Incorrect package: " + "; ".join(error_messages) + "."
    else:
        status = "correct"
        message = "Correct package: all required items are present."

    return {
        "status": status,
        "is_correct": not error_messages,
        "expected_counts": expected_counts,
        "detected_counts": detected_counts,
        "optional_items_detected": optional_items_detected,
        "unexpected_items": unexpected_items,
        "error_messages": error_messages,
        "message": message,
        "skipped_low_confidence": len(skipped_detections),
        "suppressed_duplicates": suppressed_duplicates,
        "accepted_detections": accepted_detections,
        "skipped_detections": skipped_detections,
    }


# ---------------------------------------------------------------------------
#                    YOLO helpers and evaluation
# ---------------------------------------------------------------------------

def detections_from_yolo(result, class_names=None):
    """Convert an Ultralytics YOLO ``Results`` object to detection dicts.

    Uses duck typing so ``Inspection`` requires no third-party runtime
    dependency on ``ultralytics``.

    Parameters
    ----------
    result : object or None
        Single prediction object (e.g. ``model.predict(...)[0]``) exposing
        ``.boxes`` and optionally ``.names``.
    class_names : dict[int, str] or sequence[str], optional
        Override class ID -> name mapping. Defaults to ``result.names`` if
        present, otherwise ``DEFAULT_CLASS_NAMES``.

    Returns
    -------
    list[dict]
        List of ``{"class_name", "confidence", "bbox"}`` dicts ready for
        ``inspect_package()``.
    """
    if result is None:
        return []

    boxes = getattr(result, "boxes", None)
    if boxes is None:
        return []

    names_map = class_names
    if names_map is None:
        names_map = getattr(result, "names", None)
    if names_map is None:
        names_map = DEFAULT_CLASS_NAMES

    detections = []
    for box in boxes:
        class_id = int(_scalar_to_number(box.cls))
        confidence = float(_scalar_to_number(box.conf))

        raw_xyxy = box.xyxy
        if hasattr(raw_xyxy, "__len__") and len(raw_xyxy) == 1 and not isinstance(
            raw_xyxy[0], (int, float)
        ):
            raw_xyxy = raw_xyxy[0]
        if hasattr(raw_xyxy, "tolist"):
            bbox = [float(v) for v in raw_xyxy.tolist()]
        else:
            bbox = [float(v) for v in raw_xyxy]

        detections.append({
            "class_name": _resolve_class_name(class_id, names_map),
            "confidence": confidence,
            "bbox": bbox,
        })

    return detections



def counts_from_yolo_label(label_path, class_names=None):
    """Count items from a YOLO label file."""

    path = Path(label_path)

    if not path.is_file():
        raise FileNotFoundError(f"Label file not found: {path}")

    names_map = (
        DEFAULT_CLASS_NAMES if class_names is None
        else class_names
    )
    counts = {}

    for line_no, line in enumerate(
        path.read_text(encoding="utf-8-sig").splitlines(),
        start=1
    ):
        stripped = line.strip()

        if not stripped:
            continue

        fields = stripped.split()

        if len(fields) != 5:
            raise ValueError(
                f"{path}, line {line_no}: expected 5 fields"
            )

        try:
            class_id = int(fields[0])
            x, y, width, height = map(float, fields[1:])
        except ValueError as exc:
            raise ValueError(
                f"{path}, line {line_no}: invalid label"
            ) from exc

        if class_id < 0:
            raise ValueError(
                f"{path}, line {line_no}: invalid class ID"
            )

        # Check normalized box coordinates
        values = (x, y, width, height)

        if (
            not all(
                math.isfinite(v) and 0 <= v <= 1
                for v in values
            )
            or width == 0
            or height == 0
        ):
            raise ValueError(
                f"{path}, line {line_no}: invalid bounding box"
            )

        name = _resolve_class_name(class_id, names_map)
        counts[name] = counts.get(name, 0) + 1

    return counts


def _ground_truth_is_correct(
    gt_counts, expected_counts, optional_allowed
):
    """Evaluate whether ground-truth item counts satisfy the packing list."""
    if not isinstance(gt_counts, dict):
        raise ValueError(
            "'ground_truth_counts' must be a dict[str, int]; "
            f"got {type(gt_counts).__name__}."
        )

    canonical_expected = {k.strip().lower(): k for k in expected_counts}
    normalized_gt = {}

    for raw_name, qty in gt_counts.items():
        if not isinstance(raw_name, str) or not raw_name.strip():
            raise ValueError(f"Invalid item name in ground truth: {raw_name!r}")
        if type(qty) is not int or qty < 0:
            raise ValueError(
                f"Ground-truth count for '{raw_name}' must be a non-negative "
                f"int; got {qty!r}"
            )
        key = raw_name.strip().lower()
        canonical_name = canonical_expected.get(key, raw_name.strip())
        normalized_gt[canonical_name] = (
            normalized_gt.get(canonical_name, 0) + qty
        )

    for item, exp_qty in expected_counts.items():
        if normalized_gt.get(item, 0) != exp_qty:
            return False, normalized_gt

    for item, qty in normalized_gt.items():
        if qty > 0 and item not in expected_counts and item.lower() not in optional_allowed:
            return False, normalized_gt

    return True, normalized_gt


def evaluate_inspections(
   report = inspect_package(
    record["detections"],
    confidence_threshold=confidence_threshold,
    packing_list_path=packing_list_path,
    optional_items=optional_set,
    iou_threshold=iou_threshold,
):
    """Evaluate package-completeness accuracy across a batch of test kits.

    Supports generating the ``Inspection Accuracy`` metric recorded in
    ``results/final_evaluation.csv``.

    Parameters
    ----------
    records : list[dict]
        Each record must contain ``"detections"`` (list[dict]) and either
        ``"ground_truth_counts"`` (dict[str, int]) or
        ``"expected_is_correct"`` (bool).
    """
    if not isinstance(records, list) or not records:
        raise ValueError("'records' must be a non-empty list of dicts.")

    expected_counts = load_packing_list(packing_list_path)
    optional_set = _normalize_optional_items(optional_items)
    canonical_expected = {k.strip().lower() for k in expected_counts}
    optional_allowed = optional_set - canonical_expected

    correct_predictions = 0
    tp_complete = 0
    tn_incomplete = 0
    fp_complete = 0
    fn_incomplete = 0
    exact_count_checks = 0
    exact_count_matches = 0
    per_package_results = []

    for idx, record in enumerate(records):
        if not isinstance(record, dict) or "detections" not in record:
            raise ValueError(
                f"Record at index {idx} must be a dict with 'detections'."
            )

        report = inspect_package(
            record["detections"],
            confidence_threshold=confidence_threshold,
            packing_list_path=packing_list_path,
            optional_items=optional_items,
            iou_threshold=iou_threshold,
        )
        pred_correct = report["is_correct"]

        if "expected_is_correct" in record:
            gt_flag = record["expected_is_correct"]
            if type(gt_flag) is not bool:
                raise ValueError(
                    f"Record {idx}: 'expected_is_correct' must be bool."
                )
            gt_correct = gt_flag
        elif "ground_truth_counts" in record:
            gt_correct, norm_gt = _ground_truth_is_correct(
                record["ground_truth_counts"],
                expected_counts,
                optional_allowed,
            )
            exact_count_checks += 1
            if all(
                report["detected_counts"].get(item, 0) == norm_gt.get(item, 0)
                for item in expected_counts
            ):
                exact_count_matches += 1
        else:
            raise ValueError(
                f"Record at index {idx} must specify 'ground_truth_counts' "
                "or 'expected_is_correct'."
            )

        matched = pred_correct == gt_correct
        if matched:
            correct_predictions += 1

        if gt_correct and pred_correct:
            tp_complete += 1
        elif not gt_correct and not pred_correct:
            tn_incomplete += 1
        elif not gt_correct and pred_correct:
            fp_complete += 1
        else:
            fn_incomplete += 1

        per_package_results.append({
            "index": idx,
            "expected_is_correct": gt_correct,
            "predicted_is_correct": pred_correct,
            "matched": matched,
            "report": report,
        })

    total = len(records)
    return {
        "total_packages": total,
        "correct_predictions": correct_predictions,
        "inspection_accuracy": correct_predictions / total,
        "true_positive_complete": tp_complete,
        "true_negative_incomplete": tn_incomplete,
        "false_positive_complete": fp_complete,
        "false_negative_incomplete": fn_incomplete,
        "exact_count_matches": (
            exact_count_matches if exact_count_checks == total else None
        ),
        "per_package_results": per_package_results,
    }
