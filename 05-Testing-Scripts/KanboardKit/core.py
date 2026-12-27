"""Small standard-library runner for the student's local Kanboard testing image."""
from pathlib import Path
from datetime import datetime
import os, csv, sys, json, subprocess, re, time, uuid, shutil, html
from collections import Counter
from contextlib import contextmanager
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parent
BASE=Path(os.environ.get('KB_ROOT','~/sem7/St-lab/st-project')).expanduser().resolve()
SRC=BASE/'kanboard-test'
OUT=BASE/'Kanboard-CCP'/'06-Evidence'/'Runs'
MODELS=['TaskStatusModel','SubtaskStatusModel']
def now(): return datetime.now().astimezone().isoformat(timespec='seconds')
def dump(p,obj): p.write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=str)+'\n',encoding='utf-8')
def csvout(p,fields,rows):
    with p.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def call(cmd,timeout=180,stdin=None,check=True):
    p=subprocess.run(cmd,input=stdin,capture_output=True,text=True,errors='replace',timeout=timeout)
    if check and p.returncode: raise RuntimeError((p.stderr or p.stdout or str(cmd))[-1600:])
    return p
class Run:
    def __init__(self,phase,out=None):
        self.phase=phase
        self.out=out or OUT/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+phase+'-'+uuid.uuid4().hex[:5])
        self.out.mkdir(parents=True,exist_ok=True)
        self.rows=[];self.prefix='';self.start=now()
        self.fields='time phase id requirement technique procedure expected actual status evidence'.split()
        self.directory=self.out
        print('Evidence:',self.out,flush=True)
    def record(self,key,req,tech,steps,expected,actual,status=None,link=None):
        if status is None:status='PASS' if actual==expected and type(actual)==type(expected) else 'FAIL'
        key=self.prefix+key
        label=re.sub('[^a-zA-Z0-9_.-]','_',key)[:120]
        if not link:
            link=label+'.json';dump(self.out/link,dict(id=key,time=now(),steps=steps,expected=expected,actual=actual,status=status))
        row=dict(zip(self.fields,[now(),self.phase,key,req,tech,steps,str(expected),str(actual),status,link]))
        self.rows.append(row);print(status,key,steps[:76],flush=True)
        if status in ['FAIL','BLOCKED']: print('  ',str(actual)[:320])
        csvout(self.out/'execution.csv',self.fields,self.rows)
    def block(self,key,e):
        self.record(key,'Environment','Readiness','Resolve prerequisite and repeat phase','Runnable',str(e),'BLOCKED')
    def finish(self):
        counts=dict(Counter(x['status'] for x in self.rows))
        dump(self.out/'summary.json',dict(start=self.start,end=now(),status_counts=counts,phase=self.phase))
        csvout(self.out/'traceability.csv',['requirement','id','technique','status','evidence'],[{k:r[k] for k in ['requirement','id','technique','status','evidence']} for r in self.rows])
        incidents=['# Review before filing in your own issue tracker','Do not report infrastructure problems as confirmed application defects.']
        for r in self.rows:
            if r['status'] in ['FAIL','BLOCKED','REVIEW']:
                incidents.append(f"""## INC-{r['id']} · {r['status']}
- Run: {r['time']} · {r['phase']} · {r['requirement']}
- Reproduce: {r['procedure']}
- Expected: {r['expected']}
- Actual: {r['actual']}
- Evidence: {r['evidence']}
- Severity / priority: assess during triage
- Status: unconfirmed. Add issue URL, fix version, retest and regression evidence.
""")
        (self.out/'incidents.md').write_text('\n\n'.join(incidents))
        e=html.escape
        summary=f'<h1>Kanboard · {e(self.phase)}</h1><p>{self.start} · {e(str(counts))}</p>'
        head='<meta charset="utf-8"><style>body{font:15px system-ui;margin:3%;color:#193450}table{border-collapse:collapse;width:100%}td,th{padding:9px;border:1px solid #cedde3;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:#164660;color:white}tr:nth-child(even){background:#edf6f7}.PASS{color:#046744}.FAIL,.BLOCKED{color:#ac3220}</style>'
        keys=['id','requirement','technique','procedure','expected','actual','status']
        table='<table><tr>'+''.join('<th>'+k.title()+'</th>' for k in keys)+'<th>File</th></tr>'
        for r in self.rows:
            table+='<tr>'+''.join('<td class="'+r['status']+'">'+e(r[k][:450])+'</td>' for k in keys)+f'<td><a href="{e(r["evidence"])}">Evidence</a></td></tr>'
        (self.out/'index.html').write_text(head+summary+table+'</table>')
        print('Counts (checks, not code coverage):',counts,'\nReport:',self.out/'index.html')
        return int(any(x in counts for x in ['FAIL','BLOCKED','NOT EXECUTED','REVIEW']))
class Lab:
    def __init__(self,run):
        self.r=run;self.name='ccp-'+uuid.uuid4().hex[:12]
        self.docker=['docker']
        self.trace=[]
    def docker_cmd(self,*args,**kw):return call(self.docker+list(args),**kw)
    def initialize(self):
        if not (SRC/'vendor/bin/phpunit').exists():raise RuntimeError(f'Missing {SRC}/vendor/bin/phpunit. Use the Composer-installed kanboard-test worktree.')
        tag=call(['git','-C',str(SRC),'describe','--tags','--always']).stdout.strip()
        if tag!='v1.2.60':raise RuntimeError('Expected v1.2.60, found '+tag)
        if call(['docker','info','--format','{{.ServerVersion}}'],check=False).returncode:
            print('Docker needs sudo. Run sudo -v in your terminal if prompted.',flush=True)
            if sys.stdin.isatty():subprocess.run(['sudo','-v'],check=True)
            self.docker=['sudo','-n','docker']
        image=self.docker_cmd('image','inspect','kanboard-testing','--format','{{.Id}}').stdout.strip()
        self.docker_cmd('run','-d','--network','none','--name',self.name,'--user',f'{os.getuid()}:{os.getgid()}',
            '-v',str(SRC)+':/src:ro','-v',str(ROOT/'support')+':/kit:ro','-v',str(self.r.out)+':/out',
            '-e','HOME=/tmp','-e','XDEBUG_MODE=off','kanboard-testing','sh','/kit/boot.sh')
        self.created=True
        self.wait()
        env=dict(tag=tag,commit=call(['git','-C',str(SRC),'rev-parse','HEAD']).stdout.strip(),image=image,
                 changes=call(['git','-C',str(SRC),'status','--short','--','app','tests']).stdout,
                 php=self.exec('php','-v').stdout,phpunit=self.exec('php','vendor/bin/phpunit','--version').stdout,
                 extensions=self.exec('php','-m').stdout,network='none',db='temporary SQLite',time=now())
        dump(self.r.out/'environment.json',env)
        print(tag,env['phpunit'].splitlines()[0])
    def wait(self):
        for _ in range(70):
            z=self.docker_cmd('exec',self.name,'php','-r',"""exit(@fsockopen('127.0.0.1',8088)?0:1);""",check=False)
            if not z.returncode:return
            if 'not running' in z.stderr:break
            time.sleep(.35)
        raise RuntimeError('Local PHP server startup failed. See server.log')
    def exec(self,*args,coverage=False,**kw):
        return self.docker_cmd('exec','-i','-w','/tmp/kb','-e','XDEBUG_MODE='+('coverage' if coverage else 'off'),self.name,*args,**kw)
    def http(self,path,**kw):
        p=self.exec('php','/kit/http.php',stdin=json.dumps(dict(path=path,**kw)))
        return json.loads(p.stdout)
    def rpc(self,method,errors=False,**params):
        req={'jsonrpc':'2.0','id':len(self.trace)+1,'method':method,'params':params or []}
        h,b,t=self.http('/jsonrpc.php',rpc=req)
        try:reply=json.loads(b)
        except ValueError:raise RuntimeError(f'{method}: {h[0]}, non-JSON response. See server.log.')
        self.trace.append(dict(request=req,response=reply,ms=round(t,2),http=h[0]))
        if 'error' in reply:
            if errors and str(reply['error'].get('code'))=='-32602':return False
            raise RuntimeError(method+' RPC '+str(reply['error']))
        if 'result' not in reply:raise RuntimeError(f'{method} missing result')
        return reply['result']
    def restart(self):
        self.docker_cmd('restart','-t','2',self.name);self.wait()
    def cleanup(self):
        if self.trace:dump(self.r.out/'api-trace.json',self.trace)
        if hasattr(self,'created'):
            p=self.docker_cmd('logs',self.name,check=False)
            # Strip query strings, including any one-time tokens.
            (self.r.out/'server.log').write_text(re.sub(r'\?[^\s]+','?[omitted]',p.stdout+p.stderr))
            self.docker_cmd('rm','-f',self.name)
@contextmanager
def sandbox(r):
    lab=Lab(r)
    try:
        lab.initialize();yield lab
    finally:
        try:lab.cleanup()
        except Exception as exc:print('Check cleanup of',lab.name,exc)
def junit(lab,name,config,targets,req,extra=(),coverage=False):
    r=lab.r;path=r.out/(name+'.xml');log=name+'.log'
    php=['php']
    if coverage:php+=['-d','memory_limit=512M']
    p=lab.exec(*php,'vendor/bin/phpunit','-c',config,'--colors=never','--do-not-cache-result',
        '--log-junit','/out/'+path.name,*extra,*targets,coverage=coverage,check=False,timeout=300)
    (r.out/log).write_text(p.stdout+'\n'+p.stderr);print(p.stdout[-800:],p.stderr[-320:])
    try:
        if not path.is_file() or path.stat().st_size==0:
            raise ValueError('missing or empty JUnit XML')
        cases=list(ET.parse(path).iter('testcase'))
    except (ET.ParseError,OSError,ValueError) as error:
        message=(p.stdout+'\n'+p.stderr).strip().splitlines()
        reason=next((x for x in message if 'exhausted' in x.lower()),message[-1] if message else 'no output')
        r.record('ENV-'+name,req,'Runner','Read '+log,'Complete JUnit XML',
            f'Exit {p.returncode}, {error}. {reason}','BLOCKED',log)
        return False
    for i,c in enumerate(cases,1):
        bad=next((x for x in c if x.tag in ('failure','error','skipped')),None)
        st='PASS' if bad is None else {'failure':'FAIL','error':'BLOCKED','skipped':'NOT EXECUTED'}[bad.tag]
        r.record(name+'-%02d'%i,req,'PHPUnit',c.get('class','')+' '+c.get('name',''),'All assertions hold',
            (c.get('assertions','?')+' assertions') if bad is None else (bad.text or bad.tag)[:500],st,path.name)
    if not cases or (p.returncode and not any(x.find('failure') is not None or x.find('error') is not None for x in cases)):
        r.record('ENV-'+name,req,'Runner','Review '+log,'Successful execution',f'Exit {p.returncode}. Consult log.','BLOCKED',log)
        return False
    return p.returncode==0 and all(all(x.tag not in ('error','failure','skipped') for x in c) for c in cases)
