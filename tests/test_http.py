import importlib.util, os, tempfile, unittest, json, sqlite3
from unittest.mock import patch
from demo import make_questions
from logic import today

@unittest.skipUnless(importlib.util.find_spec('flask') and importlib.util.find_spec('dotenv'),'Flask va python-dotenv o‘rnatilmagan')
class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        env=patch.dict(os.environ,{'SECRET_KEY':'test-only-key','ADMIN_LOGIN':'admin','ADMIN_PASSWORD':'test-only-password','DATABASE_PATH':self.tmp.name+'/default.sqlite3','HOLIDAY_START':''}); env.start(); self.addCleanup(env.stop)
        from app import create_app
        self.app=create_app({'TESTING':True,'DATABASE_PATH':self.tmp.name+'/test.sqlite3','SESSION_COOKIE_SECURE':False})
        self.admin=self.client(); self.student=self.client()
    def client(self):
        c=self.app.test_client();self.assertEqual(c.get('/').status_code,200);return c
    def call(self,c,path,data=None,method='POST'):
        with c.session_transaction() as s: csrf=s['csrf']
        return c.open(path,method=method,json=data,headers={'X-CSRF-Token':csrf})
    def admin_login(self):
        r=self.call(self.admin,'/api/login',{'login':'admin','password':'test-only-password'});self.assertEqual(r.status_code,200);self.assertEqual(r.json['role'],'admin')
    def register(self,client=None,grade=5,name='Ali Valiyev'):
        c=client or self.student;self.assertEqual(self.call(c,'/api/register',{'name':name,'grade':grade,'password':'student-password'}).status_code,200)
        self.assertEqual(self.call(c,'/api/login',{'login':name,'password':'student-password'}).json['role'],'student')
    def make(self,grade=5):return dict(day=today(),grade=grade,minutes=1,questions=make_questions(grade))
    def test_full_flow(self):
        self.assertEqual(self.student.get('/api/admin/tests').status_code,401)
        self.assertEqual(self.student.post('/api/register',json={}).status_code,403)
        self.admin_login(); self.register()
        test=self.make();tid=self.call(self.admin,'/api/admin/tests',test).json['id']
        a=self.call(self.student,'/api/start').json;self.assertTrue(a['official']);self.assertNotIn('answer',a['questions'][0]);self.assertEqual(len(a['questions']),30)
        self.assertEqual(self.call(self.student,'/api/start').json['id'],a['id'])
        self.call(self.student,f'/api/attempt/{a["id"]}/answer',{'index':0,'choice':test['questions'][0]['answer']})
        self.assertEqual(self.call(self.student,f'/api/attempt/{a["id"]}/finish').json['score'],1)
        p=self.call(self.student,'/api/start').json;self.assertFalse(p['official']); self.call(self.student,f'/api/attempt/{p["id"]}/finish')
        self.assertEqual(self.student.get('/api/ranking').json['own']['score'],1)
        other=self.client();self.assertEqual(self.call(other,'/api/login',{'login':'Ali Valiyev','password':'student-password'}).status_code,200)
        self.assertEqual(self.call(self.admin,f'/api/admin/tests/{tid}',test,'PUT').status_code,409)
        self.assertEqual(self.call(self.admin,f'/api/admin/tests/{tid}',dict(test,confirm_reset=True),'PUT').status_code,200)
        self.assertIsNone(self.student.get('/api/ranking').json['own']); self.assertTrue(self.call(self.student,'/api/start').json['official'])
        self.assertEqual(self.admin.get('/api/admin/archive.csv').status_code,200); self.assertEqual(self.admin.get('/api/admin/backup').status_code,200)
    def test_accounts(self):
        self.admin_login();self.register();r=self.admin.get('/api/admin/students').json[0];sid=r['id'];self.assertNotIn('password_hash',r)
        self.assertEqual(self.call(self.admin,f'/api/admin/students/{sid}/reset',{'login':'ali-new','password':'new-password'}).status_code,200)
        self.assertEqual(self.student.get('/api/dashboard').status_code,401)
        self.assertEqual(self.call(self.student,'/api/login',{'login':'ali-new','password':'new-password'}).status_code,200)
        self.assertEqual(self.call(self.admin,'/api/admin/account',{'login':'teacher','current_password':'test-only-password','password':'teacher-password'}).status_code,200)
        c=self.client();self.assertEqual(self.call(c,'/api/login',{'login':'teacher','password':'teacher-password'}).json['role'],'admin')
    def test_expiry_and_grade_isolation(self):
        self.admin_login();self.register(grade=9); self.call(self.admin,'/api/admin/tests',self.make(9));a=self.call(self.student,'/api/start').json
        with patch('app.now',return_value=a['deadline']+1):
            r=self.call(self.student,f'/api/attempt/{a["id"]}/answer',{'index':0,'choice':'A'}).json;self.assertTrue(r['done']);self.assertEqual(r['result']['elapsed'],60)
        c=self.client();self.register(c,5,'Vali Karimov');self.assertEqual(c.get('/api/ranking').json['top'],[])
    def test_migration(self):
        from db import migrate,connect
        with self.app.app_context():
            with connect(True) as db: db.execute('INSERT INTO students(name,name_key,grade,section,device_hash) VALUES(?,?,?,?,?)',('Eski Oquvchi','eski oquvchi',5,'','old'))
            migrate();migrate()
            with connect() as db:
                r=db.execute('SELECT login,password_hash FROM students').fetchone();self.assertEqual(r['login'],'eski oquvchi');self.assertIsNone(r['password_hash'])
