from core import MODELS, dump, junit
import re,json,shutil
from collections import defaultdict
from pathlib import Path

def static(r,l):
    for i,m in enumerate(MODELS,1):
        f='app/Model/'+m+'.php'
        s=l.exec('cat',f).stdout
        (r.out/(m+'.txt')).write_text(''.join(f'{n:4}  {x}\n' for n,x in enumerate(s.splitlines(),1)))
        lint=l.exec('php','-l',f,check=False)
        r.record('ST-0'+str(i),'Code','PHP lint','Parse '+f,'Syntax accepted',lint.stdout+lint.stderr,'PASS' if lint.returncode==0 else 'FAIL')
        checks=(['taskFinderModel->exists','if ($result)','queueManager->push'] if i==1 else ['% 3','userSession->isLogged','toggleTimer(','? $status : false'])
        missing=[x for x in checks if x not in s]
        r.record('ST-0'+str(i+2),'Code','Source checklist','Locate decision and side effect markers in '+m,
                 'Review markers present',{'searched':checks,'missing':missing},'REVIEW' if missing else 'PASS')
    for i,kind in enumerate(['units','integration'],5):
        from xml.etree import ElementTree as ET
        x=ET.fromstring(l.exec('cat','tests/'+kind+'.sqlite.xml').stdout)
        r.record(f'ST-{i:02}','Environment','Configuration review','Verify SQLite suite bootstrap and test directory for '+kind,
                 ['../vendor/autoload.php',kind],[x.get('bootstrap'),x.findtext('.//directory')])
    src=l.exec('sh','-c','find app/Schema -iname "*sqlite*.php"').stdout.splitlines()
    r.record('ST-07','FR-56','Schema inventory','Locate SQLite schema files','At least one file',src,'PASS' if src else 'REVIEW')
    # Source-only checks, no application calls or database writes.
    from pathlib import Path
    shutil.copy(Path(__file__).parent/'review.md',r.out/'review.md')
    r.record('ST-08','FR-53','SRS checklist','Review whether the failed-save fixture is reproducible from the SRS alone',
             'Named fixture that reaches a failed save','FR-53 describes the outcome but specifies no reproducible failing fixture. Confirm with team.','REVIEW','review.md')

def unit(r,l):
    for i,m in enumerate(MODELS,1):
        junit(l,'UT'+str(i),'tests/units.sqlite.xml',['tests/units/Model/'+m+'Test.php'],['FR-28 FR-29','FR-32'][i-1])

def scenarios():
    for i,(exists,save) in enumerate([(False,False),(True,False),(True,True)],1):
        q=dict(kind='task',exists=exists,save=save)
        expected=dict(result=save,writes=[dict(is_active=0,date_completed=1700000000)] if exists else [],
                      timers=[],events=[[19,['task.close']]] if save else [],loginCalls=0)
        yield f'WB-0{i}',q,expected
    for i,(owner,logged,old,save) in enumerate([(22,True,0,True),(0,True,1,True),(0,False,2,True),(22,True,0,False)],4):
        q=dict(kind='subtask',owner=owner,logged=logged,old=old,save=save)
        nxt={0:1,1:2,2:0}[old];values=dict(id=13,task_id=19,status=nxt)
        if not owner and logged:values['user_id']=17
        expected=dict(result=nxt if save else False,writes=[values],timers=[[13,values.get('user_id',owner),nxt]],events=[],loginCalls=int(owner==0))
        yield f'WB-0{i}',q,expected

def white(r,l):
    for m in ['Task','Subtask']:
        shutil.copy(Path(__file__).parent/'support'/(m+'.svg'),r.out/(m+'.svg'))
    shutil.copy(Path(__file__).parent/'paths.md',r.out/'paths.md')
    measurements=defaultdict(list)
    for key,q,expected in scenarios():
        p=l.exec('php','/kit/probe.php',stdin=json.dumps(q),coverage=True,check=False)
        if p.returncode:
            r.block(key,p.stderr+p.stdout);continue
        actual=json.loads(p.stdout);raw=actual.pop('coverage',{})
        dump(r.out/(key+'-xdebug.json'),raw)
        if raw:measurements[q['kind']].append(raw)
        # JSON comparison distinguishes a legitimate integer 0 from PHP false.
        ok=json.dumps(actual,sort_keys=True)==json.dumps(expected,sort_keys=True)
        r.record(key,'FR-28' if q['kind']=='task' else 'FR-32','Basis path','Invoke real method with doubles '+str(q),
                 expected,actual,'PASS' if ok else 'FAIL')
    for kind in ['task','subtask']:
        metrics=aggregate(measurements[kind])
        source=l.exec('cat','app/Model/'+('TaskStatusModel' if kind=='task' else 'SubtaskStatusModel')+'.php').stdout
        metrics['source_mapping']=statement_map(kind,source,metrics)
        print('Source statement mapping:',metrics['source_mapping'])
        dump(r.out/(kind+'-coverage.json'),metrics)
        print(kind,metrics['totals'])
        r.record('MEASURE-'+kind,'Measurement','Xdebug','Collect method-level branch data','Xdebug branch data',
                 metrics['totals'],'MEASURED' if metrics['branches'] else 'BLOCKED',kind+'-coverage.json')
    supplementary_coverage(r,l)

def supplementary_coverage(r,l):
    from xml.etree import ElementTree as ET
    print('Collecting class line coverage for the eight upstream tests. Method branch/path probes are separate.')
    start=len(r.rows)
    ok=junit(l,'COV','/kit/coverage.xml',[],'Upstream rerun',
          ['--coverage-html','/out/coverage','--coverage-clover','/out/clover.xml','--coverage-text'],True)
    if not ok:
        if not any(row['id']=='ENV-COV' for row in r.rows[start:]):
            r.block('ENV-COV','Incomplete coverage suite. Review COV.log and COV.xml for failures or skipped tests.')
        return
    try:
        rows=r.rows[start:]
        if len(rows)!=8:raise ValueError('Expected all 8 upstream tests, got '+str(len(rows)))
        report=r.out/'coverage/index.html'
        if not report.is_file() or not report.stat().st_size:raise ValueError('Missing coverage/index.html')
        tree=ET.parse(r.out/'clover.xml')
        found={Path(node.get('name','')).name for node in tree.iter('file') if node.find('line') is not None}
        missing={name+'.php' for name in MODELS}-found
        if missing:raise ValueError('Missing Clover line data for '+str(sorted(missing)))
    except (OSError,ET.ParseError,ValueError) as error:
        r.block('ENV-report',str(error)+'; check COV.log')
        return
    print('Verified 8 repeated PHPUnit tests, HTML and Clover line data for both classes.')
    print('HTML:',report)
    (r.out/'coverage-scope.txt').write_text(
        'PHPUnit HTML and Clover: class-level line coverage only.\n'
        'Use task-coverage.json and subtask-coverage.json for the selected method measures.\n'
        'COV results repeat earlier unit tests. Count those tests once.\n')

def aggregate(samples):
    lines={};branches={};paths={}
    for s in samples:
        for num,hit in s.get('lines',{}).items():
            if hit!=-2:lines[num]=lines.get(num,False) or hit>0
        fn=s.get('function',{})
        br=fn.get('branches',{})
        for idx,b in (br.items() if isinstance(br,dict) else enumerate(br)):
            branches[str(idx)]=branches.get(str(idx),False) or bool(b['hit'])
        ps=fn.get('paths',[])
        for p in (ps.values() if isinstance(ps,dict) else ps):
            k=str(p['path']);paths[k]=paths.get(k,False) or bool(p['hit'])
    def stat(x):return f'{sum(x.values())}/{len(x)} ({100*sum(x.values())/len(x):.1f}%)' if x else 'unavailable'
    return dict(totals=dict(executable_lines=stat(lines),xdebug_branch_blocks=stat(branches),runtime_paths=stat(paths)),
                lines=lines,branches=branches,paths=paths)

def statement_map(kind,source,metrics):
    """Manually specified source units, measured with Xdebug hits on the exact source."""
    groups={
        'task':[(107,107,'exists('),(108,108,'return false'),(111,118,'->update('),
                (120,120,'if ($result)'),(121,121,'->push('),(124,124,'return $result')],
        'subtask':[(55,55,'getById('),(56,56,'% 3'),(58,62,'$values ='),(64,64,'isLogged('),
                   (65,65,'getId('),(66,66,"= $values["),(69,69,'toggleTimer('),(71,71,'->update(')]}
    code=source.splitlines(); results={}
    for a,b,marker in groups[kind]:
        if marker not in '\n'.join(code[a-1:b]):
            return {'status':'Source changed. Map statements manually.'}
        hits=[metrics['lines'][str(i)] for i in range(a,b+1) if str(i) in metrics['lines']]
        results[f'{a}-{b}']=any(hits) if hits else None
    known=all(v is not None for v in results.values())
    return {'status':'mapped' if known else 'Incomplete instrumentation. Check unknown lines manually.',
            'statement_group_hits':results,'source_statement_coverage_percent':round(100*sum(results.values())/len(results),2) if known else None}
