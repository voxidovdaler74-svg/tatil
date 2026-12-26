import json
import sqlite3
import unittest
from demo import make_questions
from logic import validate_test, InputError, finish, expire, public_attempt, result, rankings, mask_name

class LogicTests(unittest.TestCase):
    def payload(self,grade=5):
        return dict(day='2026-12-25',grade=grade,minutes=30,questions=make_questions(grade))
    def test_valid_both_grades(self):
        for grade in (5,9):
            day,g,m,q=validate_test(self.payload(grade)); self.assertEqual((day,g,m),('2026-12-25',grade,30)); self.assertEqual(len(json.loads(q)),30)
    def test_bad_count(self):
        p=self.payload(); p['questions'].pop()
        with self.assertRaises(InputError): validate_test(p)
    def test_bad_mix(self):
        p=self.payload(9); p['questions'][0]['type']='geometriya'
        with self.assertRaises(InputError): validate_test(p)
    def test_duplicate_options(self):
        p=self.payload(); p['questions'][0]['options']=['1']*4
        with self.assertRaises(InputError): validate_test(p)
    def test_invalid_answer(self):
        p=self.payload(); p['questions'][0]['answer']='AB'
        with self.assertRaises(InputError): validate_test(p)
    def test_bad_day_time(self):
        for field,value in [('day','2026-02-30'),('minutes',0),('minutes',1.5)]:
            p=self.payload();p[field]=value
            with self.assertRaises(InputError): validate_test(p)
    def test_scoring_timeout_no_key(self):
        db=sqlite3.connect(':memory:'); db.row_factory=sqlite3.Row
        db.execute('CREATE TABLE attempts(id TEXT,official INTEGER,day TEXT,started INTEGER,deadline INTEGER,questions TEXT,answers TEXT,finished INTEGER,score INTEGER,elapsed INTEGER)')
        qs=self.payload()['questions']; answers={'0':qs[0]['answer'],'1':'ABCD'[('ABCD'.index(qs[1]['answer'])+1)%4]}
        db.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?,NULL,NULL,NULL)',('x',1,'2026-12-25',100,160,json.dumps(qs),json.dumps(answers)))
        row=db.execute('SELECT * FROM attempts').fetchone(); public=public_attempt(row,100)
        self.assertNotIn('answer',public['questions'][0]); self.assertNotIn('explanation',public['questions'][0])
        expire(db,200); row=db.execute('SELECT * FROM attempts').fetchone(); r=result(row)
        self.assertEqual((r['score'],r['wrong'],r['unanswered'],r['elapsed']),(1,1,28,60));self.assertEqual(len(r['errors']),29)
        finish(db,row,300); self.assertEqual(db.execute('SELECT elapsed FROM attempts').fetchone()[0],60)
        db.close()
    def test_rank_excludes_practice_and_tie(self):
        db=sqlite3.connect(':memory:'); db.row_factory=sqlite3.Row
        db.executescript('CREATE TABLE students(id INTEGER,name TEXT,section TEXT); CREATE TABLE attempts(student_id INTEGER,grade INTEGER,day TEXT,official INTEGER,finished INTEGER,score INTEGER,elapsed INTEGER);')
        db.executemany('INSERT INTO students VALUES(?,?,?)',[(1,'Ali Valiyev','A'),(2,'Vali Aliyev','B')]);db.executemany('INSERT INTO attempts VALUES(?,?,?,?,?,?,?)',[(1,5,'2026-12-25',1,1,20,100),(2,5,'2026-12-25',1,1,20,50),(1,5,'2026-12-25',0,1,30,1),(1,9,'2026-12-25',1,1,30,1),(1,5,'2026-12-24',1,1,30,20)])
        self.assertEqual([r['id'] for r in rankings(db,5,'2026-12-25')],[2,1]); self.assertEqual(rankings(db,5)[0]['score'],50); self.assertEqual(rankings(db,5,start='2026-12-25')[0]['id'],2); self.assertEqual(mask_name('Ali Valiyev'),'Ali V.');db.close()

if __name__=='__main__': unittest.main()
