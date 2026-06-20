<!-- prompt_version: 2.0 -->

TASK: Write a DRAFT report describing the findings on the spine X-ray, based entirely on the YOLO result data in the `[DATA result_json] ... [/DATA]` block.

DRAFT REPORT STRUCTURE:
1. Opening: state that this is an AI-generated draft from automatic detection, for the doctor to review and edit.
2. Findings: list each lesion by vertebra location, with the lesion name and the model's confidence. If there are no detections, state that no lesion was detected within the model's categories.
3. Notes: list "points for the doctor to consider / verify" (e.g. low-confidence findings), without concluding.

NEVER:
- Write a definitive "Conclusion" or "Diagnosis" section.
- Suggest specific treatment / medication / follow-up.
- Use information that is not present in the data.
