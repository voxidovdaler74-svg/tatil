"""Validated, declarative diagram data. No HTML, SVG source or executable expressions."""
import math

SHAPES = {'triangle': {'A','B','C','base','height','left','right'},
          'right_triangle': {'A','B','C','base','height','hypotenuse'},
          'rectangle': {'A','B','C','D','width','height','diagonal'},
          'square': {'A','B','C','D','side','diagonal'},
          'circle': {'O','A','radius','diameter'},
          'trapezoid': {'A','B','C','D','top','base','height'}}

def number(v, limit=100):
    if type(v) not in (int,float) or not -limit <= v <= limit or not math.isfinite(v):
        raise ValueError('Son chegaradan tashqarida')
    return v

def label(v, length=60):
    if not isinstance(v,str) or len(v)>length or any(ord(c)<32 for c in v):
        raise ValueError('Yozuv yaroqsiz')
    return v

def validate_diagram(d):
    if not isinstance(d,dict): raise ValueError('Chizma obyekt bo‘lsin')
    kind=d.get('type')
    if not isinstance(kind,str): raise ValueError('Chizma turi yaroqsiz')
    if kind in SHAPES:
        if set(d)-{'type','labels','caption'}: raise ValueError('Chizma maydoni noma’lum')
        labels=d.get('labels',{})
        if not isinstance(labels,dict) or set(labels)-SHAPES[kind]: raise ValueError('Chizma yorlig‘i noma’lum')
        return {'type':kind,'labels':{k:label(v) for k,v in labels.items()},'caption':label(d.get('caption',''),180)}
    if kind!='graph' or set(d)-{'type','x_min','x_max','y_min','y_max','curves','points','segments','caption'}:
        raise ValueError('Chizma turi yoki maydoni noma’lum')
    out={'type':'graph','caption':label(d.get('caption',''),180)}
    for axis in ('x','y'):
        lo=d.get(axis+'_min',-5); hi=d.get(axis+'_max',5)
        if type(lo)!=int or type(hi)!=int or not -20<=lo<0<hi<=20: raise ValueError('Grafik chegarasi −20 dan 20 gacha va nolni qamrashi kerak')
        out[axis+'_min']=lo; out[axis+'_max']=hi
    for field,limit in [('curves',4),('points',12),('segments',12)]:
        rows=d.get(field,[])
        if not isinstance(rows,list) or len(rows)>limit: raise ValueError('Grafik elementlari soni yaroqsiz')
        out[field]=[]
        for row in rows:
            if not isinstance(row,dict): raise ValueError('Grafik elementi obyekt bo‘lsin')
            keys={'a','b','c','label'} if field=='curves' else {'x','y','label'} if field=='points' else {'x1','y1','x2','y2','label'}
            if set(row)-keys: raise ValueError('Grafik maydoni noma’lum')
            item={'label':label(row.get('label',''))}
            for k in keys-{'label'}:
                item[k]=number(row.get(k,0) if field=='curves' else row.get(k))
                if field!='curves' and not out[k[0]+'_min']<=item[k]<=out[k[0]+'_max']: raise ValueError('Nuqta grafik chegarasidan tashqarida')
            out[field].append(item)
    if not any(out[k] for k in ('curves','points','segments')): raise ValueError('Grafik bo‘sh')
    return out
