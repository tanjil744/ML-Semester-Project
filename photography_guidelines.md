# Package photography guidelines

This new collection supplements the existing grouped stationery release. It
does not replace or change that release. Everyone in the group contributes
photos; Member 1 coordinates collection, labeling, review, and handoff.

## Kit and labels

A complete kit contains **2 pencils, 1 eraser, and 1 ruler**. Use pencils,
not pens. The current four-class detector also recognizes pencil sharpeners,
which are optional and do not make a kit overfilled by themselves.

| Class ID | Label |
| --- | --- |
| 0 | eraser |
| 1 | pencil |
| 2 | pencil sharpener |
| 3 | ruler |

Keep all four labels in the annotation tool, even if a photo contains no
sharpener. Do not create new classes such as correct, missing, or extra.

## Taking each photo

1. Use an open shallow box or tray. Show the entire inside of one package.
2. Point the phone straight down. Keep the photo sharp and reasonably lit.
3. Keep every object fully visible, inside the package, and separated.
4. Keep hands, unrelated stationery, and distracting objects out of frame.
5. Avoid glare, strong shadows, motion blur, and overlapping or clipped items.
6. Save a real JPEG or PNG. Changing a file extension does not convert a photo.
7. Take distinct arrangements. Do not fill the dataset with repeated frames.
8. Record the actual photographer, capture date, and session ID.

Keep the initial view top-down. Vary placement and orientation, then collect
additional sessions with different lighting, backgrounds, package interiors,
and stationery appearance. Record these conditions instead of hiding failures.

## Capture groups and evaluation

- A session is a real capture occasion using a particular setup. The planned
  IDs S01-S04 must be updated if the actual collection differs.
- Keep repeated shots, near-identical arrangements, and transformations of
  one source photo together. A new filename or date is not proof of independence.
- S01 is the development pilot. It may be used for debugging, checking model
  errors, or later training; once used this way, it cannot become final test data.
- Reserve S02-S04 for an initial final-test collection. They must use new
  arrangements and separately recorded sessions, ideally involving other
  group members or different kit appearances.
- Member 4 evaluates final-test photos only after the model and inspection
  thresholds are fixed. If those photos are used to improve the model, reserve
  a new untouched test collection and document the change.
- This small initial benchmark is not an accuracy guarantee. Expand coverage
  according to errors and available time, and report the actual sample size.

## Annotation and review

- Draw one tight rectangular box around every visible target object.
- Label extra objects too; labels describe the photograph, not the packing list.
- Do not draw one shared box around both pencils.
- Check the object class visually, not just the number of boxes.
- Another group member reviews every new image and label before approval.
- Match the manifest to the actual contents. Prefilled counts are a capture plan,
  not observed ground truth until people verify them.
- Record reviewer name and approved status only after review is complete.

## Current scope

The pilot uses the three required classes. A sharpener, if visible, must still
receive class 2 and be counted in the manifest. Do not claim this four-class
model detects arbitrary unexpected items such as scissors.
