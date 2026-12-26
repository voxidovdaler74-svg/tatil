"""Optional isolated real-browser MathML/SVG test, not a Flask integration test."""
import json, pathlib
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
Q=json.loads((ROOT/'samples/9-sinf-V2.json').read_text(encoding='utf-8'))
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium' if pathlib.Path('/usr/bin/chromium').exists() else None,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':844});errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content('<main class="shell"><article class="card"><span class="tag">Algebra</span><h2 id="question" class="question"></h2><figure class="math-diagram" id="diagram" hidden></figure><div id="options" class="options"></div></article></main>')
    page.add_style_tag(content=(ROOT/'static/style.css').read_text())
    for src in ['math.js','diagrams.js']:page.add_script_tag(content=(ROOT/'static'/src).read_text())
    def show(q):
        page.evaluate('''q=>{mathText(document.getElementById('question'),q.text);renderDiagram(document.getElementById('diagram'),q.diagram);const box=document.getElementById('options');box.replaceChildren();for (const [i,v] of q.options.entries()){const b=document.createElement('button');b.className='option';const l=document.createElement('span');l.className='letter';l.textContent='ABCD'[i];b.append(l,mathText(document.createElement('span'),v));box.append(b);}}''',q)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    for q in Q:show(q)
    show(Q[14]);f=page.locator('#question mfrac');assert f.count()==1 and f.bounding_box()['height']>20;assert page.locator('#question msup').count()==1
    show(Q[5]);assert page.locator('#question msqrt').count()==2
    show(Q[20]);assert page.locator('#diagram polygon').count()==1
    show(Q[3]);assert page.locator('#diagram path').count()==1
    assert not errors,errors
    browser.close()
print('PASS: Chromium 390px, 30 questions, MathML fraction/roots, SVG shape/graph, no horizontal page overflow; isolated renderer (not HTTP).')
