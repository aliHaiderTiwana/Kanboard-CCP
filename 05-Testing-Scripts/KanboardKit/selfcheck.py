"""Offline runner checks only. Fixtures are never submitted as Kanboard evidence."""
import tempfile,unittest,sys,os,json,io
from unittest.mock import patch
from pathlib import Path
from contextlib import redirect_stdout
from types import SimpleNamespace
import core, workflows, structural, guided
class Stub:
    def __init__(self,r):
        self.r=r;self.tasks={};self.kids={};self.trace=[]
    def restart(self):pass
    def rpc(self,m,**v):
        self.trace.append({'ms':1})
        if m=='createProject':return 1
        if m=='getAssignableUsers':return getattr(self,'members',{'1':'admin'})
        if m=='addProjectUser':
            self.members={str(v['user_id']):'admin'};return True
        if m=='createTask':
            if not v.get('title') or not v.get('project_id'):return False
            t=len(self.tasks)+1
            self.tasks[t]=dict(id=t,is_active=1,swimlane_id=1,column_id=1,owner_id=v.get('owner_id',0),**{k:v[k] for k in ['title','project_id']})
            return t
        if m=='getTask':return self.tasks.get(v['task_id'])
        if m=='getAllTasks':return [x for x in self.tasks.values() if x['is_active']==v['status_id']]
        if m=='getColumns':return [{'id':1},{'id':2}]
        if m=='moveTaskPosition':self.tasks[v['task_id']]['column_id']=v['column_id'];return True
        if m=='createSubtask':
            i=len(self.kids)+1;self.kids[i]=dict(v,id=i);return i
        if m=='getSubtask':return self.kids[v['subtask_id']]
        if m=='getAllSubtasks':return [x for x in self.kids.values() if x['task_id']==v['task_id']]
        if m=='updateSubtask':
            self.kids[v['id']].update(v)
            for key in ['time_estimated','time_spent']:
                self.tasks[v['task_id']][key]=sum(x.get(key,0) for x in self.kids.values() if x['task_id']==v['task_id'])
            return True
        if m in ('openTask','closeTask'):
            self.tasks[v['task_id']]['is_active']=int(m=='openTask')
            for x in self.kids.values():x['status']=2
            return True
        raise ValueError(m)
    def exec(self,*args,**kw):
        if 'php' in args and '-r' in args:return SimpleNamespace(stdout='7')
        if 'vendor/bin/phpunit' in args:
            p=self.r.out/Path(args[args.index('--log-junit')+1]).name
            p.write_text('<testsuite><testcase name="ok" assertions="1"/><testcase name="bad"><failure>try</failure></testcase><testcase name="skip"><skipped/></testcase></testsuite>')
            return SimpleNamespace(stdout='mock',stderr='',returncode=1)
        return SimpleNamespace(stdout=json.dumps(dict(integrity='ok',tasks=[1],subtasks=[1],projects=[1],users=[1],row=self.tasks[int(args[-1])])))
class Check(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.q=redirect_stdout(io.StringIO());self.q.__enter__();self.addCleanup(self.q.__exit__,None,None,None)
        self.r=core.Run('offline',Path(self.temp.name));self.lab=Stub(self.r)
    def verify(self,n):
        self.assertEqual(len(self.r.rows),n);self.assertEqual(self.r.finish(),0)
    def test_black(self):
        workflows.black(self.r,self.lab);self.verify(21)
    def test_regression(self):
        workflows.regression(self.r,self.lab);self.verify(3)
    def test_integration(self):
        workflows.integration(self.r,self.lab);self.verify(3)
    def test_restart(self):
        workflows.nonfunctional(self.r,self.lab);self.verify(4)
    def test_new_project_without_members(self):
        self.lab.members=[]
        workflows.nonfunctional(self.r,self.lab);self.verify(4)
        self.assertEqual(self.lab.tasks[1]['owner_id'],7)
    def test_non_default_owner(self):
        self.lab.members={'0':'Unassigned','9':'Example'}
        workflows.nonfunctional(self.r,self.lab);self.verify(4)
        self.assertEqual(self.lab.tasks[1]['owner_id'],9)
    def test_rejected_owner_control(self):
        api=self.lab.rpc
        self.lab.rpc=lambda method,**kw:False if method=='createTask' and 'owner_id' in kw else api(method,**kw)
        workflows.nonfunctional(self.r,self.lab)
        self.assertEqual(self.r.rows[0]['status'],'REVIEW')
        self.assertEqual(self.lab.tasks[1]['owner_id'],0)
        self.assertEqual(len(self.lab.tasks),50)
    def test_no_owner_or_control(self):
        api=self.lab.rpc
        self.lab.rpc=lambda method,**kw:False if method=='createTask' else api(method,**kw)
        with self.assertRaisesRegex(RuntimeError,'createTask rejected Sample 01'):
            workflows.nonfunctional(self.r,self.lab)
    def test_junit(self):
        core.junit(self.lab,'X','',[],'demo')
        self.assertEqual([x['status'] for x in self.r.rows],['PASS','FAIL','NOT EXECUTED'])
        self.assertEqual(self.r.finish(),1)
    def test_manual(self):
        with patch('builtins.input',return_value=''):guided.guided(self.r,'acceptance')
        self.assertEqual(sum(x['status']=='NOT EXECUTED' for x in self.r.rows),7)
    def test_dom(self):
        self.assertEqual(workflows.Page('<form action="in"><input name="username"><input name="password" type="password"></form>').login()[0],'in')
    def test_paths(self):
        self.assertEqual(len(list(structural.scenarios())),7)
        m=structural.aggregate([{'lines':{'1':1,'2':-1,'3':-2},'function':{'branches':[{'hit':1}],'paths':[{'hit':0,'path':[0]}]}}])
        self.assertEqual(m['lines'],{'1':True,'2':False})
        self.assertEqual(m['branches'],{'0':True})
    def test_block(self):
        self.r.block('setup','no Docker');self.assertEqual(self.r.finish(),1)
        self.assertIn('no Docker',(self.r.out/'incidents.md').read_text())
if __name__=='__main__':unittest.main(verbosity=2)
