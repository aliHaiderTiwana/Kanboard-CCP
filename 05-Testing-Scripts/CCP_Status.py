#!/usr/bin/env python3
"""Read existing KanboardKit results. No Docker, network, or new tests."""
from collections import Counter
from pathlib import Path
import csv,json,os,sys
from datetime import datetime

BASE=Path(os.environ.get('KB_ROOT','~/sem7/St-lab/st-project')).expanduser()
RUNS=BASE/'Kanboard-CCP'/'06-Evidence'/'Runs'
PHASES='static unit white black integration system nonfunctional regression boundary acceptance compatibility authorization retest upstream'.split()

def report(root):
    lines=['Kanboard CCP | Latest recorded run of each phase',
           'PASS / FAIL / BLOCKED / NOT EXECUTED / REVIEW / MEASURED',
           'Report rows are checks. No total combines phases.']
    files={}
    for path in sorted(root.glob('*/summary.json')):
        try:
            obj=json.loads(path.read_text())
            files[obj['phase']]=path.parent
        except (KeyError,ValueError,OSError): continue
    for index,name in enumerate(PHASES,1):
        label=f'{index:02d} {name:16s}'
        if name not in files:
            lines.append(label+' No saved phase report'+(' (conditional)' if name=='retest' else ' (optional)' if name=='upstream' else ''))
            continue
        folder=files[name]
        try:
            with (folder/'execution.csv').open(encoding='utf-8-sig',newline='') as f:
                records=list(csv.DictReader(f))
            rows=[x for x in records if not x['id'].startswith('COV-')]
            total=Counter(row['status'] for row in rows)
            nums=' / '.join(str(total[st]) for st in ('PASS','FAIL','BLOCKED','NOT EXECUTED','REVIEW','MEASURED'))
            lines.append(f'{label} {nums}  {folder.name}')
            follow=[x['id']+'='+x['status'] for x in records if x['status'] not in ('PASS','MEASURED')]
            if follow:lines.append('   Inspect: '+', '.join(follow))
            if name=='white':
                lines.append('   Repeated PHPUnit coverage checks excluded: '+str(len(records)-len(rows)))
                for model in ('task','subtask'):
                    metrics=folder/(model+'-coverage.json')
                    if not metrics.exists():
                        lines.append('   '+model+': no coverage file');continue
                    data=json.loads(metrics.read_text())
                    mapped=data.get('source_mapping',{}).get('source_statement_coverage_percent')
                    lines.append(f'   {model} mapped statement groups: '+('unavailable' if mapped is None else str(mapped)+'%')+' | '+str(data.get('totals',{})))
            if name=='nonfunctional' and (folder/'fixture.json').is_file():
                lines.append('   Scope: '+str(json.loads((folder/'fixture.json').read_text()).get('assignment_scope')))
        except (KeyError,ValueError,OSError) as exc:
            lines.append(f'{label} Incomplete report: {type(exc).__name__}')
    lines.extend(['','Only completed runner logs are read. Direct PHPUnit runs, screenshots and manual work outside the kit need separate review.','No saved report does not prove an activity was skipped. No source data or raw HTTP logs are copied.'])
    return '\n'.join(lines)

if __name__=='__main__':
    root=Path(sys.argv[1]).expanduser() if len(sys.argv)>1 else RUNS
    if not root.exists(): sys.exit('Missing Runs directory: '+str(root))
    result=report(root)
    output=root.parent/('CCP-status-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.txt')
    output.write_text(result+'\n',encoding='utf-8')
    print(result);print('\nShare this text file:',output)
