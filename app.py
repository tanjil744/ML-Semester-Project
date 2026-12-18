
import time
from pathlib import Path

import streamlit as st
from PIL import Image
from ultralytics import YOLO

from Inspection.inspector import (
    inspect_package,
    detections_from_yolo,
)

ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Packaging Quality Inspection",
    page_icon="📦",
    layout="wide",
)

st.title("📦 Industrial Packaging Quality Inspection")
st.write("Upload an image to inspect the package contents.")

@st.cache_resource
def load_model(weights):
    return YOLO(weights)

default_weights = (
    ROOT / "model_training/runs/packaging/baseline/weights/best.pt"
)

weights_path = st.sidebar.text_input(
    "Model weights path",
    str(default_weights),
    help="Use the trained stationery YOLO checkpoint. Relative paths start in the repository folder.",
)

confidence = st.sidebar.slider(
    "Confidence threshold",
    0.0, 1.0, 0.50, 0.05
)

uploaded_file = st.file_uploader(
    "Upload package image",
    type=["jpg", "jpeg", "png"],
)

if uploaded_file:
    image = Image.open(uploaded_file).convert("RGB")
    st.image(image, caption="Uploaded package",
             use_container_width=True)

    if st.button("Inspect Package", type="primary"):

        model_path = Path(weights_path.strip().strip('"')).expanduser()

        if not model_path.is_absolute():
            model_path = ROOT / model_path

        if not model_path.is_file():
            st.error(\n                f"Trained YOLO weights not found at: {model_path}. "\n                "Copy your team’s best.pt to the default model folder or enter "\n                "its full path in the sidebar."\n            )
            st.stop()

        try:
            model = load_model(str(model_path))

            with st.spinner("Inspecting package..."):
                start = time.perf_counter()

                prediction = model.predict(
                    source=image,
                    conf=confidence,
                    verbose=False,
                )[0]

                detections = detections_from_yolo(prediction)

                report = inspect_package(
                    detections,
                    confidence_threshold=confidence,
                )

                elapsed = time.perf_counter() - start

            st.subheader("Detection Results")

            annotated = prediction.plot()
            annotated = annotated[:, :, ::-1]

            st.image(
                annotated,
                caption="Detected objects",
                use_container_width=True,
            )

            if report["is_correct"]:
                st.success("PACKAGE CORRECT")
            else:
                st.error("PACKAGE INCORRECT")

            st.write(report["message"])

            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Expected Counts")
                st.json(report["expected_counts"])

            with col2:
                st.subheader("Detected Counts")
                st.json(report["detected_counts"])

            st.subheader("Detection Details")

            if detections:
                st.dataframe(detections, use_container_width=True)
            else:
                st.warning("No objects detected.")

            if report["optional_items_detected"]:
                st.info(
                    "Optional items: "
                    + str(report["optional_items_detected"])
                )

            st.metric(
                "Processing Time",
                f"{elapsed:.3f} seconds",
            )

            st.caption(
                "Time includes inference and inspection, "
                "but excludes model loading."
            )

        except Exception as error:
            st.error(f"Inspection failed: {error}")

else:
    st.info(
        "Expected package: 2 pencils, 1 eraser, 1 ruler."
    )
