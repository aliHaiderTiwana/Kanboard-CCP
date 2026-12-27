#!/usr/bin/env python3
"""Resume an interrupted white-box report; never reclassify original observations."""
import csv
import json
import shutil
import sys
import traceback
from pathlib import Path
from core import Run, OUT, sandbox, dump, csvout
from structural import supplementary_coverage

REQUIRED = {f'WB-{i:02}' for i in range(1,8)} | {'MEASURE-task','MEASURE-subtask'}

def locate():
    for root in sorted(OUT.glob('*-white-*'), reverse=True):
        if (root/'continuation.json').exists():continue
        if not (root/'execution.csv').is_file():continue
        with (root/'execution.csv').open(encoding='utf-8-sig',newline='') as h:
            rows=list(csv.DictReader(h))
        if {x['id'] for x in rows} >= REQUIRED:
            return root,rows
    raise ValueError('Original structural evidence is unavailable. Run python3 03_white_box.py instead.')

def resume(r,previous,rows):
    old=json.loads((previous/'environment.json').read_text())
    current=json.loads((r.out/'environment.json').read_text())
    for key in ('tag','commit','changes','image','php','phpunit'):
        if not old.get(key) and key!='changes':
            raise ValueError('Missing environment field: '+key)
        if old.get(key)!=current.get(key):
            raise ValueError('Different '+key+' detected. Run python3 03_white_box.py for fresh measurements.')
    prev=[x for x in rows if x['id'] in REQUIRED]
    if len(prev)!=9 or {x['id'] for x in prev}!=REQUIRED:
        raise ValueError('Missing or duplicated structural rows.')
    if any(x['status'] not in ('PASS','FAIL','MEASURED') for x in prev):
        raise ValueError('Unfinished probes. Run python3 03_white_box.py instead.')
    # Link/copy the existing evidence without altering its values or timestamps.
    tocopy={'task-coverage.json','subtask-coverage.json','Task.svg','Subtask.svg','paths.md'}
    tocopy.update(x['evidence'] for x in prev)
    tocopy.update(x.name for x in previous.glob('WB-*-xdebug.json'))
    for name in tocopy:
        if not name or Path(name).name!=name or not (previous/name).is_file():
            raise ValueError('Original evidence missing: '+name)
    for name in tocopy:shutil.copy2(previous/name,r.out/name)
    for x in prev:
        x=dict(x)
        x['procedure']='Earlier run '+previous.name+' | '+x['procedure']
        r.rows.append(x)
    csvout(r.out/'execution.csv',r.fields,r.rows)
    pointer={'original_run':previous.name,'original_report':'../'+previous.name+'/index.html',
             'source_rows':sorted(REQUIRED),'original_runner_incidents':[x for x in rows if x['status']=='BLOCKED'],
             'scope':'Only the PHPUnit class line report is retried. Structural measurements retain the original run time. Do not add repeated tests to totals.'}
    dump(r.out/'continuation.json',pointer)
    print('Reusing seven original structural cases and two method measurements from',previous.name)

def main():
    try: previous,rows=locate()
    except (ValueError, OSError) as err:
        print(err);return 2
    r=Run('coverage-retry')
    try:
        with sandbox(r) as lab:
            resume(r,previous,rows)
            # Only complete continuations appear as the latest white-box phase.
            r.phase='white'
            supplementary_coverage(r,lab)
    except Exception as exc:
        (r.out/'diagnostic.txt').write_text(traceback.format_exc())
        r.block('ENV-report',str(exc))
    rc=r.finish()
    if rc==0:
        print('REPORT READY:',r.out/'coverage/index.html')
        print('The 8 COV tests repeat unit tests. Only 7 WB cases are structural.')
        print('Keep the original evidence folder and this continuation together.')
    else:print('Check the messages above, COV.log and diagnostic.txt if present.')
    return 2 if rc else 0
if __name__=='__main__':sys.exit(main())
