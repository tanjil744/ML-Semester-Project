### SSD MobileNetV3-Large (`SSDLite320`) Observations
- **Test image behavior (`conf >= 0.30`):** Detected `pencil` at `66.96%`, but missed both the `pencil sharpener` and `eraser`.
- **Low-confidence sweep (`0.05` to `0.15`):** Lowering `conf` to `0.15` surfaced `pencil sharpener` at `18.50%`, and dropping to `0.05` surfaced `eraser` around `5.11%–5.27%`—too low for reliable production thresholding without extra noise.
- **Takeaway:** `320x320` input resolution and lightweight SSD capacity limit small-object confidence on `eraser` and `pencil sharpener`; upgrading to `yolo11s` at `imgsz=800` with `close_mosaic=15` and `copy_paste=0.1` is better suited for higher small-object recall.
