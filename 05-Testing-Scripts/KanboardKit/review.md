# Static review • Kanboard v1.2.60
Scope: compare the numbered files saved by static.py, SRS 1.0 and the configured test suites. Automated checks only establish syntax, marker presence and configuration. Review these candidates manually before filing.

| ID | Artifact and criterion | Inspection and follow-up |
|---|---|---|
| SR-01 | SRS FR-53, reproducibility | A validly formed request that fails to save is unspecified. Define a controlled persistence failure and verify no row exists. Missing parameters alone exercise validation. |
| SR-02 | SRS FR-12, boundary | The two-card threshold is defined but behavior above it needs clarification. Record what happens at three without assuming a hard cap. |
| SR-03 | TaskStatusModel.close and changeStatus, atomicity | closeAll precedes the parent update in the supplied source. Inspect caller transactions before inferring a possible partial update. A forced failure in changeStatus alone does not establish a defect. |
| SR-04 | SubtaskStatusModel.toggleStatus, input contract | getById is followed by field access. Inspect upstream guards for a missing ID and record file/line evidence. Check that integer 0 is distinguished from false. |
| SR-05 | Schema | Inspect the applicable SQLite migration, identify task primary key, project reference and subtask link. Check constraints and document file, line, actual observation and recommendation. |

Record outcome, date, reviewer, severity, priority and source evidence for each confirmed finding. GitHub Issues should be in the course repository only.
