#!/usr/bin/env python3
"""Run one testing activity, or the automated sequence."""
import argparse, os, sys, traceback, re
from pathlib import Path
from datetime import datetime
from collections import Counter
from core import Run, sandbox, OUT, SRC, csvout, dump, now
from structural import static, unit, white
from workflows import black, integration, upstream, system, nonfunctional, regression
from guided import guided

AUTO={'static':static,'unit':unit,'white':white,'black':black,'integration':integration,
      'system':system,'nonfunctional':nonfunctional,'regression':regression}
MANUAL=['boundary','acceptance','compatibility','authorization','retest']
def one(name):
    r=Run(name)
    try:
        if name in MANUAL:guided(r,name)
        else:
            with sandbox(r) as lab:
                (upstream if name=='upstream' else AUTO[name])(r,lab)
    except Exception as exc:
        (r.out/'diagnostic.txt').write_text(traceback.format_exc())
        r.block('ENV-'+name,str(exc) or type(exc).__name__)
    if not r.rows:r.block('EMPTY','No checks returned')
    r.finish()
    return r
def summarize(runs):
    report=Run('combined')
    for run in runs:
        for original in run.rows:
            row=original.copy()
            row['evidence']='../'+run.out.name+'/'+row['evidence']
            report.rows.append(row)
    report.finish()
    print('Combined report counts include repeats, review items and measurements. Use quality.md for distinct case totals.')
    rows=[x for x in report.rows if not x['id'].startswith(('COV-','MEASURE-','ENV-')) and x['status'] in ['PASS','FAIL','BLOCKED','NOT EXECUTED']]
    counts=Counter(r['status'] for r in rows)
    n=counts['PASS']+counts['FAIL']
    linked=sorted({key for row in rows if row['status'] in ('PASS','FAIL') and row['technique']!='PHPUnit' for key in re.findall(r'FR-\d+',row['requirement'])})
    rate=f"{100*counts['PASS']/n:.1f}%" if n else 'No completed cases'
    lines=['# Execution checkpoint',now(),'','Completed phase logs: '+', '.join(x.phase for x in runs),
        'Recorded checks excluding measurements, repeated coverage suite and setup errors: '+str(dict(counts)),
        'Passes / (passes + failures) for these recorded checks: '+rate,
        'FRs with at least one directly mapped executed check (partial exercise only): '+', '.join(linked),
        'An FR link is not full acceptance. Do not infer full SRS coverage. PHPUnit mappings are suite context only.',
        'Cases after a blocked phase may be absent. Count them against your plan separately.',
        'Review incidents.md, individual execution.csv files and coverage reports before deciding quality.',
        'Manual UI observations, UAT and defect triage are required separately. Do not treat this as sign-off.']
    (report.out/'quality.md').write_text('\n\n'.join(lines))
    return report
def main(name=None):
    if not name:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument('phase',choices=['all','upstream',*AUTO,*MANUAL])
        name=parser.parse_args().phase
    if name=='all' and not (SRC/'vendor/bin/phpunit').is_file():
        print('Cannot find',SRC/'vendor/bin/phpunit','Set KB_ROOT to the parent of kanboard-test.');return 2
    runs=[]
    for phase in (AUTO if name=='all' else [name]):
        print('\n>>>',phase.upper(),flush=True)
        run=one(phase);runs.append(run)
        if name=='all' and len(run.rows)==1 and run.rows[0]['id']=='ENV-static':
            print('Fix the environment first.');break
    if name=='all':summarize(runs)
    return 2 if any(row['status'] in ['FAIL','BLOCKED','NOT EXECUTED'] for r in runs for row in r.rows) else 0
if __name__=='__main__':sys.exit(main())
