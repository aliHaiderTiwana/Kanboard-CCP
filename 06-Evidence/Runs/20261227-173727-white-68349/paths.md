# Structural specification
Selected because saving a status can enqueue an event, and subtask updates can change both ownership and timer state. Confirm against the numbered sources from the static run. Nodes correspond to the DOT sources and SVG diagrams. Each has one connected component.

* TaskStatusModel.changeStatus, source lines 105–125 in the initial listing. V = 9 − 8 + 2 = 3. B is existence and E is update success.
* SubtaskStatusModel.toggleStatus, lines 53–72. V = 13 − 11 + 2 = 4. D and E model short-circuit AND separately. H models the conditional return.

| Case | Independent path | Expected outcome |
|---|---|---|
| WB-01 | A B C H | Missing task returns false without a write |
| WB-02 | A B D E G H | Failed write returns false without an event |
| WB-03 | A B D E F G H | Successful save queues exactly one event |
| WB-04 | A B C D G H I K | Existing owner, 0 → 1, session query skipped |
| WB-05 | A B C D E F G H I K | Unassigned and signed in, 1 → 2, assign 17 |
| WB-06 | A B C D E G H I K | Unassigned and signed out, 2 → 0, no assignment |
| WB-07 | A B C D G H J K | Existing owner, failed update returns false |

WB uses real classes with controlled Pimple dependencies and reflection for the private method. The gate outcomes and side effects are verified independently of the upstream PHPUnit rerun. Do not add those repeated tests to unit totals. Method Xdebug JSON counts executable lines, branch blocks and runtime paths. The HTML and Clover files cover both entire classes under upstream tests only. Their scopes differ. Xdebug executable lines are not a literal count of statements.

For manual source-statement coverage use this counting rule: count each executed decision and each complete assignment, expression or return once. Exclude braces and continuation lines. Check source line numbers before using. Task: 107 (condition), 108 (return), 111–118 (one write), 120 (condition), 121 (event), 124 (return). Subtask: 55, 56, 58–62, 64, 65, 66, 69, 71. Map Xdebug evidence to these six and eight groups. Report missing evidence separately. The decision outcome denominator is four for task and six for subtask. Code changes require a fresh mapping.
