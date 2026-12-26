from random import SystemRandom

rng=SystemRandom()

def make_questions(grade):
    questions=[]
    for i in range(30):
        a=rng.randint(11,90); b=rng.randint(2,9)
        if grade==5:
            kind='matematika'
            if i%3==0: text=f'{a} + {b} nechaga teng?'; n=a+b
            elif i%3==1: text=f'{a} − {b} nechaga teng?'; n=a-b
            else: text=f'{a} × {b} nechaga teng?'; n=a*b
            explanation=f'Hisoblash natijasi {n}.'
        elif i<20:
            kind='algebra'; n=a
            text=f'{b}x = {a*b}. x ni toping.'
            explanation=f'Ikkala tomonni {b} ga bo‘lamiz: x = {n}.'
        else:
            kind='geometriya'; n=4*a
            text=f'Tomoni {a} sm bo‘lgan kvadratning perimetri necha sm?'
            explanation=f'P = 4a = {n} sm.'
        opts=[str(n),str(n+1),str(n-1),str(n+3)]; rng.shuffle(opts)
        questions.append(dict(type=kind,text=text,options=opts,answer='ABCD'[opts.index(str(n))],explanation=explanation))
    return questions
