Industrial Packaging Quality Inspection Using Computer Vision

Model Training and Analysis Report

Dataset: Roboflow Stationery Dataset (Version 7)

Object Detection Models: YOLO11n and SSD MobileNetV3 , YOLO11s(in Future)

** Abstract**

This project develops a computer vision-based quality inspection system to automate the verification of stationery packages. The primary objective is to identify stationery items inside a package, count the detected objects, and determine whether the package contains the required items.

The expected package composition is two pencils, one eraser, and one ruler. A pencil sharpener is also detected but is considered optional.

The system uses deep learning-based object detection followed by a rule-based Python inspection mechanism. Three model experiments were documented: SSD MobileNetV3-Large, YOLO11n trained for 50 epochs, and YOLO11n trained for 100 epochs.

The experiments demonstrate that YOLO11n provides stronger detection performance than the lightweight SSD MobileNetV3-Large implementation. However, detection reliability varies across object categories, particularly for smaller objects such as erasers and pencil sharpeners.

The best reported YOLO11n test result achieved 0.821 mAP@0.5 and 0.631 mAP@0.5:0.95. A separate 100-epoch experiment achieved 0.851 validation mAP@0.5. These results establish a

foundation for developing a more reliable automated packaging inspection system.

**Introduction**

Manual inspection of packaged products can be time-consuming and inconsistent. Computer vision provides an opportunity to automate this process by identifying and counting objects using images. The proposed system is designed to inspect stationery packages using an overhead camera positioned near the end of a conveyor belt.

The system is expected to:

- 1. Capture an image of a stationery package.

- 2. Detect and classify stationery items.

- 3. Locate objects using bounding boxes.

- 4. Count the detected objects by category.

- 5. Compare the detected quantities with predefined package requirements.

- 6. Generate an inspection verdict.


## 2.1 Expected Package Composition

| Object | Required quantity | Status |
| --- | --- | --- |
| Pencil | 2 | Mandatory |
| Eraser | 1 | Mandatory |
| Ruler | 1 | Mandatory |
| Pencil sharpener | Optional | Optional |

The system generates one of two possible outcomes:

- PACKAGE COMPLETE: All mandatory items are detected in the required quantities.

- PACKAGE NEEDS REVIEW: One or more mandatory items are missing or the detected quantities do not match the requirements.

## 3. Dataset and Preparation

## 3.1 Dataset Information

The project uses the Roboflow Stationery Dataset, Version 7.

The dataset contains four object categories:

- 1. Eraser

- 2. Pencil

- 3. Pencil sharpener

- 4. Ruler

## 3.2 Dataset Distribution

| Dataset split | Number of images |
| --- | --- |
| Training | 2,268 |
| Validation | 111 |
| Testing | 206 |
| Total | 2,585 |

The dataset is provided in YOLO annotation format.

Each annotation contains:

- Class ID

- Normalized bounding-box center coordinates

- Normalized bounding-box width

- Normalized bounding-box height

The SSD MobileNet experiment used a custom dataset loader to convert YOLO-format bounding-box annotations into the format required by Torchvision.

YOLO11 experiments used the YOLO-compatible dataset structure directly.


## 3.3 Dataset Challenges

The dataset contains an unequal distribution of object categories.

Pencils are considerably more represented than erasers, rulers, and pencil sharpeners.

This imbalance can affect the model's ability to detect less frequently represented objects.

- 4. Model Development and Experiments

Three completed training experiments were documented.

## 4.1 Experiment 1: SSD MobileNetV3-Large (SSDLite320) Model Architecture

SSD MobileNetV3-Large is a lightweight object detection architecture combining:

- MobileNetV3-Large feature extraction.

- Single Shot Detector (SSD) detection architecture.

- Lightweight classification and bounding-box prediction heads.

The model was initialized using pretrained COCO weights and modified to support the four stationery classes.

## Training Environment

- Platform: Kaggle Notebook

- Framework: PyTorch

- Architecture: SSDLite320 MobileNetV3-Large

- Optimizer: AdamW

- Learning rate: 0.0005

- Weight decay: 0.0001

- Batch size: 16

- Training schedule: 40 epochs

- Input resolution: 320 × 320

- Learning-rate scheduler: Cosine Annealing

The model used color augmentation through ColorJitter and random horizontal flipping.


## Training Progress

The training loss decreased throughout the experiment.

| Epoch | Training loss | Validation mAP@0.5 |
| --- | --- | --- |
| 1 | 4.4090 | 0.3509 |
| 2 | 3.1885 | 0.4741 |
| 4 | 2.6006 | 0.5186 |
| 6 | 2.2248 | 0.6878 |
| 10 | 1.6486 | 0.7521 |
| 18 | 0.9267 | 0.7653 |
| 20 | 0.7984 | 0.7685 |
| 22 | 0.7118 | 0.7909 |
| 30 | 0.4515 | 0.7771 |
| 40 | 0.3660 | 0.7731 |

The highest validation mAP@0.5 was obtained at epoch 22.

## Final Evaluation Results

| Evaluation metric | Result |
| --- | --- |
| Best validation mAP@0.5 | 0.7909 |
| Validation mAP@0.5:0.95 | 0.5129 |
| Test mAP@0.5 | 0.6881 |
| Test mAP@0.5:0.95 | 0.4616 |

## Model Checkpoint

The best checkpoint was successfully saved:

## best_ssd_mobilenet.pth

File size: 9.30 MB.

The checkpoint contains the model state dictionary, class names, epoch information, and validation metrics.

## Test Image Analysis

A separate inference experiment revealed limitations in detecting smaller stationery objects.

At a confidence threshold of 0.30:

- Pencil was detected with 66.96% confidence.

- Pencil sharpener was missed.

- Eraser was missed.


Reducing the confidence threshold produced additional detections:

- Pencil sharpener appeared at 18.50% confidence.

- Eraser appeared at approximately 5.1185.27% confidence.

These confidence values are too low to provide reliable detection without potentially introducing additional false positives.

## 4.2 Experiment 2: YOLO11n – 50 Epochs

## Model Architecture

YOLO11n (You Only Look Once 11 Nano) was selected as a lightweight object detection architecture.

It contains approximately 2.6 million parameters and is designed for efficient inference.

The model was initialized using pretrained YOLO11n weights and fine-tuned using the stationery dataset.

## Training Configuration

| Parameter | Configuration |
| --- | --- |
| Model | YOLO11n |
| Initial weights | yolo11n.pt |
| Platform | Google Colab |
| GPU | NVIDIA Tesla T4 |
| Epochs | 50 |
| Image resolution | 640 × 640 |
| Batch size | 16 |
| Optimizer | AdamW |
| Early stopping patience | 10 |

## Training Progress

Training and validation box loss, classification loss, and distribution focal loss (DFL) decreased during training.

Precision, recall, and mean average precision increased and eventually approached a plateau.

This indicates that the model successfully learned useful visual features from the training dataset.

## Test Set Evaluation


The model was evaluated using the separate test dataset containing 206 images.

| Evaluation metric | Result |
| --- | --- |
| Precision | 0.834 |
| Recall | 0.722 |
| mAP@0.5 | 0.821 |
| mAP@0.5:0.95 | 0.631 |

The precision-recall curve also showed a validation mAP@0.5 value of 0.804.

## Per-Class Analysis

The available report indicates that the model performs particularly well on pencils.

The pencil sharpener remains comparatively difficult to detect.

The confusion matrix reports the following class-identification observations:

| Object | Correct identification |
| --- | --- |
| Pencil | 100% |
| Eraser | 80% |
| Ruler | 76% |
| Pencil sharpener | 67% |

The report also identifies confusion between pencil sharpeners and erasers.

Some background regions were incorrectly classified as pencils.

These observations indicate that object detection performance is not equally distributed across all four classes.

## Confidence Threshold Analysis

The F1-confidence curve indicates an optimal F1 score of approximately 0.75 at a confidence threshold of roughly 0.505.

This threshold represents a balance between precision and recall in the reported experiment.

However, the appropriate threshold for the final packaging application should be determined through actual package-level testing.

## Test Image Observations

The supplied test prediction showed several detection problems:

- 1. A white eraser was incorrectly classified as a pencil sharpener with 0.29 confidence.

- 2. A black pencil sharpener was missed.

- 3. Some objects near image boundaries were missed.


These problems highlight the importance of object visibility, class similarity, and object positioning.

## 4.3 Experiment 3: YOLO11n – 100 Epochs

A separate YOLO11n training experiment was conducted using Kaggle.

This experiment used the same stationery dataset but a different training configuration.

## Training Environment

| Parameter | Configuration |
| --- | --- |
| Platform | Kaggle Notebook |
| GPU | NVIDIA Tesla T4 |
| Available VRAM | 14.9 GB |
| Model | YOLO11n |
| Epochs | 100 |
| Image resolution | 640 × 640 |
| Batch size | 16 |
| Dataset | stationery.zip |

## Validation Results

The model achieved the following validation results:

| Metric | Result |
| --- | --- |
| Precision | 0.924 |
| Recall | 0.765 |
| mAP@0.5 | 0.851 |
| mAP@0.5:0.95 | 0.670 |

The validation dataset contained 111 images and 152 object instances.

## Per-Class Validation Performance

| Class | Images | Instances | Precision Recall |   |   | mAP@0.5 mAP@0.5:0.95 |
| --- | --- | --- | --- | --- | --- | --- |
| Eraser | 13 | 15 | 0.895 | 0.600 | 0.765 | 0.605 |
| Pencil | 88 | 108 | 0.972 | 0.907 | 0.982 | 0.761 |
| Pencil sharpener | 9 | 12 | 0.897 | 0.729 | 0.834 | 0.687 |
| Ruler | 14 | 17 | 0.933 | 0.824 | 0.822 | 0.627 |


## Analysis

The validation results indicate that pencils achieved the strongest detection performance.

The pencil category achieved:

- Precision: 0.972

- Recall: 0.907

- mAP@0.5: 0.982

Erasers had the lowest recall at 0.600.

This means the model struggled to identify a portion of the erasers present in the validation dataset.

Pencil sharpeners and rulers also showed room for improvement.

The results suggest that class imbalance and differences in object appearance may affect detection performance.

## Important Evaluation Distinction

The 0.851 mAP@0.5 result belongs to the validation set of this 100-epoch experiment. It must not be directly treated as a test-set result or combined with the 50-epoch experiment's test metrics.

## 5. Comparative Model Analysis

The three completed experiments provide a useful comparison of model performance.

| Model | Training schedule |   | Evaluation split mAP@0.5 mAP@0.5:0.95 |   |
| --- | --- | --- | --- | --- |
| SSD MobileNetV3- Large | 40 epochs | Test | 0.6881 | 0.4616 |
| YOLO11n | 50 epochs | Test | 0.821 | 0.631 |
| YOLO11n | 100 epochs | Validation | 0.851 | 0.670 |

## Key Findings

## 1. YOLO11n demonstrates stronger detection performance.

Both documented YOLO11n experiments achieved promising results compared with SSD MobileNetV3-Large.

## 2. Small-object detection remains challenging.

Erasers and pencil sharpeners are more difficult to identify consistently.


## 3. Higher training duration alone does not guarantee better generalization.

The 100-epoch experiment's validation score cannot establish that it performs better on unseen test data than the 50-epoch experiment.

## 4. Dataset quality and class distribution matter.

The difference in the number of training examples across classes can influence the model's detection performance.

## Proposed Configuration

| Parameter | Proposed setting |
| --- | --- |
| Model | YOLO11s |
| Image resolution | 800 × 800 |
| Close mosaic | 15 |
| Copy-paste augmentation | 0.1 |

## Reasons for the Upgrade

- 1. Higher input resolution may help preserve small-object details.

- 2. A larger model provides additional model capacity.

- 3. Copy-paste augmentation may improve the representation of underrepresented classes.

- 4. Improved small-object detection may increase eraser and pencil sharpener recall.

Status: YOLO11s is a proposed next experiment. No completed training or evaluation metrics for this model are included in the supplied materials.

## 7. Package Inspection and Inference System

The project's final objective extends beyond detecting individual stationery objects.

The detection model must work together with a rule-based inspection script.

## 7.1 System Workflow

- 1. Capture an image using the overhead camera.

- 2. Load the image into the trained object detection model.

- 3. Predict object classes, bounding boxes, and confidence scores.

- 4. Filter detections using an appropriate confidence threshold.

- 5. Count the objects belonging to each class.

- 6. Compare the counts with the expected package composition.

- 7. Generate the final inspection verdict.


## 7.2 Package Verification Logic

The expected package requirements are:

| Class | Required count |
| --- | --- |
| Pencil | 2 |
| Eraser | 1 |
| Ruler | 1 |
| Pencil sharpener | Optional |

The inspection logic should verify all mandatory quantities.

If all requirements are satisfied, the system produces:

## PACKAGE COMPLETE

Otherwise, it produces:

## PACKAGE NEEDS REVIEW

The supplied project documentation describes a predict.py script that loads trained best.pt weights, performs inference, counts detected objects, and generates the package inspection verdict.

## 7.3 Important Practical Consideration

A high object-detection mAP does not automatically guarantee reliable package inspection.

For example, if an eraser is present but missed by the model, the system may incorrectly identify the package as incomplete.

Therefore, the final inspection system must be tested using images of actual assembled stationery packages rather than relying exclusively on individual stationery images.

## 8. Limitations

The experiments revealed several limitations.

## 8.1 False Negative Detections

YOLO11n achieved a test recall of 0.722 in the 50-epoch experiment.

This means some objects were not detected.

In practical packaging inspection, this can result in unnecessary rejection or manual review.

## 8.2 Class Imbalance

Pencils dominate the dataset.

The eraser and pencil sharpener categories have fewer examples, which may contribute to their comparatively weaker detection performance.


## 8.3 Similar Object Appearance

Erasers and pencil sharpeners may have similar visual characteristics in some images. This can lead to incorrect classification.

- 8.4 Individual Images Versus Actual Packages

The dataset primarily contains individual stationery object images. The final application, however, requires inspecting multiple objects together inside a package. The difference between these environments may affect actual performance.

- 8.5 Small-Object Detection

The SSD experiment demonstrated that small objects can be difficult to detect at lower input resolutions. Although YOLO11n improves the results, further testing is necessary.

## 9. Future Work

The following improvements are recommended for the next development stage.

- 9.1 Train YOLO11s

Implement the proposed YOLO11s experiment with 800 × 800 input resolution and the specified augmentation settings. Compare it against the existing YOLO11n baseline.

## 9.2 Improve Dataset Balance

Collect additional labeled images for erasers, pencil sharpeners, and rulers.

## 9.3 Create a Package-Level Dataset

Capture actual stationery packages containing multiple objects. Include both complete and incomplete packages. This will help evaluate the complete inspection system.

## 9.4 Improve Detection Reliability

Experiment with confidence thresholds and inspect false-positive and false-negative detections.

## 9.5 Optimize Inference

Evaluate inference speed, model size, and resource requirements for deployment.

## 9.6 Final System Validation

Test the complete pipeline under different lighting conditions, object arrangements, and package configurations. Measure package-level accuracy in addition to object-detection mAP.


**Conclusion**

This project investigated deep learning-based object detection for automated stationery packaging inspection.

Three completed model experiments were documented:

- SSD MobileNetV3-Large (SSDLite320)

- YOLO11n (50 epochs)

- YOLO11n (100 epochs)

The SSD experiment established a lightweight baseline but revealed difficulties in detecting smaller objects.

The 50-epoch YOLO11n experiment achieved a test mAP@0.5 of 0.821 and a test mAP@0.5:0.95 of 0.631.

The separate 100-epoch YOLO11n experiment achieved a validation mAP@0.5 of 0.851 and a validation mAP@0.5:0.95 of 0.670.

Overall, YOLO11n demonstrated promising object-detection performance. However, further improvement is necessary to address class imbalance, missed detections, and the difference between individual-object images and actual packaged products.
