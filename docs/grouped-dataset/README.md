# Grouped stationery dataset

Dataset preparation: Md Tanjil Rahman (Part 1).

| Split | Images | Label files |
| --- | ---: | ---: |
| Train | 2,284 | 2,284 |
| Validation | 103 | 103 |
| Test | 198 | 198 |

The three TXT lists contain paths relative to the extracted dataset folder. Use Stationery_Grouped_Rebuild.zip from the team handoff when available. Extract it, then open the folder that contains data.yaml and train/, valid/, and test/. The archive is shared separately; a team download link is pending.

Source: [Stationery v7, Lalaworkspace](https://universe.roboflow.com/lalaworkspace/stationery-l7qrn/dataset/7), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This release cleans YOLO labels and regroups reviewed image families. Class order: eraser, pencil, pencil sharpener, ruler.

See the [file and label check](dataset_check.txt), [overlap screening](overlap_summary.txt), and [additional grouping change log](split_corrections.json). The checks found no byte-identical duplicates or format/pairing errors. The targeted visual review below records two cases that need a source or labeling decision. Model training membership is unconfirmed, so this split is not a verified independent benchmark.

## Revised Part 1 scope

Use the licensed online Stationery v7 images and their cleaned bounding-box labels as the Part 1 dataset. Team-captured phone photos and a separate physical-package photo collection are outside the revised scope. Deliver the grouped dataset, split lists, source attribution, and audit records.

For the application demo, use the 15 labeled training examples bundled in KitCheck_Project.zip under `Stationery_Inspection/data/index/examples/`. The examples illustrate five matching counts, five missing-item cases, and five extra-item cases relative to two pencils, one eraser, and one ruler. They are sourced images, some augmented, and illustrate the software workflow. Do not report them as independent package tests or as team-captured photos. Keep source and license attribution with any distributed examples.

The final report should state that performance on newly photographed physical packages was not measured.

## Targeted visual review

Verified the 2,585 image–label pairs in the handoff archive against the recorded SHA-256 hashes. Reviewed all 19 empty labels and all 12 flagged cross-split pairs. This was a targeted review, not a manual inspection of every bounding box.

- **Empty labels:** 18 images appear to be background with no visible target class. One training image, `20220331_172958_atm_jpg.rf.bdded9f80596239121892fa964f65b8f.jpg`, shows a marked triangular set square under plastic. Confirm whether set squares count as rulers under the dataset's label convention before adding a box or excluding the image.
- **Cross-split candidates:** Pairs 1–10 and 12 show visually different objects or scenes. Pair 11 (`train/images/green72_jpg.rf.2c02eb649bef549eaf765412416067cd.jpg` and `valid/images/red79_jpg.rf.faea9cd63d180ee71028149defeef270.jpg`) shows distinct pencils on similar lined paper; the capture session is unverified. Confirm source-session membership before moving either image.
- No labels or split assignments were changed in this review. The released archive and existing metrics remain tied to the original files.
