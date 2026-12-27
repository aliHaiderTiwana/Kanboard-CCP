# Kanboard v1.2.60 software testing project

Namal University, Mianwali — Department of Computer Science  
CSC-422 Software Testing, Semester 7, Batch 2023–2027  
CCP package 1.0, 27 December 2026

- Abdullah, NUM-BSCS-2023-30
- Ali Haider, NUM-BSCS-2023-41

Kanboard is an open-source PHP task board with project roles, cards, subtasks, a JSON-RPC API and persistent data. This assessment uses a Linux and SQLite profile. [Source at the tested release](https://github.com/kanboard/kanboard/tree/v1.2.60).

[Project proposal](01-Project/Kanboard_Proposal.pdf) and [product SRS](02-Requirements/Kanboard_SRS.pdf). The report references the original 1.0 baseline. The product edition retains the same requirements and removes academic identifiers.

## Review without running tests

Extract the entire directory, then open [index.html](index.html) locally. Use the case and status filters. Select a case ID to view its original record. The Run CSV link gives its context. Read the [PDF](03-Report/Kanboard_CCP_Report.pdf) or edit the [Word report](03-Report/Kanboard_CCP_Report.docx). Refresh the Word table of contents after changing the layout.

| Directory | Purpose |
| --- | --- |
| 01-Project | Project profile, approval context and source reference |
| 02-Requirements | Product SRS 1.1 with the same IDs as the 1.0 testing baseline in PDF and Word |
| 03-Report | Consolidated plan, specification, readiness, execution logs, incidents and completion report |
| 04-Records | Execution log, full traceability, browser statement, incident records and all attempts |
| 05-Testing-Scripts | Course runner, subsequent coverage and fixture changes, and utilities |
| 06-Evidence | Original run folders, setup records, terminal outputs and screenshot register |
| 07-Coverage | Method graphs and links to the class and method coverage outputs |

The register preserves 81 PASS, one FAIL and three REVIEW records. The 85 checks include six Firefox rows from an unfinished browser run. Chrome observations are separate tester testimony. The earlier checkpoint excludes those Firefox records. Recoveries, repeated unit methods and measurement rows remain in their original locations. The package excludes two profiles with visible email addresses. Original status files and screenshots may show local paths and test usernames. Check course access permissions before distributing the archive.

## Review incidents

Open [the local issue tracker](04-Records/Incidents.html). Five records remain open and two setup failures were recovered. Use the reviewer, status and notes fields and export the review JSON before changing machines. The tracker works locally. Individual issue texts are in 04-Records/Issues for use with a course GitHub tracker. Preserve original statuses and add links to later fixes and retests. The proposal in 01-Project is a newly prepared copy. Retain any signed original separately.

## Demonstrate the application on Linux

Use the existing local kanboard-ccp instance if available. On a fresh host with Docker installed, the following creates a separate demonstration instance and a new volume. Choose a free local port if 8080 is occupied. Set up the initial administrator following the project instructions and keep the fixture on loopback. Avoid publishing personal credentials, session data or live databases.

~~~bash
sudo docker run -d --name kanboard-ccp-demo -p 127.0.0.1:8080:80 -v kanboard_ccp_demo:/var/www/app/data kanboard/kanboard:v1.2.60
sudo docker ps --filter name=kanboard-ccp-demo
~~~

Open http://127.0.0.1:8080. On a new demo volume create a disposable project and member and viewer roles. Add a Review card, assign it, move it to Ready, create subtasks and close the parent. Reopen the card, compare its child states and demonstrate viewer restrictions in a separate session. For a threshold demonstration use a dedicated test project and follow Section 5.4. An empty volume has none of the historical cards.

## Reproduce the automated workflow

Use Python 3.10 or newer, Git, Docker and the course kanboard-testing image with PHP 8.4 CLI, Composer 2, SQLite, the application dependencies and Xdebug 3.5.3. The historical image ID and extensions are in the archived environment.json files. The original local image is not distributed. Dockerfile.testing is a replacement recipe for a new host. Its build was not exercised while assembling this package. Verify versions on any rebuild.

Work on an extracted copy. Start from its Kanboard-CCP root. Use an empty sibling location for the checkout. Skip the clone if a clean kanboard-test checkout already exists. Skip the image build if the original course image is available.

~~~bash
export KB_ROOT="$(dirname "$PWD")"
git clone --branch v1.2.60 --depth 1 https://github.com/kanboard/kanboard.git "$KB_ROOT/kanboard-test"
git -C "$KB_ROOT/kanboard-test" rev-parse HEAD
sudo docker build -t kanboard-testing -f 05-Testing-Scripts/Dockerfile.testing 05-Testing-Scripts
sudo docker run --rm --user "$(id -u):$(id -g)" -e COMPOSER_HOME=/tmp/composer -v "$KB_ROOT/kanboard-test:/app" -w /app kanboard-testing composer install --no-interaction --prefer-dist
cd 05-Testing-Scripts/KanboardKit
sudo -v
python3 01_static.py
python3 02_unit.py
python3 03_white_box.py
python3 04_black_box.py
python3 05_integration.py
python3 06_system.py
python3 07_non_functional.py
python3 08_regression.py
~~~

Expected source revision 07779a0cd9b6e087839e807f960b8a5a0b3a1866. The harness mounts source read-only and runs automated checks on disposable copies with networking disabled. The reproduction kit combines the course runner and its later patches. The historical archive contained evidence only. The offline selfcheck.py checks the runner with synthetic fixtures and creates no SUT evidence.

Guided procedures 09–12 accept observations from real local browser sessions. The initial 11_compatibility.py prompts for Firefox and Chromium as specified in the SRS. To record the Chrome substitution separately, use ../Resume_Chrome.py with six Firefox rows on a working copy. Preserve each browser's own observations. The utility ../CCP_Status.py reads completed summaries only. Script 13 requires a specific fix, and 14 is optional. Check the operator notes in KanboardKit/README.md. A rerun creates new timestamped results. The consolidated log is a snapshot and must be revised separately after new execution.

## Submission

The report is prepared for QOBE. Keep the approved proposal, source reference, README, evidence and issue trail in the course repository. No repository publication or QOBE submission is implied. Run the following inside the original extracted directory to verify file integrity.

~~~bash
sha256sum -c MANIFEST.sha256
~~~
