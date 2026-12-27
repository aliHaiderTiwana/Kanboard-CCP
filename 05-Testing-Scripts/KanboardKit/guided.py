from pathlib import Path
from core import shutil,dump
def ask(r,key,req,tech,step,expected):
    print(f'\n{key} • {step}\nExpected: {expected}')
    opts={'p':'PASS','f':'FAIL','b':'BLOCKED','n':'NOT EXECUTED','':'NOT EXECUTED','r':'REVIEW'}
    while True:
        k=input('Observed result [p]ass, [f]ail, [b]locked, [r]eview, [Enter] not executed: ').strip().lower()
        if k in opts:break
    note='Not performed'
    if k not in ('','n'):
        note=input('Actual observation or blocker (no secrets): ').strip()
        if not note: k='r';note='Observation missing'
        path=input('Optional screenshot path (Enter to retain written observation): ').strip().strip("'").strip('"')
        if path:
            p=Path(path).expanduser()
            if p.is_file() and p.suffix.lower() in ('.png','.jpg','.jpeg','.webp'):
                target=r.out/(key+p.suffix.lower());shutil.copyfile(p,target);note+=' | '+target.name
            else:print('No image copied. Attach evidence manually.')
    r.record(key,req,tech,step,expected,note,opts[k])
def guided(r,mode):
    print('Manual checks on your authorized http://127.0.0.1:8080 test project only. Use disposable data.')
    print('Do not paste passwords. Only attach screenshots you have checked for private data.')
    who=input('Tester, build and date: ').strip()
    dump(r.out/'tester.json',{'tester and build':who})
    if mode=='acceptance':
        print('Use a test member and a project called Alpha. Start without automatic closure rules.')
        for i,(req,step,expect) in enumerate([
            ('FR-08 FR-17','As member, create Review in the Backlog column.','New card at bottom of Backlog.'),
            ('FR-21','Choose a member and two tags. Save and reopen.','Assignee and both tags retained.'),
            ('FR-31 FR-32','Create subtasks A, B, C. Leave A Todo, B In progress, C Done.','Three different statuses visible.'),
            ('FR-11','Drag Review to another column and reload.','Exactly one Review in the destination.'),
            ('FR-28 FR-29','Close Review, inspect board and reopen its details via closed tasks.','Card hidden. All three subtasks Done.'),
            ('FR-41','Reopen Review, assign to yourself, add an unrelated task assigned to another user. Filter assignee:me.','Only your assigned tasks appear.'),
            ('UC-02','Acting as a representative user, decide if the workflow meets your needs. Record role and reservations.','A user explicitly accepts the workflow.')],1):
            ask(r,f'UAT-{i:02}',req,'Acceptance walkthrough',step,expect)
    if mode=='boundary':
        print('Use a fresh empty column. Set its limit to 2. Disable hard restrictions for the observation.')
        for count,exp in [(1,'No limit warning'),(2,'Red warning at the limit'),(3,'Observe behavior above the limit. Do not assume rejection.')]:
            ask(r,'BVA-0'+str(count),'FR-12' if count<3 else 'Exploratory','Boundary value analysis',
                f'Add one card so the column has {count} card(s). Compare to limit 2.',exp)
    if mode=='compatibility':
        for browser in ['Firefox','Chromium']:
            version=input(browser+' version (Enter if unavailable): ').strip()
            for n,(req,step,expected) in enumerate([
                ('FR-01','Sign in with a valid test user.','Dashboard opens.'),
                ('FR-17','Create a card named CCP-'+browser+'.','Card displayed.'),
                ('FR-11','Drag it to another column and reload.','New position retained.'),
                ('Search','Search for CCP-'+browser+'.','Correct card found.'),
                ('FR-28','Close it and clear filters.','Card absent on active board.'),
                ('Session','Sign out, then request the dashboard.','Login required.')],1):
                cid=f'{browser}-{n}'
                if version:ask(r,cid,'NFR-05 '+req,browser+' '+version,step,expected)
                else:r.record(cid,'NFR-05 '+req,browser,step,expected,'Browser unavailable','BLOCKED')
    if mode=='authorization':
        print('Create five disposable cards. Use separate viewer and manager sessions. Verify each attempt as manager.')
        for n in range(1,6):
            for action in ['edit','move']:
                ask(r,f'VIEW-{action}-{n}','FR-09 NFR-03','Viewer UI permissions',
                    f'As project viewer try to {action} card {n} with normal controls. Reload as manager.',
                    'No saved change. Note whether the control was missing or the action was rejected.')
    if mode=='retest':
        ref=input('Original GitHub issue, test ID and fixed build: ').strip()
        if not ref:raise ValueError('Original issue, case and fix required for retesting')
        steps=input('Original steps and data: ');expected=input('Original expected outcome: ')
        ask(r,'RT-01',ref,'Retest on fixed build',steps,expected)
