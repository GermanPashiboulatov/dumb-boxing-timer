# Собирает страницу приложения из concepts/prototype-A.html:
#   app/web/       — для Android (assets APK);
#   app/build/pwa/ — веб-версия, эту папку выкладывать на хостинг.
# Из прототипа берутся стили приложения, данные, экраны, звуки и движок таймера;
# доска проверки, рамки устройств и иконки не берутся.
# Запуск: python build_web.py
import hashlib, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
SRC = os.path.join(ROOT, 'concepts', 'prototype-A.html')
WEB = os.path.join(HERE, 'web')
PWA = os.path.join(HERE, 'build', 'pwa')
PWA_SRC = os.path.join(HERE, 'pwa')
# записанные звуки user1/user2: гонги Zvukipro.com (только у автора, только Android) или колокола CC0
GONGS = os.path.join(ROOT, 'concepts', 'sounds', 'gongs.js')
BELLS = os.path.join(HERE, 'sounds', 'bells.js')

src = open(SRC, encoding='utf-8').read()


def between(text, start, end):
    i = text.index(start)
    j = text.index(end, i)
    return text[i:j]


css_app = between(src, '/* app */', '</style>')
css_root = re.search(r':root\{[^}]*\}', src).group(0)
css_app = css_root + '\n' + css_app
js = src[src.index('<script>') + len('<script>'):src.rindex('</script>')]
data_screens = between(js, '/* ================= data ================= */', '/* ================= overlap check ================= */')
data_screens = re.sub(r"function phoneHTML.*\n", '', data_screens)
data_screens = re.sub(r"function coverHTML.*\n", '', data_screens)
engine = between(js, '/* ================= live app ================= */', '/* ================= board ================= */')

# движок: один экран вместо двух рамок
engine = engine.replace(
    "const phoneHost=document.getElementById('livePhoneHost'),coverHost=document.getElementById('liveCoverHost');",
    "const phoneHost=document.getElementById('host'),coverHost=phoneHost;")
r0 = engine.index('function renderPhone(){')
r1 = engine.index('function setPhase(')
engine = engine[:r0] + '/*RENDER*/\n' + engine[r1:]
engine = re.sub(r"coverHost\.addEventListener\('click'.*\n", '', engine)
engine = re.sub(r"document\.getElementById\('spd'\).*\n", '', engine)
engine = engine.replace("phoneHost.addEventListener('click',e=>{",
                        "phoneHost.addEventListener('click',e=>{\n  if(MODE==='cover'){coverTap(e);return}")
engine = engine.replace("function playAction(k){", "function playAction(k){if(MUTE)return;")
engine = engine.replace("const sig={", "const sig0={")
engine = engine.replace("let lastT=performance.now();", "const sig={interval:()=>{if(!MUTE)sig0.interval()},warn:()=>{if(!MUTE)sig0.warn()},count:()=>{if(!MUTE)sig0.count()}};\nlet lastT=performance.now();")
# тик: после долгой паузы (экран гас, складывание) прокрутить время молча
engine = engine.replace("const prev=live.left;live.left-=dt*live.speed;",
                        "if(dt>2){fastForward(dt);save();render();return}\n  const prev=live.left;live.left-=dt*live.speed;")
engine = engine.replace("if(key!==live.lastShown){live.lastShown=key;",
                        "if(key!==live.lastShown){live.lastShown=key;save();")

for must in ['/*RENDER*/', "if(MODE==='cover')", 'if(MUTE)return;', 'fastForward(dt)', 'save();render']:
    if must not in engine:
        sys.exit('не нашёл место для правки: ' + must)

app_js = r'''
/* ================= обёртка приложения ================= */
let MODE='phone',MUTE=false,SC=1;
const NATIVE=window.Native||null;
if(NATIVE){navigator.vibrate=p=>{try{NATIVE.vibrate(JSON.stringify(Array.isArray(p)?p:[p]))}catch(e){}return true}}
// не гасить экран: Android — через Native, веб-версия — webAwake
function keepAwake(){const on=!!cfg.awake;if(NATIVE){try{NATIVE.keepAwake(on)}catch(e){}}else if(window.webAwake)webAwake(on)}
// отступ под строку состояния: настройка «Ниже строки состояния», есть только в установленной веб-версии на iOS (SBAR, #sa)
const TOP=()=>{const p=window.SBAR&&cfg.sbar&&document.getElementById('sa');return p?parseFloat(getComputedStyle(p).paddingTop)||0:0};
// высота окна без строки состояния и подсказки об установке (подсказка бывает только во вкладке браузера)
const AH=()=>{const h=document.getElementById('hint');return(h?h.getBoundingClientRect().top-12:innerHeight)-TOP()};
// Режимы: 'cover' — внешний экран (почти квадрат меньше 600px, Flip6 около 1.04 по H/W); иначе 'phone' (вертикаль 286×690)
// или 'land' (горизонталь LAND_W×LAND_H) — какая раскладка в этом окне получится крупнее (планшет, окно на компьютере).
// CV(): показывать раскладку внешнего экрана 286×298 — на внешнем экране и в горизонтали во время тренировки.
const CV=()=>MODE==='cover'||(MODE==='land'&&live.screen==='run');
function layout(){
  const ae=document.activeElement;if(ae&&ae.tagName==='INPUT'&&MODE!=='cover')return false;
  const W=innerWidth,H=AH();
  const r=H/W,m=r>=0.75&&r<1.4&&Math.max(W,H)<600?'cover':Math.min(W/LAND_W,H/LAND_H)>Math.min(W/286,H/690)?'land':'phone';
  const ch=m!==MODE;MODE=m;
  if(m==='cover'){SC=Math.min(W/286,H/298)}else if(m==='land'){SC=Math.min(W/LAND_W,H/LAND_H)}else{SC=Math.min(W/286,H/690)}
  return ch;
}
// поля окна вокруг экрана красим тем же цветом, что фон экрана (с учётом заливки фазой)
function paintBody(){const s=document.getElementById('scr');if(!s)return;
  const r=s.querySelector('.runscr'),bg=r&&getComputedStyle(r).backgroundColor;
  const fill=bg&&bg!=='rgba(0, 0, 0, 0)';
  if(fill)s.style.background=bg; // иначе по краю экрана просвечивает тёмный фон полоской
  document.body.style.background=fill?bg:getComputedStyle(s).backgroundColor}
function frame(inner,h){
  const W=innerWidth,H=AH(),f=F(cfg.font);
  let k=SC,w=286,hh,left,top=0;
  if(CV()){k=Math.min(W/286,H/298);hh=298;top=(H-298*k)/2}   // 286×298 по центру окна
  else if(MODE==='land'){hh=H/k;w=live.screen==='menu'?Math.min(LAND_MAXW,Math.floor(W/k)):Math.min(480,Math.floor(W/k))}
  else hh=Math.max(690,H/k);
  left=(W-w*k)/2;top+=TOP();
  setTimeout(paintBody,0);
  return `<div id="scr" class="scr A" style="--df:${f.css}${FB};--dw:${f.w};${themeVars(cfg)}left:${left}px;top:${top}px;width:${w}px;height:${hh}px;transform:scale(${k})">${inner}</div>`;
}
// горизонталь во время тренировки: касание как на внешнем экране (пауза/продолжить)
CLICK.unshift(e=>{if(MODE==='land'&&live.screen==='run'){coverTap(e);return true}return false});
CHANGE_HOOKS.push(layout); // настройка «Ниже строки состояния» меняет масштаб
function renderPhone(){
  if(CV())return;
  const inner=MODE==='land'&&live.screen==='menu'?scrLand(cfg):screenHTML();
  const st=phoneHost.querySelector('.scroll')?.scrollTop||0;
  phoneHost.innerHTML=frame(inner);
  const sc=phoneHost.querySelector('.scroll');if(sc)sc.scrollTop=st;
}
function renderCover(){
  if(!CV())return;
  phoneHost.innerHTML=frame(coverInner());
}
function render(){renderPhone();renderCover();save();keepAwake();if(window.afterRender)afterRender()}
function renderAll(){render()}
function fastForward(el){
  if(live.screen!=='run'||live.paused||live.phase==='done')return;
  MUTE=true;
  try{while(el>0&&live.phase!=='done'){if(live.left>el){live.left-=el;el=0}else{el-=live.left;live.left=0;endPhase()}}}finally{MUTE=false}
}
function save(){
  try{localStorage.setItem('bt_cfg',JSON.stringify(cfg));
    localStorage.setItem('bt_live',JSON.stringify({live:{screen:live.screen,phase:live.phase,idx:live.idx,left:live.left,dur:live.dur,paused:live.paused},t:Date.now()}))}catch(e){}
}
function restore(){
  loadCfg();
  try{const s=JSON.parse(localStorage.getItem('bt_live')||'null');
    if(s&&s.live&&s.live.screen==='run'&&s.live.phase!=='done'){Object.assign(live,s.live);fastForward((Date.now()-s.t)/1000)}}catch(e){}
}
window.goBack=function(){
  if(MODE==='cover'&&live.cover==='setup'&&live.screen!=='run'){live.cover='idle';render();return true}
  if(live.screen!=='run'&&live.screen!=='menu'){const b=backOf(live.screen);if(b){live.screen=b;render();return true}}
  if(live.screen==='run'&&live.phase!=='done'&&!live.paused){live.paused=true;render();return true}
  if(live.screen==='run'){live.screen='menu';render();return true}
  return false;
};
document.addEventListener('visibilitychange',()=>{if(document.hidden)save()});
addEventListener('resize',()=>{const ch=layout();if(ch||MODE==='cover'||!document.activeElement||document.activeElement.tagName!=='INPUT')render()});
let lastWH='';
setInterval(()=>{const wh=innerWidth+'x'+innerHeight;if(wh!==lastWH){lastWH=wh;const ae=document.activeElement;if(!ae||ae.tagName!=='INPUT'){layout();render()}}},300);
restore();layout();render();
document.fonts&&document.fonts.ready.then(()=>{for(const k in MET)delete MET[k];render()});
'''

# ---------------- веб-версия (PWA) ----------------
pwa_js = r'''
/* ================= веб-версия (PWA) ================= */
const IOS=/iP(hone|ad|od)/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1); // iPadOS выдаёт себя за Mac
const STANDALONE=matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches||navigator.standalone===true;
// iOS не прячет строку состояния (black-translucent: страница под ней); в настройках можно опустить экран ниже неё
window.SBAR=IOS&&STANDALONE;
// iOS 17+: звук и в беззвучном режиме
try{if(navigator.audioSession)navigator.audioSession.type='playback'}catch(e){}
// iOS останавливает AudioContext в фоне и при звонке
function wakeAudio(){if(AC&&AC.state!=='running')AC.resume().catch(()=>{})}
// wake lock снимается, когда страница скрыта; после отказа пробуем снова только по касанию или при возврате
const WL={on:false,s:null,busy:false,fail:false};
function wlGet(){if(!('wakeLock' in navigator)||!WL.on||WL.s||WL.busy||WL.fail||document.hidden)return;WL.busy=true;
  navigator.wakeLock.request('screen').then(s=>{if(!WL.on){s.release().catch(()=>{});return}WL.s=s;s.addEventListener('release',()=>{if(WL.s===s)WL.s=null})})
    .catch(()=>{WL.fail=true}).finally(()=>{WL.busy=false})}
window.webAwake=on=>{WL.on=on;if(on)wlGet();else if(WL.s){const s=WL.s;WL.s=null;s.release().catch(()=>{})}};
// «Назад» в Android: запись в истории, popstate → goBack(). Добавляем по касанию, иначе Chrome её пропускает
function armBack(){if(!(history.state&&history.state.bt))history.pushState({bt:1},'')}
addEventListener('popstate',()=>{if(window.goBack&&window.goBack())armBack()});
addEventListener('pointerdown',()=>{wakeAudio();WL.fail=false;wlGet()},true);
addEventListener('pointerup',armBack,true);
document.addEventListener('visibilitychange',()=>{if(!document.hidden){wakeAudio();WL.fail=false;wlGet()}});
// подсказка об установке: в iOS кнопки установки нет, только «Поделиться» → «На экран „Домой“»
const HINT={
 ios:{ru:'Установить: нажмите «Поделиться» <i class="ph ph-export"></i>, затем «На экран „Домой“»',en:'To install, tap Share <i class="ph ph-export"></i>, then “Add to Home Screen”',
      es:'Para instalar, toca Compartir <i class="ph ph-export"></i> y luego «Añadir a pantalla de inicio»',zh:'安装：点按“分享” <i class="ph ph-export"></i>，然后选择“添加到主屏幕”'},
 and:{ru:'Установить как приложение',en:'Install as an app',es:'Instalar como app',zh:'安装为应用'},
 btn:{ru:'Установить',en:'Install',es:'Instalar',zh:'安装'}};
let installEv=null;
addEventListener('beforeinstallprompt',e=>{e.preventDefault();installEv=e;afterRender()});
addEventListener('appinstalled',()=>{installEv=null;afterRender()});
function hintKind(){
  if(STANDALONE)return null;
  try{if(localStorage.getItem('bt_hint_off'))return null}catch(e){}
  if(MODE==='cover'||live.screen!=='menu')return null;
  return installEv?'and':IOS?'ios':null;
}
let hintShown='';
window.afterRender=function(){
  const k=hintKind(),key=k?k+cfg.lang:'';if(key===hintShown)return;hintShown=key;
  let el=document.getElementById('hint');
  if(!k){if(el){el.remove();layout();render()}return}
  if(!el){el=document.createElement('div');el.id='hint';document.body.appendChild(el)}
  const L=cfg.lang;
  el.innerHTML=`<span class="tx">${HINT[k][L]||HINT[k].en}</span>${k==='and'?`<button data-hint="go">${HINT.btn[L]||HINT.btn.en}</button>`:''}<button data-hint="x" aria-label="Close"><i class="ph ph-x"></i></button>`;
  el.onclick=e=>{const b=e.target.closest('[data-hint]');if(!b)return;
    if(b.dataset.hint==='go'&&installEv){installEv.prompt();installEv.userChoice.finally(()=>{installEv=null;afterRender()});return}
    if(b.dataset.hint==='x'){try{localStorage.setItem('bt_hint_off','1')}catch(e){}afterRender()}};
  layout();render();
};
if('serviceWorker' in navigator&&/^https?:$/.test(location.protocol))navigator.serviceWorker.register('sw.js').catch(e=>console.warn('sw',e));
// настройки и свои звуки не должны стираться браузером при нехватке места или долгом простое
if(navigator.storage&&navigator.storage.persist)navigator.storage.persisted().then(p=>p||navigator.storage.persist()).catch(()=>{});
'''

pwa_css = r'''
html,body{touch-action:manipulation;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;-webkit-text-size-adjust:100%}
input,textarea{-webkit-user-select:text;user-select:text}
#sa{position:fixed;visibility:hidden;pointer-events:none;padding-top:env(safe-area-inset-top)}
#hint{position:fixed;z-index:10;left:calc(12px + env(safe-area-inset-left));right:calc(12px + env(safe-area-inset-right));bottom:calc(12px + env(safe-area-inset-bottom));
  max-width:420px;margin:0 auto;display:flex;align-items:center;gap:10px;padding:10px 8px 10px 14px;border-radius:14px;
  background:#24272b;color:#f1f0ec;font:500 14px/1.35 'Golos Text',system-ui,sans-serif;box-shadow:0 6px 24px rgba(0,0,0,.45)}
#hint .tx{flex:1}#hint .tx i{font-size:16px;vertical-align:-3px}
#hint button{flex:none;border:0;border-radius:10px;font:600 14px 'Golos Text',system-ui,sans-serif;cursor:pointer}
#hint [data-hint=go]{background:#e3392d;color:#fff;padding:8px 12px}
#hint [data-hint=x]{background:none;color:#8e939a;font-size:18px;width:32px;height:32px;display:grid;place-items:center}
'''

# use-credentials: без него manifest запрашивается без cookie, и за Cloudflare Access вместо него приходит страница входа
PWA_HEAD = '''<link rel="manifest" href="manifest.webmanifest" crossorigin="use-credentials">
<meta name="theme-color" content="#0f1012">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Boxing Timer">
<meta name="description" content="A fully customizable boxing timer. As simple as it gets.">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="32x32" href="icons/favicon-32.png">
'''

MANIFEST = {
    'name': 'Dumb Boxing Timer',
    'short_name': 'Boxing Timer',
    'description': 'A fully customizable boxing timer. As simple as it gets.',
    'id': './',
    'start_url': './',
    'scope': './',
    # как в Android-приложении: без строки состояния и навигации (iOS так не умеет и откроет как standalone)
    'display': 'fullscreen',
    'orientation': 'any',
    'background_color': '#0f1012',
    'theme_color': '#0f1012',
    'categories': ['health', 'fitness', 'sports'],
    'icons': [
        {'src': 'icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
        {'src': 'icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
        {'src': 'icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
    ],
}

# имя кэша — хэш файлов: новая сборка заменяет старый кэш
SW = '''// собран app/build_web.py
const CACHE='bt-%s';
const FILES=%s;
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('bt-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET'||new URL(r.url).origin!==location.origin)return;
  // страница в кэше под './': хостинги перенаправляют /index.html на /
  const key=r.mode==='navigate'?'./':r;
  e.respondWith(caches.match(key,{ignoreSearch:true}).then(m=>m||fetch(r)))});
'''


def page(target, has_snd):
    head_extra = PWA_HEAD if target == 'pwa' else ''
    css_extra = pwa_css if target == 'pwa' else ''
    body_extra = '<div id="sa"></div>\n' if target == 'pwa' else ''
    snd = '<script src="gongs.js"></script>\n' if has_snd else ''
    extra_js = pwa_js if target == 'pwa' else ''
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no, viewport-fit=cover">
<title>Dumb Boxing Timer</title>
{head_extra}<link rel="stylesheet" href="fonts/fonts.css">
<link rel="stylesheet" href="ph/regular/style.css">
<link rel="stylesheet" href="ph/fill/style.css">
<link rel="stylesheet" href="ph/bold/style.css">
<style>
*{{box-sizing:border-box;margin:0;padding:0;-webkit-tap-highlight-color:transparent}}
html,body{{height:100%;background:#0f1012;overflow:hidden;overscroll-behavior:none}}
#host{{position:fixed;inset:0}}
#scr{{position:absolute;transform-origin:0 0;overflow:hidden}}
{css_app}{css_extra}
</style>
</head>
<body>
{body_extra}<div id="host"></div>
{snd}<script>
{data_screens}
{engine.replace('/*RENDER*/', '')}
{extra_js}{app_js}
</script>
</body>
</html>
'''


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8', newline='\n').write(text)


# ---------------- Android: app/web ----------------
# гонги Zvukipro.com не в git (условия сайта запрещают выкладывать файлы); нет их — колокола CC0, нет и их — без записанных звуков
snd_android = GONGS if os.path.exists(GONGS) else BELLS if os.path.exists(BELLS) else None
WEB_SND = os.path.join(WEB, 'gongs.js')
if snd_android:
    shutil.copyfile(snd_android, WEB_SND)
elif os.path.exists(WEB_SND):
    os.remove(WEB_SND)
write(os.path.join(WEB, 'index.html'), page('android', bool(snd_android)))
print('android:', 'gongs' if snd_android == GONGS else 'bells CC0' if snd_android else 'no recorded sounds',
      '|', os.path.getsize(os.path.join(WEB, 'index.html')) // 1024, 'KB')

# ---------------- веб-версия: app/build/pwa ----------------
# только колокола CC0: гонги Zvukipro.com на сайт выкладывать нельзя
if os.path.isdir(PWA):
    shutil.rmtree(PWA)
os.makedirs(PWA)
files = []


def put(rel, src_path):
    dst = os.path.join(PWA, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src_path, dst)
    files.append(rel)


for sub in ('fonts', 'ph'):
    for dp, _, fns in os.walk(os.path.join(WEB, sub)):
        for fn in sorted(fns):
            if fn.endswith(('.woff2', '.css')):
                rel = os.path.relpath(os.path.join(dp, fn), WEB).replace(os.sep, '/')
                put(rel, os.path.join(dp, fn))
for fn in sorted(os.listdir(os.path.join(PWA_SRC, 'icons'))):
    put('icons/' + fn, os.path.join(PWA_SRC, 'icons', fn))
has_bells = os.path.exists(BELLS)
if has_bells:
    put('gongs.js', BELLS)
put('privacy-policy.html', os.path.join(ROOT, 'store', 'privacy-policy.html'))
write(os.path.join(PWA, 'index.html'), page('pwa', has_bells))
files.append('index.html')
write(os.path.join(PWA, 'manifest.webmanifest'), json.dumps(MANIFEST, ensure_ascii=False, indent=1))
files.append('manifest.webmanifest')

h = hashlib.sha256()
for rel in sorted(files):
    h.update(rel.encode())
    h.update(open(os.path.join(PWA, rel), 'rb').read())
cached = ['./'] + sorted(f for f in files if f not in ('index.html', 'privacy-policy.html'))
write(os.path.join(PWA, 'sw.js'), SW % (h.hexdigest()[:12], json.dumps(cached, indent=0)))
size = sum(os.path.getsize(os.path.join(PWA, f)) for f in files) // 1024
print('pwa:', 'bells CC0' if has_bells else 'no recorded sounds (app/sounds/bells.js missing)', '|', len(files) + 1, 'files,', size, 'KB ->', os.path.normpath(PWA))
