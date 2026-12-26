import csv
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import sqlite3
import tempfile
import unicodedata
from pathlib import Path
from functools import wraps
from contextlib import closing
from werkzeug.security import generate_password_hash, check_password_hash
from db import migrate
from flask import redirect
from dotenv import load_dotenv
from flask import Flask, abort, jsonify, render_template, request, session, send_file
from db import connect, init_db
from logic import InputError, now, today, validate_test, valid_day, valid_grade, expire, finish, public_attempt, result, rankings, mask_name

load_dotenv()

def create_app(config=None):
    app=Flask(__name__)
    app.config.update(SECRET_KEY=os.getenv('SECRET_KEY'), ADMIN_PASSWORD=os.getenv('ADMIN_PASSWORD'),
        DATABASE_PATH=os.getenv('DATABASE_PATH','instance/tatil.sqlite3'),
        HOLIDAY_START=os.getenv('HOLIDAY_START',''), ADMIN_LOGIN=os.getenv('ADMIN_LOGIN','admin'),
        MAX_CONTENT_LENGTH=12*1024*1024, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=bool(os.getenv('RENDER')), PERMANENT_SESSION_LIFETIME=60*60*24*60)
    if config: app.config.update(config)
    if not app.config['SECRET_KEY'] or not app.config['ADMIN_PASSWORD']:
        raise RuntimeError('SECRET_KEY va ADMIN_PASSWORD muhit o‘zgaruvchilarini sozlang.')
    if app.config['HOLIDAY_START']: valid_day(app.config['HOLIDAY_START'])
    def login_key(value):
        if not isinstance(value,str): raise InputError('Loginni kiriting.')
        value=re.sub("['‘’ʻʼ]", "'", ' '.join(unicodedata.normalize('NFKC',value).split()).casefold())
        if not 2<=len(value)<=100 or any(ord(c)<32 for c in value): raise InputError('Login 2–100 belgidan iborat bo‘lsin.')
        return value

    def password_value(value):
        if not isinstance(value,str) or not 8<=len(value)<=128: raise InputError('Parol 8–128 belgidan iborat bo‘lsin.')
        return value

    def display_name(value):
        if not isinstance(value,str): raise InputError('Ism va familiyangizni kiriting.')
        value=' '.join(unicodedata.normalize('NFKC',value).split())
        if not 3<=len(value)<=80 or len(value.split())<2 or any(not(c.isalpha() or c in " -'‘’ʻʼ") for c in value): raise InputError('Ism va familiyani to‘liq yozing.')
        return value

    with app.app_context():
        init_db(); migrate()
        with connect(True) as db:
            if not db.execute('SELECT 1 FROM admin_account WHERE id=1').fetchone():
                key=login_key(app.config['ADMIN_LOGIN'])
                if db.execute('SELECT 1 FROM students WHERE login=?',(key,)).fetchone(): raise RuntimeError('ADMIN_LOGIN eski o‘quvchi logini bilan bir xil.')
                db.execute('INSERT INTO admin_account(id,login,password_hash) VALUES(1,?,?)',(key,generate_password_hash(app.config['ADMIN_PASSWORD'])))

    def body():
        data=request.get_json(silent=True)
        if not isinstance(data,dict): raise InputError('JSON ma’lumot yuboring.')
        return data

    def admin_authenticated():
        if session.get('role')!='admin': return False
        with connect() as db:
            row=db.execute('SELECT auth_version FROM admin_account WHERE id=1').fetchone()
            return row is not None and session.get('auth_version')==row['auth_version']

    def admin_only(fn):
        @wraps(fn)
        def wrapper(*args,**kwargs):
            if not admin_authenticated(): abort(401)
            return fn(*args,**kwargs)
        return wrapper

    def student_id(db):
        if session.get('role')!='student': abort(401)
        student=db.execute('SELECT * FROM students WHERE id=?',(session.get('student_id'),)).fetchone()
        if not student or not student['password_hash'] or session.get('auth_version')!=student['auth_version']: abort(401)
        return student

    def activate(role,row):
        csrf=session['csrf']; session.clear(); session['csrf']=csrf; session.permanent=True
        session['role']=role; session['auth_version']=row['auth_version']
        if role=='student': session['student_id']=row['id']

    def attempt_for(db, aid, sid):
        row=db.execute('SELECT * FROM attempts WHERE id=? AND student_id=?',(aid,sid)).fetchone()
        if not row: abort(404)
        return row

    @app.before_request
    def csrf():
        if request.method in ('POST','PUT','PATCH','DELETE'):
            token=session.get('csrf','')
            if not token or not hmac.compare_digest(token,request.headers.get('X-CSRF-Token','')): abort(403)

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options']='nosniff'
        response.headers['X-Frame-Options']='DENY'
        response.headers['Referrer-Policy']='no-referrer'
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: https://upload.wikimedia.org https://thumb.wikimedia.org; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        if not request.path.startswith('/static/'): response.headers['Cache-Control']='no-store'
        return response

    @app.errorhandler(InputError)
    def invalid(e): return jsonify(error=str(e)),400

    for code,message in [(401,'Qayta kiring.'),(403,'So‘rovga ruxsat yo‘q. Sahifani yangilang.'),(404,'Ma’lumot topilmadi.'),(409,'Ma’lumot holati o‘zgargan.'),(413,'Fayl juda katta.'),(429,'Juda ko‘p urinish. Keyinroq urinib ko‘ring.')]:
        app.register_error_handler(code,lambda e,msg=message: (jsonify(error=msg),e.code))

    @app.get('/')
    @app.get('/admin')
    def page():
        session.permanent=True
        session.setdefault('csrf',secrets.token_hex(32))
        if request.path=='/admin' and not admin_authenticated(): return redirect('/')
        return render_template('admin.html' if request.path=='/admin' else 'index.html',csrf=session['csrf'],local_winter=(Path(app.root_path)/'static'/'winter.jpg').is_file())

    @app.get('/health')
    def health(): return jsonify(status='ok')

    @app.post('/api/register')
    def register():
        data=body(); name=display_name(data.get('name')); grade=valid_grade(data.get('grade')); password=password_value(data.get('password')); key=login_key(name)
        with connect(True) as db:
            # Existing accounts must be recovered by the teacher, not claimed by a stranger.
            if db.execute('SELECT 1 FROM students WHERE name_key=? AND grade=?',(key,grade)).fetchone():
                return jsonify(error='Bu ism-familiya va sinf mavjud. Kiring yoki o‘qituvchidan parolni tiklashni so‘rang.'),409
            if db.execute('SELECT 1 FROM students WHERE login=?',(key,)).fetchone() or db.execute('SELECT 1 FROM admin_account WHERE login=?',(key,)).fetchone():
                return jsonify(error='Bu login band. O‘qituvchi orqali noyob login belgilang.'),409
            db.execute('INSERT INTO students(name,name_key,grade,section,device_hash,login,password_hash) VALUES(?,?,?,?,?,?,?)',(name,key,grade,'','',key,generate_password_hash(password)))
        return jsonify(login=name)

    @app.post('/api/login')
    def login():
        data=body(); key=login_key(data.get('login')); password=data.get('password',''); stamp=now()
        if not isinstance(password,str) or len(password)>128: raise InputError('Parol yaroqsiz.')
        # Separate limit per login and peer, so classmates behind one router are not locked together.
        bucket=hashlib.sha256(((request.remote_addr or 'unknown')+'|'+key).encode()).hexdigest()
        with connect(True) as db:
            db.execute('DELETE FROM login_limits WHERE reset_at<=?',(stamp,))
            limit=db.execute('SELECT failures FROM login_limits WHERE ip=?',(bucket,)).fetchone()
            if limit and limit['failures']>=8: abort(429)
            row=db.execute('SELECT * FROM admin_account WHERE login=?',(key,)).fetchone(); role='admin'
            if not row:
                row=db.execute('SELECT * FROM students WHERE login=?',(key,)).fetchone(); role='student'
            if not row or not row['password_hash'] or not check_password_hash(row['password_hash'],password):
                db.execute('INSERT INTO login_limits VALUES(?,?,?) ON CONFLICT(ip) DO UPDATE SET failures=failures+1',(bucket,1,stamp+900))
                return jsonify(error='Login yoki parol noto‘g‘ri. Eski hisob bo‘lsa, o‘qituvchidan parol so‘rang.'),401
            db.execute('DELETE FROM login_limits WHERE ip=?',(bucket,)); activate(role,row)
        return jsonify(role=role)

    @app.get('/api/session')
    def session_status():
        if admin_authenticated(): return jsonify(role='admin')
        with connect() as db:
            row=db.execute('SELECT * FROM students WHERE id=?',(session.get('student_id'),)).fetchone()
            if session.get('role')=='student' and row and row['password_hash'] and row['auth_version']==session.get('auth_version'): return jsonify(role='student')
        return jsonify(role=None)

    @app.post('/api/logout')
    @app.post('/api/admin/logout')
    def logout():
        csrf=session.get('csrf'); session.clear(); session['csrf']=csrf
        return jsonify(ok=True)

    @app.get('/api/dashboard')
    def dashboard():
        with connect(True) as db:
            s=student_id(db); stamp=now(); day=today(); expire(db,stamp)
            test=db.execute('SELECT minutes FROM tests WHERE day=? AND grade=?',(day,s['grade'])).fetchone()
            active=db.execute('SELECT * FROM attempts WHERE student_id=? AND finished IS NULL',(s['id'],)).fetchone()
            official=db.execute('SELECT * FROM attempts WHERE student_id=? AND day=? AND official=1',(s['id'],day)).fetchone()
            last=db.execute('SELECT * FROM attempts WHERE student_id=? AND day=? AND finished IS NOT NULL ORDER BY official DESC,started DESC,rowid DESC LIMIT 1',(s['id'],day)).fetchone()
            return jsonify(student=dict(name=s['name'],grade=s['grade'],section=s['section']),day=day,
                minutes=test['minutes'] if test else None,active=public_attempt(active,stamp) if active else None,
                official_done=bool(official and official['finished'] is not None),
                last_result=result(last) if last else None)

    @app.post('/api/start')
    def start():
        with connect(True) as db:
            s=student_id(db); stamp=now(); day=today(); expire(db,stamp)
            active=db.execute('SELECT * FROM attempts WHERE student_id=? AND finished IS NULL',(s['id'],)).fetchone()
            if active: return jsonify(public_attempt(active,stamp))
            test=db.execute('SELECT * FROM tests WHERE day=? AND grade=?',(day,s['grade'])).fetchone()
            if not test: return jsonify(error='Bugungi test hali joylanmagan.'),404
            official=not db.execute('SELECT 1 FROM attempts WHERE student_id=? AND day=? AND official=1',(s['id'],day)).fetchone()
            aid=secrets.token_hex(16)
            db.execute('INSERT INTO attempts(id,student_id,test_id,day,grade,official,started,deadline,questions) VALUES(?,?,?,?,?,?,?,?,?)',
                (aid,s['id'],test['id'],day,s['grade'],int(official),stamp,stamp+60*test['minutes'],test['questions']))
            return jsonify(public_attempt(attempt_for(db,aid,s['id']),stamp))

    @app.post('/api/attempt/<aid>/answer')
    def answer(aid):
        data=body(); index=data.get('index'); choice=data.get('choice')
        if type(index) is not int or not 0<=index<30 or choice not in ('A','B','C','D',None): raise InputError('Javob yaroqsiz.')
        with connect(True) as db:
            s=student_id(db); stamp=now(); row=attempt_for(db,aid,s['id'])
            if row['finished'] is not None or stamp>=row['deadline']:
                finish(db,row,stamp)
                return jsonify(done=True,result=result(attempt_for(db,aid,s['id'])))
            answers=json.loads(row['answers'])
            if choice is None: answers.pop(str(index),None)
            else: answers[str(index)]=choice
            db.execute('UPDATE attempts SET answers=? WHERE id=?',(json.dumps(answers),aid))
            return jsonify(done=False,answers=answers)

    @app.post('/api/attempt/<aid>/finish')
    def submit(aid):
        with connect(True) as db:
            s=student_id(db); row=attempt_for(db,aid,s['id']); finish(db,row,now())
            return jsonify(result(attempt_for(db,aid,s['id'])))

    @app.get('/api/ranking')
    def ranking():
        mode=request.args.get('mode','daily')
        if mode not in ('daily','overall'): raise InputError('Reyting turi yaroqsiz.')
        with connect(True) as db:
            s=student_id(db); expire(db,now()); rows=rankings(db,s['grade'],today() if mode=='daily' else None,app.config['HOLIDAY_START'] if mode=='overall' else None)
            def safe(r): return dict(rank=r['rank'],name=mask_name(r['name']),section=r['section'],score=r['score'],elapsed=r['elapsed'],tests=r['tests'],me=r['id']==s['id'])
            return jsonify(top=[safe(r) for r in rows[:20]],own=next((safe(r) for r in rows if r['id']==s['id']),None))

    @app.get('/api/admin/status')
    def admin_status(): return jsonify(auth=admin_authenticated(),day=today())

    @app.post('/api/admin/account')
    @admin_only
    def admin_account():
        data=body(); key=login_key(data.get('login')); password=password_value(data.get('password')); old=data.get('current_password','')
        with connect(True) as db:
            row=db.execute('SELECT * FROM admin_account WHERE id=1').fetchone()
            if not isinstance(old,str) or not check_password_hash(row['password_hash'],old): raise InputError('Joriy parol noto‘g‘ri.')
            if db.execute('SELECT 1 FROM students WHERE login=?',(key,)).fetchone(): raise InputError('Bu login band.')
            db.execute('UPDATE admin_account SET login=?,password_hash=?,auth_version=auth_version+1 WHERE id=1',(key,generate_password_hash(password)))
            activate('admin',db.execute('SELECT * FROM admin_account WHERE id=1').fetchone())
        return jsonify(ok=True)

    @app.get('/api/admin/demo')
    @admin_only
    def demo_questions():
        grade=valid_grade(request.args.get('grade'))
        path=Path(app.root_path)/'samples'/f'{grade}-sinf-V2.json'
        return jsonify(json.loads(path.read_text(encoding='utf-8')))

    @app.get('/api/admin/tests')
    @admin_only
    def list_tests():
        with connect() as db:
            rows=db.execute('SELECT t.id,t.day,t.grade,t.minutes,EXISTS(SELECT 1 FROM attempts a WHERE a.test_id=t.id) AS locked FROM tests t ORDER BY day DESC,grade').fetchall()
            return jsonify([dict(r) for r in rows])

    @app.get('/api/admin/tests/<int:tid>')
    @admin_only
    def get_test(tid):
        with connect() as db:
            row=db.execute('SELECT * FROM tests WHERE id=?',(tid,)).fetchone()
            if not row: abort(404)
            return jsonify(dict(row,questions=json.loads(row['questions'])))

    @app.post('/api/admin/preview')
    @admin_only
    def preview_test():
        _,_,_,questions=validate_test(body())
        return jsonify(json.loads(questions))

    def archive_test(db,tid,reason):
        row=db.execute('SELECT * FROM tests WHERE id=?',(tid,)).fetchone()
        if not row: abort(404)
        db.execute('INSERT INTO test_archive(archived_at,snapshot) VALUES(?,?)',(now(),json.dumps(dict(row),ensure_ascii=False)))
        for attempt in db.execute('SELECT * FROM attempts WHERE test_id=?',(tid,)).fetchall():
            db.execute('INSERT INTO attempt_archive VALUES(?,?,?,?)',(attempt['id'],now(),reason,json.dumps(dict(attempt),ensure_ascii=False)))
        db.execute('DELETE FROM attempts WHERE test_id=?',(tid,))
        db.execute('DELETE FROM tests WHERE id=?',(tid,))

    @app.post('/api/admin/tests')
    @app.put('/api/admin/tests/<int:tid>')
    @admin_only
    def save_test(tid=None):
        data=body(); values=validate_test(data)
        with connect(True) as db:
            if tid is not None:
                if not db.execute('SELECT 1 FROM tests WHERE id=?',(tid,)).fetchone(): abort(404)
                if db.execute('SELECT 1 FROM attempts WHERE test_id=?',(tid,)).fetchone() and data.get('confirm_reset') is not True:
                    return jsonify(error='Eski urinishlar arxivlanishi uchun tasdiqlang.'),409
                archive_test(db,tid,'almashtirish')
            try: tid=db.execute('INSERT INTO tests(day,grade,minutes,questions) VALUES(?,?,?,?)',values).lastrowid
            except sqlite3.IntegrityError: raise InputError('Bu sana va sinf uchun boshqa test mavjud.')
        return jsonify(id=tid)

    @app.delete('/api/admin/tests/<int:tid>')
    @admin_only
    def delete_test(tid):
        data=body()
        if data.get('confirm_reset') is not True: raise InputError('O‘chirishni tasdiqlang.')
        with connect(True) as db: archive_test(db,tid,'o‘chirish')
        return jsonify(ok=True)

    @app.get('/api/admin/archive.csv')
    @admin_only
    def archive_csv():
        out=io.StringIO(); writer=csv.writer(out); writer.writerow(['Urinish ID','Arxiv vaqti','Sabab','O‘quvchi ID','Sana','Sinf','Ball','Vaqt','Rasmiy'])
        with connect() as db:
            for r in db.execute('SELECT * FROM attempt_archive ORDER BY archived_at DESC'):
                a=json.loads(r['snapshot']); writer.writerow([r['id'],r['archived_at'],r['reason'],a['student_id'],a['day'],a['grade'],a['score'],a['elapsed'],a['official']])
        return send_file(io.BytesIO(out.getvalue().encode('utf-8-sig')),mimetype='text/csv',as_attachment=True,download_name='arxiv.csv')

    def admin_rows(db):
        grade=valid_grade(request.args.get('grade','5')); mode=request.args.get('mode','daily')
        if mode not in ('daily','overall'): raise InputError('Reyting turi yaroqsiz.')
        day=valid_day(request.args.get('day',today())) if mode=='daily' else None
        return rankings(db,grade,day,app.config['HOLIDAY_START'] if mode=='overall' else None)

    @app.get('/api/admin/results')
    @admin_only
    def admin_results():
        with connect(True) as db: expire(db,now()); return jsonify(admin_rows(db))

    @app.get('/api/admin/export.csv')
    @admin_only
    def export_csv():
        with connect(True) as db: expire(db,now()); rows=admin_rows(db)
        out=io.StringIO(); writer=csv.writer(out)
        writer.writerow(['O‘rin','Ism familiya','Sinf harfi','Ball','Vaqt (soniya)','Testlar'])
        for r in rows: writer.writerow([r['rank'],r['name'],r['section'],r['score'],r['elapsed'],r['tests']])
        return send_file(io.BytesIO(out.getvalue().encode('utf-8-sig')),mimetype='text/csv',as_attachment=True,download_name='natijalar.csv')

    @app.get('/api/admin/backup')
    @admin_only
    def backup():
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'backup.sqlite3'
            with connect() as source, closing(sqlite3.connect(path)) as target: source.backup(target)
            data=path.read_bytes()
        return send_file(io.BytesIO(data),mimetype='application/octet-stream',as_attachment=True,download_name=f'tatil-{today()}.sqlite3')

    @app.get('/api/admin/students')
    @admin_only
    def list_students():
        with connect() as db:
            return jsonify([dict(r) for r in db.execute('SELECT id,name,grade,section,login,password_hash IS NOT NULL AS enabled FROM students ORDER BY grade,section,name')])

    @app.post('/api/admin/students/<int:sid>/reset')
    @admin_only
    def reset_student(sid):
        data=body(); key=login_key(data.get('login')); pw=data.get('password','')
        if pw: password_value(pw)
        with connect(True) as db:
            r=db.execute('SELECT * FROM students WHERE id=?',(sid,)).fetchone()
            if not r: abort(404)
            if db.execute('SELECT 1 FROM students WHERE login=? AND id<>?',(key,sid)).fetchone() or db.execute('SELECT 1 FROM admin_account WHERE login=?',(key,)).fetchone(): raise InputError('Bu login band.')
            if not pw and not r['password_hash']: raise InputError('Eski hisob uchun yangi parol kerak.')
            db.execute('UPDATE students SET login=?,password_hash=?,auth_version=auth_version+1 WHERE id=?',(key,generate_password_hash(pw) if pw else r['password_hash'],sid))
        return jsonify(ok=True)

    return app

app=create_app()

if __name__=='__main__':
    app.run(host='127.0.0.1',port=5000)
