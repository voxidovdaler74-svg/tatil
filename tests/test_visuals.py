import json, unittest, pathlib
from demo import make_questions
from logic import validate_test, public_attempt, result, InputError
from visuals import validate_diagram

class VisualTests(unittest.TestCase):
    def test_samples(self):
        for grade in (5,9):
            qs=json.loads((pathlib.Path(__file__).resolve().parents[1]/'samples'/f'{grade}-sinf-V2.json').read_text())
            clean=json.loads(validate_test(dict(day='2026-12-27',grade=grade,minutes=30,questions=qs))[3])
            self.assertEqual(qs,clean)
            self.assertTrue(any('diagram' in q for q in clean))
    def test_old_compatible(self):
        qs=make_questions(5)
        self.assertEqual(json.loads(validate_test(dict(day='2026-12-27',grade=5,minutes=30,questions=qs))[3]),qs)
    def test_public_and_result(self):
        qs=make_questions(9);qs[0]['diagram']=validate_diagram({'type':'graph','curves':[{'a':1}]})
        row=dict(id='id',official=1,day='2026-12-27',deadline=100,answers='{}',questions=json.dumps(qs),score=0,elapsed=20)
        q=public_attempt(row,20)['questions'][0]
        self.assertEqual(set(q),{'text','options','type','diagram'})
        self.assertEqual(result(row)['errors'][0]['diagram'],q['diagram'])
    def test_bad_diagrams(self):
        for d in [{'type':'html'},{'type':'circle','html':'<script>'},{'type':'triangle','labels':{'abc':'a'}},{'type':'graph','curves':[{'a':float('nan')}]},{'type':'graph','x_min':0,'points':[{'x':0,'y':0}]},{'type':'graph','points':[{'x':9,'y':0}]},{'type':'graph','curves':[{'a':'alert(1)'}]},{'type':'graph'}]:
            with self.subTest(d=d),self.assertRaises(ValueError): validate_diagram(d)
    def test_all_shapes(self):
        for kind in ['triangle','right_triangle','rectangle','square','circle','trapezoid']:
            self.assertEqual(validate_diagram({'type':kind})['type'],kind)
    def test_validation_message(self):
        qs=make_questions(5);qs[0]['diagram']={'type':'bad'}
        with self.assertRaisesRegex(InputError,'1-savol'): validate_test(dict(day='2026-12-27',grade=5,minutes=30,questions=qs))
