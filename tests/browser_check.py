from playwright.sync_api import sync_playwright
import json
import os
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH', '/usr/bin/chromium'),headless=True,args=['--no-sandbox'])
 errors=[]
 for width,height in [(320,740),(375,812),(390,844),(430,932),(768,1024),(1440,900),(844,390)]:
  page=browser.new_page(locale='fr-FR',viewport={'width':width,'height':height},is_mobile=width<800,has_touch=True)
  page.on('pageerror',lambda e: errors.append(str(e)))
  page.goto(os.environ.get('BASE_URL', 'http://127.0.0.1:8000'),wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('.welcome-hero').classList.contains('is-complete')",timeout=9000)
  assert page.locator('.vehicle').count()==4
  assert page.locator('.landscape-section').count()==9
  assert page.locator('.explore-card-photo').count()==6
  assert page.locator('main > section').evaluate_all('(nodes)=>nodes.map(n=>n.id)')==['accueil','fonctionnalites','application','copilote','vehicules','explore','horizon','club','futures-versions','depart']
  assert page.locator('#depart').inner_text().find('Bientôt disponible sur l’App Store')>=0
  assert page.locator('#depart a').count()==0
  assert page.locator('.explore-scene').count()==0
  assert page.locator('.feature').count()==9
  # Safari once shrank these cards to their text: they must fill their column without help from stretch.
  fill=page.evaluate('''()=>{const g=document.querySelector('.beaver-vehicle-gallery');const c=[...g.children];c.forEach(n=>n.style.justifySelf='start');const cols=getComputedStyle(g).gridTemplateColumns.split(' ').map(parseFloat);const ok=c.every(n=>Math.abs(n.getBoundingClientRect().width-cols[0])<1);c.forEach(n=>n.style.justifySelf='');return ok}''')
  assert fill,'vehicle cards do not fill the gallery'
  assert page.locator('.moods img').count()==4
  assert page.locator('.showcase-slide').count()==5
  assert page.locator('.vehicle strong').all_text_contents()==['Franchissement','Expédition','Bivouac','Atelier']
  assert page.locator('.is-placeholder').count()==0
  for image in page.locator('.vehicle img,.showcase-track img,.copilot-chat img,.photo img,.section-landscape img,.explore-card-photo').all():
   image.scroll_into_view_if_needed()
   image.evaluate('(img)=>img.decode()')
   assert image.evaluate('(img)=>img.naturalWidth > 0')
  assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),f'overflow {width}'
  for a in page.locator('a[href^="#"]').all():
   href=a.get_attribute('href');assert page.locator(href).count()==1,href
  if width <= 760:
   assert page.locator('.beaver-vehicle-gallery').evaluate('(e)=>getComputedStyle(e).gridTemplateColumns.split(" ").length')==1
  for path in ['confidentialite.html','assistance.html','mentions-legales.html']:
   assert page.request.get(os.environ.get('BASE_URL','http://127.0.0.1:8000')+'/'+path).status==200
  print(json.dumps({'viewport':[width,height],'horizontalOverflow':False,'backgrounds':8,'vehicles':4}))
  page.close()
 page=browser.new_page(locale='fr-FR',viewport={'width':390,'height':844},reduced_motion='reduce')
 page.goto(os.environ.get('BASE_URL', 'http://127.0.0.1:8000'),wait_until='domcontentloaded')
 assert page.locator('.intro').count()==0
 assert page.locator('.welcome-hero').is_visible()
 assert page.locator('.explore-pending').count()==0
 print('Reduced motion: pass; JS errors:',errors)
 assert not errors
 browser.close()
