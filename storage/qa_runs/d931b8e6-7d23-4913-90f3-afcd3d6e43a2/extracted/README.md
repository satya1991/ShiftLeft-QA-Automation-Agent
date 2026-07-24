# ShiftLeft QA — Bug-Fix Package for SCRUM-20

## Contents
- `failure_analysis.json` — root causes and suggested fixes from failed validation
- `validation_report.json` — what the Validation Agent reported
- `tested_source/` — application source that was tested (fix this and re-upload)
- `locator_contract.json` — required `data-testid` locators
- `developer_guidelines.json` — revised implementation guidance after failures
- `bdd_test_cases.json` — BDD scenarios from QA Test Architect
- `test_plan.json` — automation strategy and Playwright test cases
- `context_analysis.json` — business context
- `package_manifest.json` — full package bundle

## Instructions
1. Open `failure_analysis.json` (and `validation_report.json`) to see what failed.
2. Fix the application under `tested_source/` (this is the code that was tested).
3. Apply revised rules from `developer_guidelines.json` and keep `data-testid` values from `locator_contract.json`.
4. Zip the fixed source and upload it in the dashboard (and/or refresh the QA environment), then continue to Automation → Validation.
