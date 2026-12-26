import base64,json,unittest
from demo import make_questions
from logic import validate_test,InputError,public_attempt
class ImageValidation(unittest.TestCase):
    def test_png(self):
        q=make_questions(5); q[0]['image']='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aR1sAAAAASUVORK5CYII='
        clean=json.loads(validate_test(dict(day='2026-12-26',grade=5,minutes=30,questions=q))[3]);self.assertEqual(clean[0]['image'],q[0]['image'])
        a=dict(id='x',official=1,day='2026-12-26',deadline=60,answers='{}',questions=json.dumps(clean));pub=public_attempt(a,0);self.assertIn('image',pub['questions'][0]);self.assertNotIn('answer',pub['questions'][0])
    def test_invalid_images(self):
        for image in ['https://example.com/image.png','data:image/svg+xml;base64,PHN2Zz4=','data:image/png;base64,YWJj']:
            q=make_questions(5);q[0]['image']=image
            with self.assertRaises(InputError):validate_test(dict(day='2026-12-26',grade=5,minutes=30,questions=q))
