import copy
import json
import os
import tempfile
import unittest

# Support running both as:
#   python -m pytest Inspection/test_inspector.py   (from project root)
#   python Inspection/test_inspector.py             (from project root)
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from Inspection.inspector import (
    counts_from_yolo_label,
    detections_from_yolo,
    evaluate_inspections,
    inspect_package,
    load_packing_list,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_detection(class_name, confidence=0.95, bbox=None):
    """Return a well-formed detection dict."""
    return {
        "class_name": class_name,
        "confidence": confidence,
        "bbox": bbox if bbox is not None else [0, 0, 50, 60],
    }


def correct_package():
    """Two pencils, one eraser, one ruler — the exact expected contents."""
    return [
        make_detection("pencil"),
        make_detection("pencil"),
        make_detection("eraser"),
        make_detection("ruler"),
    ]


# ---------------------------------------------------------------------------
# Happy-path tests
# ---------------------------------------------------------------------------

class TestCorrectPackage(unittest.TestCase):

    def test_status_is_correct(self):
        result = inspect_package(correct_package())
        self.assertEqual(result["status"], "correct")

    def test_is_correct_flag_is_true(self):
        self.assertTrue(inspect_package(correct_package())["is_correct"])

    def test_no_error_messages(self):
        self.assertEqual(inspect_package(correct_package())["error_messages"], [])

    def test_no_unexpected_items(self):
        self.assertEqual(inspect_package(correct_package())["unexpected_items"], {})

    def test_detected_counts_match_expected(self):
        result = inspect_package(correct_package())
        self.assertEqual(result["detected_counts"], result["expected_counts"])

    def test_message_says_correct(self):
        self.assertIn("Correct", inspect_package(correct_package())["message"])

    def test_skipped_is_zero(self):
        self.assertEqual(inspect_package(correct_package())["skipped_low_confidence"], 0)


# ---------------------------------------------------------------------------
# Missing-item tests
# ---------------------------------------------------------------------------

class TestMissingItems(unittest.TestCase):

    def test_one_pencil_missing(self):
        detections = [make_detection("pencil"), make_detection("eraser"),
                      make_detection("ruler")]
        result = inspect_package(detections)
        self.assertEqual(result["status"], "incorrect")
        self.assertIn("1 pencil missing", result["error_messages"])

    def test_both_pencils_missing(self):
        detections = [make_detection("eraser"), make_detection("ruler")]
        result = inspect_package(detections)
        self.assertIn("2 pencils missing", result["error_messages"])

    def test_eraser_missing(self):
        detections = [make_detection("pencil"), make_detection("pencil"),
                      make_detection("ruler")]
        result = inspect_package(detections)
        self.assertIn("1 eraser missing", result["error_messages"])

    def test_ruler_missing(self):
        detections = [make_detection("pencil"), make_detection("pencil"),
                      make_detection("eraser")]
        result = inspect_package(detections)
        self.assertIn("1 ruler missing", result["error_messages"])

    def test_multiple_items_missing(self):
        result = inspect_package([])           # nothing detected
        errors = result["error_messages"]
        self.assertGreaterEqual(len(errors), 3)  # pencil(s), eraser, ruler

    def test_message_contains_incorrect(self):
        detections = [make_detection("pencil"), make_detection("eraser"),
                      make_detection("ruler")]
        self.assertIn("Incorrect", inspect_package(detections)["message"])


# ---------------------------------------------------------------------------
# Extra-item tests
# ---------------------------------------------------------------------------

class TestExtraItems(unittest.TestCase):

    def test_extra_pencil(self):
        detections = correct_package() + [make_detection("pencil")]
        result = inspect_package(detections)
        self.assertIn("1 extra pencil", result["error_messages"])

    def test_two_extra_pencils(self):
        detections = correct_package() + [make_detection("pencil"),
                                          make_detection("pencil")]
        result = inspect_package(detections)
        self.assertIn("2 extra pencils", result["error_messages"])

    def test_extra_eraser(self):
        detections = correct_package() + [make_detection("eraser")]
        result = inspect_package(detections)
        self.assertIn("1 extra eraser", result["error_messages"])

    def test_extra_ruler(self):
        detections = correct_package() + [make_detection("ruler")]
        result = inspect_package(detections)
        self.assertIn("1 extra ruler", result["error_messages"])

    def test_status_is_incorrect_for_extra(self):
        detections = correct_package() + [make_detection("ruler")]
        self.assertEqual(inspect_package(detections)["status"], "incorrect")


# ---------------------------------------------------------------------------
# Mixed missing + extra
# ---------------------------------------------------------------------------

class TestMixedErrors(unittest.TestCase):

    def test_missing_pencil_and_extra_eraser(self):
        detections = [
            make_detection("pencil"),               # one pencil instead of two
            make_detection("eraser"),
            make_detection("eraser"),               # extra eraser
            make_detection("ruler"),
        ]
        result = inspect_package(detections)
        errors = result["error_messages"]
        self.assertIn("1 pencil missing", errors)
        self.assertIn("1 extra eraser", errors)
        self.assertEqual(len(errors), 2)

    def test_multiple_mixed_errors(self):
        detections = [make_detection("eraser"), make_detection("ruler"),
                      make_detection("ruler")]
        result = inspect_package(detections)
        errors = result["error_messages"]
        # 2 pencils missing  +  1 extra ruler
        self.assertIn("2 pencils missing", errors)
        self.assertIn("1 extra ruler", errors)


# ---------------------------------------------------------------------------
# Empty and minimal detections
# ---------------------------------------------------------------------------

class TestEmptyDetections(unittest.TestCase):

    def test_empty_list_is_incorrect(self):
        result = inspect_package([])
        self.assertEqual(result["status"], "incorrect")

    def test_all_counts_zero(self):
        result = inspect_package([])
        for count in result["detected_counts"].values():
            self.assertEqual(count, 0)

    def test_expected_counts_keys_present(self):
        result = inspect_package([])
        self.assertIn("pencil", result["expected_counts"])
        self.assertIn("eraser", result["expected_counts"])
        self.assertIn("ruler",  result["expected_counts"])


# ---------------------------------------------------------------------------
# Confidence-threshold tests
# ---------------------------------------------------------------------------

class TestConfidenceThreshold(unittest.TestCase):

    def test_low_confidence_detection_is_skipped(self):
        detections = [
            make_detection("pencil", confidence=0.20),   # below 0.50
            make_detection("pencil"),
            make_detection("eraser"),
            make_detection("ruler"),
        ]
        result = inspect_package(detections)
        self.assertEqual(result["detected_counts"]["pencil"], 1)
        self.assertEqual(result["skipped_low_confidence"], 1)

    def test_exactly_at_threshold_is_accepted(self):
        detections = [
            make_detection("pencil", confidence=0.50),
            make_detection("pencil"),
            make_detection("eraser"),
            make_detection("ruler"),
        ]
        self.assertTrue(inspect_package(detections)["is_correct"])

    def test_custom_threshold_filters_correctly(self):
        detections = [
            make_detection("pencil", confidence=0.70),
            make_detection("pencil", confidence=0.70),
            make_detection("eraser"),
            make_detection("ruler"),
        ]
        # With threshold 0.80 both pencils are skipped
        result = inspect_package(detections, confidence_threshold=0.80)
        self.assertEqual(result["detected_counts"]["pencil"], 0)
        self.assertEqual(result["skipped_low_confidence"], 2)

    def test_threshold_zero_accepts_all(self):
        detections = [make_detection("pencil", confidence=0.01),
                      make_detection("pencil", confidence=0.01),
                      make_detection("eraser",  confidence=0.01),
                      make_detection("ruler",   confidence=0.01)]
        self.assertTrue(inspect_package(detections, 0.0)["is_correct"])

    def test_threshold_one_skips_non_perfect(self):
        result = inspect_package(correct_package(), confidence_threshold=1.0)
        # 0.95 < 1.0 → all skipped
        self.assertEqual(result["skipped_low_confidence"], 4)
        self.assertEqual(result["status"], "incorrect")


# ---------------------------------------------------------------------------
# Unexpected-item tests
# ---------------------------------------------------------------------------

class TestUnexpectedItems(unittest.TestCase):

    def test_single_unexpected_item(self):
        detections = correct_package() + [make_detection("scissors")]
        result = inspect_package(detections)
        self.assertFalse(result["is_correct"])
        self.assertEqual(result["unexpected_items"], {"scissors": 1})
        self.assertIn("1 unexpected scissors", result["error_messages"])

    def test_multiple_unexpected_items(self):
        detections = correct_package() + [
            make_detection("scissors"),
            make_detection("scissors"),
            make_detection("tape"),
        ]
        result = inspect_package(detections)
        self.assertEqual(result["unexpected_items"]["scissors"], 2)
        self.assertEqual(result["unexpected_items"]["tape"], 1)

    def test_unexpected_item_message_is_correct(self):
        detections = correct_package() + [make_detection("tape"),
                                          make_detection("tape")]
        result = inspect_package(detections)
        self.assertIn("2 unexpected tapes", result["error_messages"])


# ---------------------------------------------------------------------------
# Input-mutation guard
# ---------------------------------------------------------------------------

class TestInputNotMutated(unittest.TestCase):

    def test_detections_list_unchanged(self):
        detections = correct_package()
        original = copy.deepcopy(detections)
        inspect_package(detections)
        self.assertEqual(detections, original)


# ---------------------------------------------------------------------------
# Custom packing list path
# ---------------------------------------------------------------------------

class TestCustomPackingList(unittest.TestCase):

    def test_custom_list_single_item(self):
        custom = {"pencil": 3}
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as fh:
            json.dump(custom, fh)
            tmp_path = fh.name

        try:
            detections = [make_detection("pencil")] * 3
            result = inspect_package(detections, packing_list_path=tmp_path)
            self.assertTrue(result["is_correct"])
        finally:
            os.unlink(tmp_path)

    def test_missing_packing_list_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            inspect_package([], packing_list_path="/nonexistent/path.json")


# ---------------------------------------------------------------------------
# Validation / error-path tests
# ---------------------------------------------------------------------------

class TestValidationErrors(unittest.TestCase):

    def test_detections_not_a_list(self):
        with self.assertRaises(ValueError):
            inspect_package("pen")

    def test_detections_is_dict(self):
        with self.assertRaises(ValueError):
            inspect_package({"class_name": "pencil"})

    def test_confidence_threshold_too_high(self):
        with self.assertRaises(ValueError):
            inspect_package([], confidence_threshold=1.5)

    def test_confidence_threshold_negative(self):
        with self.assertRaises(ValueError):
            inspect_package([], confidence_threshold=-0.1)

    def test_confidence_threshold_is_bool(self):
        with self.assertRaises(ValueError):
            inspect_package([], confidence_threshold=True)

    def test_detection_not_a_dict(self):
        with self.assertRaises(ValueError):
            inspect_package(["pencil"])

    def test_missing_class_name_key(self):
        with self.assertRaises(ValueError):
            inspect_package([{"confidence": 0.9, "bbox": [0, 0, 10, 20]}])

    def test_empty_class_name(self):
        with self.assertRaises(ValueError):
            inspect_package([{"class_name": "", "confidence": 0.9,
                              "bbox": [0, 0, 10, 20]}])

    def test_confidence_out_of_range(self):
        with self.assertRaises(ValueError):
            inspect_package([make_detection("pencil", confidence=1.5)])

    def test_confidence_is_bool(self):
        d = make_detection("pencil")
        d["confidence"] = True        # bool is a subclass of int — must reject
        with self.assertRaises(ValueError):
            inspect_package([d])

    def test_bbox_wrong_length(self):
        d = make_detection("pencil")
        d["bbox"] = [0, 0, 10]       # only 3 values
        with self.assertRaises(ValueError):
            inspect_package([d])

    def test_bbox_inverted_x(self):
        d = make_detection("pencil")
        d["bbox"] = [50, 0, 10, 20]  # x2 < x1
        with self.assertRaises(ValueError):
            inspect_package([d])

    def test_bbox_inverted_y(self):
        d = make_detection("pencil")
        d["bbox"] = [0, 50, 10, 20]  # y2 < y1
        with self.assertRaises(ValueError):
            inspect_package([d])

    def test_bbox_equal_x(self):
        d = make_detection("pencil")
        d["bbox"] = [10, 0, 10, 20]  # x1 == x2 → zero width
        with self.assertRaises(ValueError):
            inspect_package([d])

    def test_bbox_contains_string(self):
        d = make_detection("pencil")
        d["bbox"] = [0, 0, "ten", 20]
        with self.assertRaises(ValueError):
            inspect_package([d])

    def test_bbox_contains_bool(self):
        d = make_detection("pencil")
        d["bbox"] = [0, 0, True, 20]  # bool in coords
        with self.assertRaises(ValueError):
            inspect_package([d])


# ---------------------------------------------------------------------------
# load_packing_list() direct tests
# ---------------------------------------------------------------------------

class TestLoadPackingList(unittest.TestCase):

    def test_returns_dict(self):
        result = load_packing_list()
        self.assertIsInstance(result, dict)

    def test_contains_expected_keys(self):
        result = load_packing_list()
        for key in ("pencil", "eraser", "ruler"):
            self.assertIn(key, result)

    def test_all_values_are_positive_ints(self):
        for qty in load_packing_list().values():
            self.assertIsInstance(qty, int)
            self.assertGreater(qty, 0)

    def test_bad_json_raises(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as fh:
            fh.write("[1, 2, 3]")    # a list, not a dict
            tmp_path = fh.name
        try:
            with self.assertRaises(ValueError):
                load_packing_list(tmp_path)
        finally:
            os.unlink(tmp_path)

    def test_negative_quantity_raises(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as fh:
            json.dump({"pencil": -1}, fh)
            tmp_path = fh.name
        try:
            with self.assertRaises(ValueError):
                load_packing_list(tmp_path)
        finally:
            os.unlink(tmp_path)

    def test_bool_quantity_raises(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as fh:
            json.dump({"pencil": True}, fh)
            tmp_path = fh.name
        try:
            with self.assertRaises(ValueError):
                load_packing_list(tmp_path)
        finally:
            os.unlink(tmp_path)


# ---------------------------------------------------------------------------
# Optional-item (4th dataset class) tests
# ---------------------------------------------------------------------------

class TestOptionalItems(unittest.TestCase):

    def test_pencil_sharpener_is_optional_by_default(self):
        detections = correct_package() + [make_detection("pencil sharpener")]
        result = inspect_package(detections)
        self.assertTrue(result["is_correct"])
        self.assertEqual(result["status"], "correct")
        self.assertEqual(result["optional_items_detected"], {"pencil sharpener": 1})
        self.assertEqual(result["unexpected_items"], {})

    def test_strict_mode_flags_pencil_sharpener_as_unexpected(self):
        detections = correct_package() + [make_detection("pencil sharpener")]
        result = inspect_package(detections, optional_items=())
        self.assertFalse(result["is_correct"])
        self.assertEqual(result["unexpected_items"], {"pencil sharpener": 1})
        self.assertIn("1 unexpected pencil sharpener", result["error_messages"])

    def test_low_confidence_optional_item_is_skipped(self):
        detections = correct_package() + [
            make_detection("pencil sharpener", confidence=0.29)
        ]
        result = inspect_package(detections)
        self.assertTrue(result["is_correct"])
        self.assertEqual(result["optional_items_detected"], {})
        self.assertEqual(result["skipped_low_confidence"], 1)

    def test_required_item_takes_precedence_over_optional(self):
        custom = {"pencil sharpener": 1}
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as fh:
            json.dump(custom, fh)
            tmp_path = fh.name
        try:
            result = inspect_package([], packing_list_path=tmp_path)
            self.assertFalse(result["is_correct"])
            self.assertIn("1 pencil sharpener missing", result["error_messages"])
        finally:
            os.unlink(tmp_path)

    def test_invalid_optional_items_type_raises(self):
        with self.assertRaises(ValueError):
            inspect_package([], optional_items="pencil sharpener")


# ---------------------------------------------------------------------------
# Per-class thresholds, IoU deduplication, and filtered outputs
# ---------------------------------------------------------------------------

class TestPerClassThresholdsAndNMS(unittest.TestCase):

    def test_per_class_threshold_dict(self):
        detections = [
            make_detection("pencil", confidence=0.90),
            make_detection("pencil", confidence=0.40),  # below default 0.50
            make_detection("eraser", confidence=0.35),  # above eraser 0.30
            make_detection("ruler", confidence=0.80),
        ]
        result = inspect_package(
            detections,
            confidence_threshold={"eraser": 0.30, "default": 0.50},
        )
        self.assertEqual(result["detected_counts"]["eraser"], 1)
        self.assertEqual(result["detected_counts"]["pencil"], 1)
        self.assertEqual(result["skipped_low_confidence"], 1)
        self.assertEqual(len(result["accepted_detections"]), 3)
        self.assertEqual(len(result["skipped_detections"]), 1)

    def test_per_class_threshold_dict_uses_default_fallback(self):
        detections = [
            make_detection("pencil", confidence=0.60),
            make_detection("pencil", confidence=0.60),
            make_detection("eraser", confidence=0.30),
            make_detection("ruler", confidence=0.60),
        ]
        result = inspect_package(
            detections, confidence_threshold={"eraser": 0.25}
        )
        self.assertTrue(result["is_correct"])

    def test_iou_deduplication_suppresses_overlapping_box(self):
        detections = [
            make_detection("pencil", bbox=[0, 0, 20, 100]),
            make_detection("pencil", bbox=[30, 0, 50, 100]),
            # Overlapping eraser and false sharpener on the same object
            make_detection("eraser", confidence=0.80, bbox=[100, 100, 150, 150]),
            make_detection("pencil sharpener", confidence=0.55, bbox=[102, 102, 148, 148]),
            make_detection("ruler", bbox=[200, 0, 230, 200]),
        ]
        result = inspect_package(detections, iou_threshold=0.50)
        self.assertTrue(result["is_correct"])
        self.assertEqual(result["suppressed_duplicates"], 1)
        self.assertEqual(result["optional_items_detected"], {})
        self.assertEqual(len(result["accepted_detections"]), 4)


# ---------------------------------------------------------------------------
# Additional validation and normalization tests
# ---------------------------------------------------------------------------

class TestValidationAndNormalizationAdditions(unittest.TestCase):

    def test_bbox_with_nan_raises(self):
        d = make_detection("pencil", bbox=[0, 0, float("nan"), 20])
        with self.assertRaises(ValueError):
            inspect_package([d])

    def test_bbox_with_inf_raises(self):
        d = make_detection("pencil", bbox=[0, 0, float("inf"), 20])
        with self.assertRaises(ValueError):
            inspect_package([d])

    def test_case_insensitive_class_names(self):
        detections = [
            make_detection("Pencil"),
            make_detection("PENCIL"),
            make_detection("Eraser"),
            make_detection("Ruler"),
            make_detection("Pencil Sharpener"),
        ]
        result = inspect_package(detections)
        self.assertTrue(result["is_correct"])
        self.assertEqual(result["optional_items_detected"], {"pencil sharpener": 1})

    def test_scissors_plural_invariant(self):
        detections = correct_package() + [
            make_detection("scissors"),
            make_detection("scissors"),
        ]
        result = inspect_package(detections)
        self.assertIn("2 unexpected scissors", result["error_messages"])


# ---------------------------------------------------------------------------
# YOLO adapter & kit evaluation tests
# ---------------------------------------------------------------------------

class _Scalar:
    def __init__(self, value):
        self._value = value

    def item(self):
        return self._value


class _Array2D:
    def __init__(self, row):
        self._row = row

    def __len__(self):
        return 1

    def __getitem__(self, idx):
        if idx != 0:
            raise IndexError(idx)
        return self

    def tolist(self):
        return list(self._row)


class _FakeBox:
    def __init__(self, cls_id, conf, xyxy):
        self.cls = _Scalar(cls_id)
        self.conf = _Scalar(conf)
        self.xyxy = _Array2D(xyxy)


class _FakeResult:
    def __init__(self, boxes, names=None):
        self.boxes = boxes
        self.names = names


class TestYoloAdaptersAndEvaluation(unittest.TestCase):

    def test_detections_from_yolo_with_mock_result(self):
        fake = _FakeResult(
            boxes=[
                _FakeBox(1, 0.91, [10, 10, 40, 120]),
                _FakeBox(1, 0.88, [50, 10, 80, 120]),
                _FakeBox(0, 0.85, [90, 20, 130, 60]),
                _FakeBox(3, 0.82, [140, 10, 170, 200]),
                _FakeBox(2, 0.77, [180, 30, 210, 60]),
            ],
            names={0: "eraser", 1: "pencil", 2: "pencil sharpener", 3: "ruler"},
        )
        detections = detections_from_yolo(fake)
        self.assertEqual(len(detections), 5)
        result = inspect_package(detections)
        self.assertTrue(result["is_correct"])
        self.assertEqual(result["optional_items_detected"], {"pencil sharpener": 1})

    def test_detections_from_yolo_none_or_empty(self):
        self.assertEqual(detections_from_yolo(None), [])
        self.assertEqual(detections_from_yolo(_FakeResult(boxes=None)), [])

    def test_counts_from_yolo_label(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, encoding="utf-8"
        ) as fh:
            fh.write(
                "0 0.5 0.5 0.1 0.1\n"
                "1 0.2 0.3 0.1 0.4\n"
                "1 0.3 0.3 0.1 0.4\n"
                "2 0.7 0.7 0.1 0.1\n"
                "3 0.8 0.5 0.1 0.6\n"
            )
            tmp_path = fh.name
        try:
            counts = counts_from_yolo_label(tmp_path)
            self.assertEqual(
                counts,
                {"eraser": 1, "pencil": 2, "pencil sharpener": 1, "ruler": 1},
            )
        finally:
            os.unlink(tmp_path)

    def test_evaluate_inspections_computes_accuracy(self):
        records = [
            {
                # Complete kit, predicted complete -> TP
                "detections": correct_package(),
                "ground_truth_counts": {"pencil": 2, "eraser": 1, "ruler": 1},
            },
            {
                # Incomplete kit (1 pencil), predicted incomplete -> TN
                "detections": [make_detection("pencil"), make_detection("eraser"), make_detection("ruler")],
                "ground_truth_counts": {"pencil": 1, "eraser": 1, "ruler": 1},
            },
            {
                # Complete kit with optional sharpener, predicted complete -> TP
                "detections": correct_package() + [make_detection("pencil sharpener")],
                "ground_truth_counts": {
                    "pencil": 2, "eraser": 1, "ruler": 1, "pencil sharpener": 1
                },
            },
            {
                # Actually missing ruler, but ruler falsely detected -> FP complete
                "detections": correct_package(),
                "ground_truth_counts": {"pencil": 2, "eraser": 1, "ruler": 0},
            },
            {
                # Complete kit, but model missed ruler -> FN incomplete
                "detections": [make_detection("pencil"), make_detection("pencil"), make_detection("eraser")],
                "ground_truth_counts": {"pencil": 2, "eraser": 1, "ruler": 1},
            },
        ]
        summary = evaluate_inspections(records)
        self.assertEqual(summary["total_packages"], 5)
        self.assertEqual(summary["correct_predictions"], 3)
        self.assertAlmostEqual(summary["inspection_accuracy"], 0.60)
        self.assertEqual(summary["true_positive_complete"], 2)
        self.assertEqual(summary["true_negative_incomplete"], 1)
        self.assertEqual(summary["false_positive_complete"], 1)
        self.assertEqual(summary["false_negative_incomplete"], 1)
        self.assertEqual(summary["exact_count_matches"], 3)


# ---------------------------------------------------------------------------


class TestInspectionEdgeCases(unittest.TestCase):

    def test_optional_items_in_batch(self):
        detections = correct_package() + [
            make_detection("pencil sharpener")
        ]

        counts = {
            "pencil": 2,
            "eraser": 1,
            "ruler": 1,
            "pencil sharpener": 1
        }

        records = [
            {
                "detections": detections,
                "ground_truth_counts": counts
            },
            {
                "detections": detections,
                "ground_truth_counts": counts
            }
        ]

        optional = (
            item for item in ["pencil sharpener"]
        )

        result = evaluate_inspections(
            records,
            optional_items=optional
        )

        self.assertEqual(result["correct_predictions"], 2)
        self.assertEqual(result["true_positive_complete"], 2)

    def test_invalid_yolo_coordinates(self):
        invalid_labels = [
            "1 bad 0.5 0.1 0.1",
            "1 nan 0.5 0.1 0.1",
            "1 inf 0.5 0.1 0.1",
            "1 1.2 0.5 0.1 0.1",
            "1 0.5 0.5 0 0.1",
            "-1 0.5 0.5 0.1 0.1"
        ]

        for label in invalid_labels:
            with self.subTest(label=label):
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    suffix=".txt",
                    delete=False,
                    encoding="utf-8"
                ) as file:
                    file.write(label + "\n")
                    path = file.name

                try:
                    with self.assertRaises(ValueError):
                        counts_from_yolo_label(path)
                finally:
                    os.unlink(path)

if __name__ == "__main__":
    unittest.main(verbosity=2)
