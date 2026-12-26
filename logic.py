import json
import base64
import binascii
import re
import time
from datetime import datetime, date
from zoneinfo import ZoneInfo
from visuals import validate_diagram

TZ = ZoneInfo('Asia/Tashkent')
LETTERS = 'ABCD'

class InputError(ValueError):
    pass

def now():
    return int(time.time())

def today():
    return datetime.now(TZ).date().isoformat()

def valid_day(value):
    try:
        if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',value):
            raise ValueError
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise InputError('Sana YYYY-MM-DD shaklida bo‘lishi kerak.')

def valid_grade(value):
    if str(value) not in ('5','9'):
        raise InputError('5 yoki 9-sinfni tanlang.')
    return int(value)

def validate_test(data):
    day = valid_day(data.get('day'))
    grade = valid_grade(data.get('grade'))
    try:
        minutes = int(data.get('minutes'))
        if str(minutes) != str(data.get('minutes')) or not 1 <= minutes <= 120:
            raise ValueError
    except (ValueError, TypeError):
        raise InputError('Vaqt 1–120 daqiqa oralig‘idagi butun son bo‘lsin.')
    questions = data.get('questions')
    if not isinstance(questions,list) or len(questions)!=30:
        raise InputError('Aynan 30 ta savol kerak.')
    clean = []
    for i,q in enumerate(questions,1):
        try:
            if not isinstance(q,dict): raise ValueError
            text = q['text'].strip()
            opts = q['options']
            answer = q['answer'].strip().upper()
            kind = q.get('type','matematika').strip().lower()
            explanation = q.get('explanation','').strip()
            if not 1<=len(text)<=1500 or not isinstance(opts,list) or len(opts)!=4: raise ValueError
            opts = [x.strip() for x in opts]
            if any(not 1<=len(x)<=500 for x in opts) or len(set(x.casefold() for x in opts))!=4: raise ValueError
            if answer not in tuple(LETTERS) or len(explanation)>2000: raise ValueError
            if kind not in (('matematika',) if grade==5 else ('algebra','geometriya')): raise ValueError
        except (KeyError, TypeError, AttributeError, ValueError):
            raise InputError(f'{i}-savol: matn, 4 xil variant, A/B/C/D javob va turini tekshiring.')
        item=dict(text=text, options=opts, answer=answer, type=kind, explanation=explanation)
        if 'diagram' in q and q['diagram'] is not None:
            try: item['diagram']=validate_diagram(q['diagram'])
            except ValueError as e: raise InputError(f'{i}-savol: {e}')
        if q.get('image'):
            image=q['image']
            if not isinstance(image,str) or len(image)>350000 or not image.startswith(('data:image/png;base64,','data:image/jpeg;base64,','data:image/webp;base64,')):
                raise InputError(f'{i}-savol: rasm PNG/JPEG/WebP data URL va 250 KB gacha bo‘lsin.')
            try:
                prefix, encoded=image.split(',',1); raw=base64.b64decode(encoded,validate=True)
                if len(raw)>250000 or not (prefix=='data:image/png;base64' and raw.startswith(b'\x89PNG\r\n\x1a\n') or prefix=='data:image/jpeg;base64' and raw.startswith(b'\xff\xd8\xff') or prefix=='data:image/webp;base64' and raw.startswith(b'RIFF') and raw[8:12]==b'WEBP'): raise ValueError()
            except (ValueError,binascii.Error): raise InputError(f'{i}-savol: rasm fayli yaroqsiz.')
            item['image']=image
        clean.append(item)
    if grade==9 and sum(q['type']=='algebra' for q in clean)!=20:
        raise InputError('9-sinfda 20 ta algebra va 10 ta geometriya bo‘lishi shart.')
    return day,grade,minutes,json.dumps(clean,ensure_ascii=False)

def finish(db, row, stamp):
    if row['finished'] is not None: return
    questions=json.loads(row['questions']); answers=json.loads(row['answers'])
    score=sum(answers.get(str(i))==q['answer'] for i,q in enumerate(questions))
    end=min(stamp,row['deadline'])
    db.execute('UPDATE attempts SET finished=?,score=?,elapsed=? WHERE id=? AND finished IS NULL',
               (end,score,max(0,end-row['started']),row['id']))

def expire(db, stamp):
    rows=db.execute('SELECT * FROM attempts WHERE finished IS NULL AND deadline<=?',(stamp,)).fetchall()
    for row in rows: finish(db,row,stamp)

def public_attempt(row, stamp):
    qs=json.loads(row['questions'])
    return dict(id=row['id'], official=bool(row['official']), day=row['day'], deadline=row['deadline'],
                server_now=stamp, answers=json.loads(row['answers']),
                questions=[{k:q[k] for k in ('text','options','type','diagram','image') if k in q} for q in qs])

def result(row):
    qs=json.loads(row['questions']); answers=json.loads(row['answers'])
    errors=[dict(number=i+1,text=q['text'],selected=answers.get(str(i)),correct=q['answer'],
                 correct_text=q['options'][LETTERS.index(q['answer'])],explanation=q['explanation'],diagram=q.get('diagram'),image=q.get('image'))
            for i,q in enumerate(qs) if answers.get(str(i))!=q['answer']]
    return dict(id=row['id'],official=bool(row['official']),day=row['day'],score=row['score'],
                wrong=len(answers)-row['score'],unanswered=30-len(answers),percent=round(row['score']/30*100,1),
                elapsed=row['elapsed'],errors=errors)

def rankings(db, grade, day=None, start=None):
    where=['a.grade=?','a.official=1','a.finished IS NOT NULL']; args=[grade]
    if day: where.append('a.day=?'); args.append(day)
    if start: where.append('a.day>=?'); args.append(start)
    sql='''SELECT s.id,s.name,s.section,SUM(a.score) AS score,SUM(a.elapsed) AS elapsed,COUNT(*) AS tests
           FROM attempts a JOIN students s ON s.id=a.student_id WHERE '''+' AND '.join(where)+''' GROUP BY s.id
           ORDER BY score DESC,elapsed ASC,s.id ASC'''
    return [dict(row,rank=i) for i,row in enumerate(db.execute(sql,args),1)]

def mask_name(name):
    parts=name.split()
    return parts[0]+' '+parts[-1][0]+'.'
