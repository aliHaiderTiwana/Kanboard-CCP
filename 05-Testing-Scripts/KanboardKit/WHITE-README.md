# Coverage report recovery
Apply this update in the existing KanboardKit folder. Back up core.py and structural.py first. Leave the installed non-functional fix in place. The update does not replace workflows.py or selfcheck.py.

    sudo -v
    python3 03_retry_coverage.py

The retry finds the most recent original white phase and checks the build, Docker image, source change list, PHP and PHPUnit versions. It carries forward the seven WB records and the two measurements with original row times and a source reference. It retains the original blocked incident in the unmodified source folder. The new coverage-retry folder is a continuation of the white phase. Keep both folders for review. If the source or image changed, or files are missing, use python3 03_white_box.py to run only the updated white phase from scratch.

A successful retry ends with REPORT READY and a path to coverage/index.html. COV.xml contains the repeated upstream PHPUnit tests, and clover.xml contains the line data. The retry uses a process-only 512 MiB PHP memory setting and omits the expensive additional full-class path pass. It does not change the seven controlled method probes or recalculate their original Xdebug metrics. Neither mapped source groups nor branch blocks establish full path coverage. The eight upstream tests are repeats, not eight extra unique tests.

If the retry is blocked, inspect COV.log and diagnostic.txt when present in the new folder. The runner now preserves missing, empty and malformed XML incidents instead of letting a parser exception hide the original cause.

ST-08 is separate from the coverage incident. SR-01-review.md is a suggested issue draft for the student course repository. It has not been filed. Validate the other checklist items separately.
