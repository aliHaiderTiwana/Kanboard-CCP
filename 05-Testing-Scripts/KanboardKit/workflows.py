"""Functional workflows against the disposable local Kanboard copy."""
from core import dump,junit
from html.parser import HTMLParser
from http.cookies import SimpleCookie
from urllib.parse import urljoin,urlsplit
import json,math,re

def ident(x):
    if type(x) not in (int,str) or not str(x).isdigit() or int(x)<=0:raise RuntimeError('Expected positive fixture ID, received '+repr(x))
    return int(x)
def project(l,name):
    return ident(l.rpc('createProject',name=name))
def task(l,p,name,**kw):
    return ident(l.rpc('createTask',project_id=p,title=name,**kw))
def get(l,t):return l.rpc('getTask',task_id=t)
def move(l,p,t):
    data=get(l,t)
    cols=l.rpc('getColumns',project_id=p)
    col=next(int(c['id']) for c in cols if int(c['id'])!=int(data['column_id']))
    ok=l.rpc('moveTaskPosition',project_id=p,task_id=t,column_id=col,position=1,swimlane_id=int(data['swimlane_id']))
    return ok is True and int(get(l,t)['column_id'])==col

def black(r,l):
    api=l.rpc
    p=project(l,'Black box')
    def ids(status=1):return sorted(int(x['id']) for x in api('getAllTasks',project_id=p,status_id=status))
    def rec(i,req,tech,step,expected,got):
        r.record(f'BB-{i:02}',req,tech,step,expected,got)
    for i,(title,present) in enumerate([('Review',True),('Review',False),(None,True),(None,False)],1):
        kw={}
        if title is not None:kw['title']=title
        if present:kw['project_id']=p
        before=ids();x=api('createTask',errors=True,**kw);after=ids()
        valid=i==1
        new_id=type(x) in (int,str) and str(x).isdigit() and int(x)>0
        rec(i,'FR-51','Decision table',f'createTask with title={title is not None}, project={present}',
            [valid,int(valid)],[new_id,len(after)-len(before)])
        if valid:t=ident(x)
    rec(5,'FR-52','Valid equivalence class','Read the returned identifier',t,int(get(l,t)['id']))
    rec(6,'FR-54','Valid equivalence class','Read title and project for saved ID',['Review',p],[get(l,t)['title'],int(get(l,t)['project_id'])])
    rec(7,'FR-55','Invalid equivalence class','Read a known unused ID',None,get(l,9999999))
    rec(8,'FR-51','Proposed negative check','Submit an empty task title. Confirm requirement before filing.',False,
        bool(api('createTask',project_id=p,title='',errors=True)))
    for i,title in enumerate(['A','Sprint 42','QA – مرحبا'],9):
        x=task(l,p,title)
        rec(i,'FR-54','Equivalence partitioning','Round-trip title '+title,title,get(l,x)['title'])
    rec(12,'FR-11','State transition','Move Review to another column and read it back',True,move(l,p,t))
    for i,status in enumerate([0,1,0],13):
        ok=api('closeTask' if not status else 'openTask',task_id=t)
        rec(i,'FR-28','State transition','Set active status to '+str(status)+' and check both lists',
            [True,status,True,False],[ok,int(get(l,t)['is_active']),t in ids(status),t in ids(1-status)])
    api('openTask',task_id=t)
    children=[]
    for status in range(3):
        child=ident(api('createSubtask',task_id=t,title='Part '+str(status),status=status))
        children.append(child)
        rec(16+status,'FR-32','State partition','Create subtask with state '+str(status),status,int(api('getSubtask',subtask_id=child)['status']))
    api('closeTask',task_id=t)
    rec(19,'FR-29','State transition','Close a parent with three different child states',[2,2,2],
        [int(api('getSubtask',subtask_id=s)['status']) for s in children])
    ordered=api('getAllSubtasks',task_id=t)
    rec(20,'FR-33','Sequence','Compare subtask order after closing the parent',children,[int(x['id']) for x in ordered])
    parent=task(l,p,'Hours')
    a=ident(api('createSubtask',task_id=parent,title='Estimate 1'))
    b=ident(api('createSubtask',task_id=parent,title='Estimate 2'))
    for sid,est,spent in [(a,2,1),(b,3,2)]:
        if api('updateSubtask',id=sid,task_id=parent,time_estimated=est,time_spent=spent) is not True:
            raise RuntimeError('Subtask hours fixture update failed')
    data=get(l,parent)
    rec(21,'FR-38','Data round-trip','Edit two subtasks and total estimated 2+3 and spent 1+2 hours',[5,3],
        [float(data['time_estimated']),float(data['time_spent'])])

def schema(l,t):
    result=json.loads(l.exec('php','/kit/schema.php',str(t)).stdout)
    dump(l.r.out/('sqlite-'+str(t)+'-'+str(len(l.trace))+'.json'),result)
    return result
def integration(r,l):
    p=project(l,'Integration');t=task(l,p,'Write through API')
    s=schema(l,t)
    r.record('IT-01','FR-56','API to SQLite','Create a task and read its row independently via PDO',
             [t,p,'Write through API'],[int(s['row']['id']),int(s['row']['project_id']),s['row']['title']])
    r.record('IT-02','FR-56','Data integrity','Run SQLite integrity_check and inspect four tables',['ok',True],
             [s['integrity'],all(s[k] for k in ('users','projects','tasks','subtasks'))])
    l.rpc('closeTask',task_id=t)
    s=schema(l,t)
    r.record('IT-03','FR-28 FR-56','Status persistence','Compare closed status from API and SQLite',[0,0],
             [int(get(l,t)['is_active']),int(s['row']['is_active'])])
def upstream(r,l):
    for i,m in enumerate(['Task','Subtask'],1):
        junit(l,'IT-UP'+str(i),'tests/ccp-integration.xml',['tests/integration/'+m+'ProcedureTest.php'],'Upstream integration')
class Page(HTMLParser):
    def __init__(self,body):
        super().__init__();self.forms=[];self.active=None;self.strings=[];self.feed(body)
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=='form':
            self.active=(d.get('action',''),{});self.forms.append(self.active)
        if tag=='input' and self.active and d.get('name') and d.get('type') in ('hidden','password','text',None):
            self.active[1][d['name']]=d.get('value') or ''
    def handle_endtag(self,tag):
        if tag=='form':self.active=None
    def handle_data(self,data):self.strings.append(data.strip())
    def login(self):return next((f for f in self.forms if 'password' in f[1] and 'username' in f[1]),None)
class Browser:
    """HTTP form client. No JavaScript, so this is not browser compatibility evidence."""
    def __init__(self,l):self.l=l;self.jar={};self.path='/'
    def visit(self,url,form=None):
        for _ in range(9):
            u=urlsplit(urljoin('http://127.0.0.1:8088'+self.path,url))
            if u.hostname not in ['127.0.0.1','localhost']:raise RuntimeError('Unexpected redirect')
            self.path=(u.path or '/')+('?'+u.query if u.query else '')
            kw={'cookie':'; '.join(k+'='+v for k,v in self.jar.items())}
            if form is not None:kw['form']=form
            h,b,_=self.l.http(self.path,**kw)
            loc=None
            for line in h:
                if line.lower().startswith('set-cookie:'):
                    for k,v in SimpleCookie(line.split(':',1)[1].strip()).items():self.jar[k]=v.value
                if line.lower().startswith('location:'):loc=line.split(':',1)[1].strip()
            code=int(h[0].split()[1])
            if code in (301,302,303,307,308) and loc:
                url=loc;form=None;continue
            if code!=200:raise RuntimeError(h[0])
            return Page(b)
        raise RuntimeError('Too many redirects')
    def signin(self,pw):
        f=self.visit('/').login()
        if not f:raise RuntimeError('Login form not recognized')
        action,fields=f
        self.visit(action,dict(fields,username='admin',password=pw))
        dash=self.visit('/?controller=DashboardController&action=show')
        if dash.login():return False
        if not any('dashboard' in s.lower() or 'admin' in s.lower() for s in dash.strings):
            raise RuntimeError('Unexpected dashboard markup')
        return True

def system(r,l):
    p=project(l,'System project')
    ui=Browser(l)
    ok=ui.signin('admin')
    r.record('SYS-01','FR-01','HTML login','Use the clean fixture account and request its dashboard',True,ok)
    if not ok:raise RuntimeError('Fixture login failed. Remaining board tests blocked.')
    url='/?controller=BoardViewController&action=show&project_id='+str(p)
    name='CCP-Board-Review-401'
    t=task(l,p,name)
    def inspect_board(i,text,expect):
        pg=ui.visit(url);visible=' '.join(pg.strings)
        if pg.login() or 'System project' not in visible:raise RuntimeError('Expected project board not recognized')
        r.record(f'SYS-0{i}','FR-17' if i==2 else 'FR-28','HTTP system workflow',text,expect,name in visible)
        dump(r.out/f'board-{i}.json',{'project':p,'task':t,'visible_label_matches':[s[:120] for s in pg.strings if name in s],'label':name})
    inspect_board(2,'Find API-created card in rendered project HTML',True)
    l.rpc('closeTask',task_id=t);inspect_board(3,'Close the card and reload board HTML',False)
    l.rpc('openTask',task_id=t);inspect_board(4,'Reopen the card and reload board HTML',True)
    r.record('SYS-05','FR-01','HTML login','Use one incorrect fixture password in a fresh session',False,Browser(l).signin('incorrect-fixture'))

def _prepare_tasks(r,l):
    p=project(l,'Reliability')
    def members():
        raw=l.rpc('getAssignableUsers',project_id=p)
        if raw==[]:return []
        if not isinstance(raw,dict):raise RuntimeError('getAssignableUsers failed. See api-trace.json.')
        return sorted(int(k) for k in raw if str(k).isdigit() and int(k)>0)
    candidates=members()
    note={'project':p,'initial_assignable_ids':candidates,'membership_added':False}
    if not candidates:
        # Only the disposable project is affected. Read the local fixture ID without logging profiles.
        user=l.exec('php','-r',"""$db=new PDO('sqlite:data/db.sqlite');
$db->exec('PRAGMA query_only=ON');
echo (int)$db->query("SELECT id FROM users WHERE username='admin'")->fetchColumn();""").stdout.strip()
        if user.isdigit() and int(user)>0:
            ok=l.rpc('addProjectUser',project_id=p,user_id=int(user),role='project-member')
            note['membership_added']=ok is True
            candidates=members()
    assigned=candidates[0] if candidates else None
    note['selected_owner_id']=assigned
    note['assignment_scope']='assigned tasks' if assigned else 'unassigned tasks only: no assignable user'
    dump(r.out/'fixture.json',note)
    print('Fixture:',note,flush=True)
    sample=[]
    for i in range(1,51):
        title='Sample %02d'%i
        kw={'owner_id':assigned} if assigned else {}
        result=l.rpc('createTask',project_id=p,title=title,**kw)
        if result is False and i==1 and assigned:
            # Control request: omit only the optional owner. Preserve original rejection for review.
            current=l.rpc('getAllTasks',project_id=p,status_id=1)
            if current!=[]:
                raise RuntimeError('createTask returned false but empty project could not be confirmed. Inspect api-trace.json.')
            result=l.rpc('createTask',project_id=p,title=title)
            if result is not False:
                note['assignment_scope']='unassigned tasks only: assigned creation rejected'
                note['selected_owner_id']=assigned=None
                dump(r.out/'fixture.json',note)
                r.record('SETUP-01','Test data','Control','Compare Sample 01 with and without a verified owner','Assigned task accepted','Only unassigned creation succeeded. Review trace.','REVIEW')
        try:sample.append(ident(result))
        except RuntimeError as e:
            raise RuntimeError(f'createTask rejected {title}, project={p}, owner={assigned}, result={result!r}. Inspect api-trace.json and server.log.') from e
    return p,sample,assigned

def nonfunctional(r,l):
    p,sample,assigned=_prepare_tasks(r,l)
    def snapshot():
        rows=l.rpc('getAllTasks',project_id=p,status_id=1)
        return sorted([[int(x['id']),x['title'],int(x['is_active']),int(x['owner_id'] or 0)] for x in rows])
    baseline=snapshot();dump(r.out/'before.json',baseline)
    if len(baseline)!=50 or sorted(sample)!=[x[0] for x in baseline]:raise RuntimeError('Incomplete reliability fixture')
    if len(set(sample))!=50 or any(row[3]!=(assigned or 0) for row in baseline):
        raise RuntimeError('Unexpected owner or duplicate task IDs. Inspect fixture.json and before.json.')
    print('Baseline verified: 50 tasks. Starting restart checks.',flush=True)
    for i in range(1,4):
        l.restart();after=snapshot();dump(r.out/f'after-{i}.json',after)
        r.record(f'REL-{i}','NFR-02','Reliability',f'Compare IDs, titles, state and assignee after restart {i} of the isolated container',
                 [50,True],[len(after),baseline==after])
    # A small local single-client benchmark, NOT the concurrent NFR-01 workload.
    for t in sample[:3]:get(l,t)
    times=[]
    for t in sample[:30]:
        row=get(l,t)
        if not row or int(row['id'])!=t:raise RuntimeError('Read benchmark returned unexpected data')
        times.append(l.trace[-1]['ms'])
    p95=sorted(times)[math.ceil(.95*len(times))-1];dump(r.out/'read-times-ms.json',times)
    r.record('PERF-01','Supplemental','Performance','After 3 warm-ups, time 30 sequential loopback getTask calls. Nearest-rank p95.',
             'Proposed p95 <= 500 ms',f'{p95} ms','PASS' if p95<=500 else 'FAIL')

def regression(r,l):
    p=project(l,'Regression');t=task(l,p,'Preserve me')
    s=ident(l.rpc('createSubtask',task_id=t,title='Part'))
    r.record('RG-01','FR-11','Regression smoke','Move the task to another column',True,move(l,p,t))
    l.rpc('closeTask',task_id=t)
    r.record('RG-02','FR-29','Regression smoke','Check child completion after a move and close',2,int(l.rpc('getSubtask',subtask_id=s)['status']))
    l.rpc('openTask',task_id=t)
    data=get(l,t)
    r.record('RG-03','FR-54','Regression smoke','Reopen and verify original ID, title and project',[t,'Preserve me',p,1],
             [int(data['id']),data['title'],int(data['project_id']),int(data['is_active'])])
