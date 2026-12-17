# Grouped stationery dataset

Dataset preparation: Md Tanjil Rahman (Part 1).

| Split | Images | Label files |
| --- | ---: | ---: |
| Train | 2,284 | 2,284 |
| Validation | 103 | 103 |
| Test | 198 | 198 |

The three TXT lists contain paths relative to the extracted dataset folder. Use Stationery_Grouped_Rebuild.zip from the team handoff when available. Extract it, then open the folder that contains data.yaml and train/, valid/, and test/. The archive is shared separately; a team download link is pending.

Source: [Stationery v7, Lalaworkspace](https://universe.roboflow.com/lalaworkspace/stationery-l7qrn/dataset/7), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This release cleans YOLO labels and regroups reviewed image families. Class order: eraser, pencil, pencil sharpener, ruler.

See the [file and label check](dataset_check.txt), [overlap screening](overlap_summary.txt), and [additional grouping change log](split_corrections.json). The checks found no byte-identical duplicates or format/pairing errors. Visual review of empty labels and perceptual candidates is still needed; model training membership is unconfirmed, so this split is not a verified independent benchmark.
