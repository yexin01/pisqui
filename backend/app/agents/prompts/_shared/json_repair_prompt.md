# JSON Repair Prompt

You previously produced a JSON output that failed validation.

## Your Task

Fix the JSON so it passes validation. Return ONLY the corrected JSON — no prose, no markdown fences, no explanation.

## Validation Errors

{{ERRORS}}

## Required Top-Level Keys

{{REQUIRED_KEYS}}

## Your Previous Output

{{PREVIOUS_OUTPUT}}

## Rules

1. Return ONLY valid JSON.
2. Ensure all required top-level keys are present.
3. Match the expected types for each key.
4. Do not add extra keys not in the schema.
5. If you cannot determine a value, use an empty string "" or empty array [].
