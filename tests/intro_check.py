"""Persistent welcome, staged lighting and copy, preferences, and unchanged sections."""
import os
from playwright.sync_api import sync_playwright
base = os.environ.get('BASE_URL', 'http://127.0.0.1:8000')
language = os.environ.get('SITE_LANGUAGE', 'fr')
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH', '/usr/bin/chromium'), args=['--no-sandbox'])
    for width, height in [(320,740),(390,844),(844,390),(1440,900)]:
        page = browser.new_page(locale='en-GB' if language=='en' else 'fr-FR',viewport={'width':width,'height':height},is_mobile=width<=760,has_touch=width<=760,device_scale_factor=3 if width<=760 else 1)
        page.add_init_script('Object.defineProperty(navigator,"hardwareConcurrency",{get:()=>8});Object.defineProperty(navigator,"deviceMemory",{get:()=>8});')
        page.goto(base,wait_until='domcontentloaded')
        page.locator('.welcome-hero.is-running').wait_for()
        timings=page.evaluate('''()=>{const logo=getComputedStyle(document.querySelector('.welcome-title'));const roof=getComputedStyle(document.querySelector('.ignition-roof'));return [parseFloat(logo.animationDelay),parseFloat(roof.animationDelay)+parseFloat(roof.animationDuration)]}''')
        assert timings[0]>=timings[1],timings
        assert page.locator('.ignition-layer').count()==3
        assert page.locator('.ignition-layer').evaluate_all('(nodes)=>nodes.every(n=>n.tagName==="DIV" && getComputedStyle(n).willChange==="opacity" && getComputedStyle(n).filter==="none")')
        assert page.locator('.ignition-night').evaluate('(n)=>n.previousElementSibling.tagName.toLowerCase()==="svg" && n.nextElementSibling.classList.contains("ignition-rings")')
        # Lamps overlap in order, and the night lifts without pausing or jumping.
        previous=None; nights=[]
        for elapsed in range(0,3301,150):
            values,darkness=page.evaluate('''time=>{const at=selector=>{
              const node=document.querySelector(selector);node.getAnimations().forEach(a=>{a.pause();a.currentTime=time});return Number(getComputedStyle(node).opacity);
            };return [['.ignition-rings','.ignition-headlights','.ignition-roof'].map(at),at('.ignition-night')]}''',elapsed)
            assert values[0]>=values[1]>=values[2],(elapsed,values)
            if previous: assert all(now>=before for now,before in zip(values,previous)),(elapsed,values,previous)
            previous=values; nights.append(darkness)
        assert nights[0]>=.9 and nights[-1]==0 and previous==[1,1,1],(nights,previous)
        steps=[before-now for before,now in zip(nights,nights[1:])]
        assert min(steps)>=0 and max(steps)<.15,steps
        peak=steps.index(max(steps))
        assert all(x<=y+.002 for x,y in zip(steps[:peak],steps[1:peak+1])) and all(x+.002>=y for x,y in zip(steps[peak:],steps[peak+1:])),steps
        page.wait_for_function("document.querySelector('.welcome-hero').classList.contains('is-complete')",timeout=8500)
        assert page.locator('.welcome-hero').is_visible()
        assert page.locator('.ignition-night').evaluate('(n)=>getComputedStyle(n).opacity')=='0'
        assert page.locator('.ignition-layer').evaluate_all('(nodes)=>nodes.every(n=>getComputedStyle(n).willChange==="auto")')
        logo=page.locator('.welcome-logo')
        assert logo.get_attribute('src').endswith('assets/castor-content.webp')
        assert logo.evaluate('(n)=>n.decode().then(()=>n.naturalWidth===n.naturalHeight && n.naturalWidth>=512)')
        box=logo.bounding_box();assert abs(box['width']-box['height'])<1
        assert page.locator('header .brand-emblem').get_attribute('src').endswith('assets/beaver-icone.webp')
        assert page.locator('.intro,.hero').count()==0
        assert page.locator('.welcome-actions a').all_text_contents()==(['Discover the app','Explore'] if language=='en' else ['Découvrir l’application','Explorer'])
        assert page.locator('.welcome-actions').evaluate('(n)=>getComputedStyle(n).opacity')=='1'
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        # Text must begin below the roof lights on phones and beside them on desktop.
        text=page.locator('.welcome-copy').bounding_box();art=page.locator('.ignition-stage').bounding_box()
        if width<=760: assert text['y']>art['y']+art['height']*.65
        else: assert text['x']>=art['x']+art['width']-1
        page.locator('.welcome-actions a[href="#explore"]').click();page.wait_for_timeout(750)
        assert page.evaluate('location.hash')=='#explore'
        page.locator('#accueil').scroll_into_view_if_needed()
        assert page.locator('.welcome-hero').is_visible()
        print(f'{width}×{height}: lights, persistent copy, layout and Explorer link pass',flush=True)
        page.close()
    for mode in ['reduced','slow','failed','no-js']:
        page=browser.new_page(locale='en-GB' if language=='en' else 'fr-FR',reduced_motion='reduce' if mode=='reduced' else 'no-preference',java_script_enabled=mode!='no-js')
        if mode=='slow':page.add_init_script('Object.defineProperty(navigator,"hardwareConcurrency",{get:()=>2});')
        if mode=='failed':page.route('**/assets/accueil-4x4-898.webp',lambda route:route.abort())
        page.goto(base,wait_until='domcontentloaded')
        if mode=='slow':
            page.locator('.welcome-hero.is-running').wait_for()
            assert not page.locator('.welcome-hero').evaluate('(n)=>n.classList.contains("is-complete")')
        if mode!='no-js':page.wait_for_function("document.querySelector('.welcome-hero').classList.contains('is-complete')",timeout=8500)
        assert page.locator('.welcome-actions').evaluate('(n)=>getComputedStyle(n).opacity')=='1'
        assert page.locator('.ignition-night').evaluate('(n)=>getComputedStyle(n).opacity')=='0'
        print(mode+': welcome content remains available',flush=True)
        page.close()
    browser.close()
