## 5. Kaggle 100-Epoch Run & Real-Photo Error Analysis

- **Environment & Setup:** Kaggle Notebook (Tesla T4, 14.9 GB VRAM), `yolo11n.pt`, 100 epochs, `imgsz=640`, `batch=16`.
- **Validation Metrics (111 images, 152 instances):** `mAP50` **0.8508**, `mAP50-95` **0.6698**, **Precision** **0.9241**, **Recall** **0.7651** (up from the 50-epoch baseline, with higher precision and fewer missed items overall, though smaller items still trail).

| Class | Images | Instances | Precision | Recall | mAP50 | mAP50-95 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `eraser` | 13 | 15 | 0.895 | 0.600 | 0.765 | 0.605 |
| `pencil` | 88 | 108 | 0.972 | 0.907 | 0.982 | 0.761 |
| `pencil sharpener` | 9 | 12 | 0.897 | 0.729 | 0.834 | 0.687 |
| `ruler` | 14 | 17 | 0.933 | 0.824 | 0.822 | 0.627 |

### Test Image Observations
![Test Prediction](./test_prediction.jpg)

- **Misclassification & misses:** On an external desk test photo, a white rectangular eraser was predicted as `pencil sharpener` (`0.29`), the red pencil was detected at `0.28`, and a dark sharpener plus edge items were missed - reflecting class similarity between small rectangular stationery items, low-confidence borderline scores, and domain/framing differences.
- **Next iteration:** Move to `yolo11s.pt` at `imgsz=800` with `close_mosaic=15` and `copy_paste=0.1`, alongside targeted data additions for `eraser`, `pencil sharpener`, and `ruler`.
