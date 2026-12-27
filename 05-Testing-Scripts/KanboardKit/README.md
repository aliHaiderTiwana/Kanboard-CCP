# Kanboard testing kit • CSC-422
Namal University, Mianwali • Semester 7 • Abdullah (NUM-BSCS-2023-30) and Ali Haider (NUM-BSCS-2023-41).
Testing target: [Kanboard v1.2.60](https://github.com/kanboard/kanboard/tree/v1.2.60), a PHP application for boards, tasks and subtasks. This kit tests selected workflows. It does not establish full coverage of all 58 functional requirements.

## Quick run on the existing Linux setup
Use the existing Composer-installed kanboard-test worktree and kanboard-testing Docker image. No Python packages, new PHP installation or Docker rebuild are required. Use normal user Python 3.10+ and authorize Docker if prompted. Unzip the complete kit, keeping the support subdirectory.

    cd ~/sem7/St-lab/st-project
    mkdir -p Kanboard-CCP/05-Testing-Scripts
    unzip ~/Downloads/KanboardKit.zip -d Kanboard-CCP/05-Testing-Scripts
    cd Kanboard-CCP/05-Testing-Scripts/KanboardKit
    sudo -v
    python3 run.py all

If the project moves, set KB_ROOT to the absolute directory that contains both kanboard-test and Kanboard-CCP. The runner does not depend on the current working directory. Do not run Python with sudo. Optional offline check: python3 selfcheck.py. Its synthetic checks use temporary directories and do not count as Kanboard results.

## One phase at a time
The first eight run sequentially with run.py all. Every numbered script can be run separately, e.g. python3 03_white_box.py. A new run does not overwrite earlier results.

|Script|Activity|What to inspect|
|---|---|---|
|01_static.py|PHP syntax, source markers, XML configuration, schema inventory, guided review|Numbered source and review.md. Follow up candidate issues manually.|
|02_unit.py|Upstream TaskStatusModel and SubtaskStatusModel suites via PHPUnit|UT1 and UT2 logs and JUnit XML|
|03_white_box.py|Seven custom basis paths in the actual methods, then upstream tests with Xdebug|paths.md, two SVG control-flow graphs, WB JSON, task-coverage.json, subtask-coverage.json, coverage/index.html, clover.xml|
|04_black_box.py|21 functional checks via JSON-RPC, including a decision table, equivalence classes and state transitions|api-trace.json and execution.csv. Test expectations above the manual are proposals.|
|05_integration.py|Real API → application → SQLite, independent PDO reads and integrity check|SQLite JSON snapshots and request trace|
|06_system.py|Real HTTP login form, cookie session, API task changes and rendered board checks|Status logs and matched board text. HTML client, no browser JavaScript.|
|07_non_functional.py|50 records across three controlled test-container restarts and a supplemental request benchmark|Snapshots, read-times-ms.json and execution.csv|
|08_regression.py|Move, close and reopen workflow|Repeat on an approved changed build before claiming fix verification.|
|09_boundary.py|Guided check at one, two and three cards with a two-card warning threshold|Record actual UI warnings. The third check is exploratory.|
|10_acceptance.py|Guided acceptance workflow with seven observations|Representative user should confirm acceptance. Label a solo classroom simulation honestly.|
|11_compatibility.py|Guided NFR-05, six operations per browser|Record Firefox and Chromium versions, screenshots and observations.|
|12_authorization.py|Guided NFR-03, five edit and five move attempts with a viewer|Compare the state with a separate manager session. UI evidence alone cannot certify server enforcement.|
|13_retest.py|Guided retesting, only if a fix is available|Link issue, build and original steps. Follow with regression.|
|14_upstream_integration.py|Optional advanced upstream TaskProcedure and SubtaskProcedure PHPUnit suites|Separate environment. Check runner requirements before treating an infrastructure error as a defect.|

## Isolation and fixtures
The scripts mount the tagged source read-only and copy the code, tests and installed vendor files into a temporary container. No published ports, external network or user database. The fresh SQLite test database lives only in the temporary copy. Local PHP on loopback serves JSON-RPC and HTML. The integration config is adapted inside that copy to port 8088. No changes to the project’s live database are needed. The sample login and API token are for that isolated fixture only. The Docker process uses your UID and GID. For a manual check use a disposable project and test accounts at http://localhost:8080. Manual scripts log your observations. They do not control the browser.

All eight phases use separate containers. Restart tests keep the same temporary container, so they do not prove volume recovery after deletion. After an interrupted run, inspect sudo docker ps -a for a leftover ccp-... container. Remove only the specific temporary container after verifying its name. Never remove kanboard-ccp or its data volume.

## Evidence and interpretation
Look in Kanboard-CCP/06-Evidence/Runs. Each run has a timestamp and unique ID. Open index.html, execution.csv and traceability.csv. Keep the whole Runs directory together because the combined report links to individual folders. The combined folder is created only by run.py all. Manual activities have separate reports. Submit the relevant logs, source snippets and screenshots after reviewing for private data. Log IDs, dates, evidence and issue links. The supplied original-unit-output.txt is the student's earlier terminal excerpt with the host prompt shortened, not a new run.

- PASS and FAIL are observations. BLOCKED means a prerequisite or runner failed. NOT EXECUTED is a skipped check. REVIEW needs a human decision. MEASURED is a metric. A script exit code of 0 does not resolve review items. Code 2 flags failures, blocked or skipped checks.
- Stop and inspect diagnostic.txt and server.log for setup errors. Start with python3 02_unit.py to isolate a problem. If a PHP suite stops early, unlisted tests remain unexecuted. Confirm the source tag and vendor/bin/phpunit. If Docker requires privileges, run sudo -v again.
- The combined quality checkpoint excludes repeat coverage cases. Do not sum isolated runs or use the unit runner's 100% progress display as code coverage. Report provided measurements separately. Review the mapped source groups against numbered lines. Unknown values require inspection. No coverage number is claimed in advance.
- NFR-02 compares 50 persisted task records across three restarts. PERF-01 is an additional proposed single-client local benchmark (30 reads, nearest-rank p95 <= 500 ms). It cannot be reported as NFR-01, which specifies concurrent board requests. Run 11_compatibility.py as the second SRS quality characteristic.
- Review failed checks and create confirmed issues in your own GitHub course repository. Include steps, build, expected and actual results, severity, priority, status and evidence. Confirm with independent reproduction. incidents.md is a draft, not a live issue tracker. No submissions or network posts are automated.
- The course also requires approved proposal, test plan, specification and traceability, test data/environment, execution log, tracked incidents and a completion report. The generated evidence supports these records. Discuss blocked cases, remaining risks and deviations in the final evaluation.

## Implementation references
- https://docs.kanboard.org/v1/api/task_procedures/
- https://docs.kanboard.org/v1/api/subtask_procedures/
- https://docs.kanboard.org/v1/api/authentication/
- https://docs.kanboard.org/v1/admin/config/
- https://docs.phpunit.de/en/12.5/cli-options.html
- Student-derived Kanboard SRS 1.0, especially FR-01, FR-09, FR-11/12, FR-17, FR-28/29, FR-31/32/33, FR-38, FR-51/52/54/55/56 and NFR-02/03/05.
