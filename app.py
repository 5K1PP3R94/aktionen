import os, sqlite3, secrets, hmac, hashlib, io, time, zipfile, re
from pathlib import Path
from urllib.parse import urlparse
from fastapi import FastAPI, Request, Form, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from contextlib import contextmanager

ROOT=Path(__file__).parent
DATA=Path(os.environ.get('DATA_DIR', ROOT/'data')); DATA.mkdir(parents=True,exist_ok=True)
UPLOAD=DATA/'uploads'; UPLOAD.mkdir(exist_ok=True)
DB=DATA/'cars.sqlite3'
PASSWORD=os.environ.get('ADMIN_PASSWORD','')
SECRET=os.environ.get('SESSION_SECRET','') or secrets.token_hex(32)
SECURE=os.environ.get('COOKIE_SECURE','0')=='1'
DEMO=os.environ.get('DEMO_MODE','0')=='1'
Image.MAX_IMAGE_PIXELS=25_000_000
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
@contextmanager
def db():
    c=sqlite3.connect(DB)
    c.row_factory=sqlite3.Row
    try:
        with c: yield c
    finally: c.close()
with db() as c:
    c.execute('CREATE TABLE IF NOT EXISTS cars(id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT NOT NULL, image TEXT NOT NULL, status TEXT NOT NULL, created INTEGER NOT NULL)')

def token(payload): return payload+'.'+hmac.new(SECRET.encode(),payload.encode(),hashlib.sha256).hexdigest()
def auth(req):
    raw=req.cookies.get('preis_admin',''); parts=raw.split('.')
    if len(parts)!=3: return False
    try: return int(parts[0])>time.time() and hmac.compare_digest(raw,token('.'.join(parts[:2])))
    except ValueError: return False

def require(req):
    if not auth(req): raise HTTPException(401,'Bitte anmelden.')
    if req.method not in ('GET','HEAD'):
        if not hmac.compare_digest(req.headers.get('x-csrf-token',''),req.cookies.get('preis_admin','')): raise HTTPException(403,'Ungültige Anfrage.')

def valid_url(url):
    url=url.strip()
    if not url: return ''
    if len(url)>2048 or urlparse(url).scheme not in ('https','http') or not urlparse(url).hostname or any(ch.isspace() for ch in url): raise HTTPException(400,'Bitte eine gültige https://-Adresse eingeben.')
    return url

def rowdata(row):
    r=dict(row); r['image']='/media/'+r['id']; return r
@app.get('/')
def index(): return FileResponse(ROOT/'static/index.html')
@app.get('/admin')
def admin(): return FileResponse(ROOT/'static/admin.html',headers={'Cache-Control':'no-store'})
@app.get('/api/cars')
def public_cars():
    with db() as c: rows=[rowdata(r) for r in c.execute("SELECT * FROM cars WHERE status='active' ORDER BY created DESC,id DESC")]
    if not rows and DEMO: rows=[dict(id='demo',title='VW Polo · Beispielkarte',url='',image='/demo-card',status='demo')]
    return JSONResponse(rows,headers={'Cache-Control':'no-store'})
@app.get('/demo-card')
def demo_card():
    if not DEMO: raise HTTPException(404)
    return FileResponse(ROOT/'seed/demo-card.webp')
@app.get('/media/{id}')
def media(id:str,req:Request):
    with db() as c: row=c.execute('SELECT * FROM cars WHERE id=?',(id,)).fetchone()
    if not row or (row['status']!='active' and not auth(req)): raise HTTPException(404)
    return FileResponse(UPLOAD/row['image'],headers={'Cache-Control':'no-store'})
@app.get('/api/admin/session')
def session(req:Request): return JSONResponse({'authenticated':auth(req),'csrf':req.cookies.get('preis_admin','') if auth(req) else '','configured':bool(PASSWORD)},headers={'Cache-Control':'no-store'})
# Local single-process limiter. Production proxy should additionally rate-limit this endpoint.
attempts={}
@app.post('/api/admin/login')
def login(req:Request,password:str=Form(...)):
    if not PASSWORD: raise HTTPException(503,'ADMIN_PASSWORD ist noch nicht gesetzt.')
    ip=req.client.host if req.client else 'unknown'; now=time.time(); hist=[t for t in attempts.get(ip,[]) if now-t<300]
    if len(hist)>=8: raise HTTPException(429,'Zu viele Versuche. Bitte später erneut versuchen.')
    if not hmac.compare_digest(password.encode(),PASSWORD.encode()):
        attempts[ip]=hist+[now]; raise HTTPException(401,'Falsches Passwort.')
    attempts.pop(ip,None); value=token(str(int(now+43200))+'.'+secrets.token_hex(16)); resp=JSONResponse({'csrf':value}); resp.set_cookie('preis_admin',value,max_age=43200,httponly=True,secure=SECURE,samesite='strict',path='/'); return resp
@app.post('/api/admin/logout')
def logout(req:Request):
    require(req); resp=JSONResponse({'ok':True}); resp.delete_cookie('preis_admin',path='/');return resp
@app.get('/api/admin/cars')
def admin_cars(req:Request):
    require(req)
    with db() as c: return [rowdata(r) for r in c.execute('SELECT * FROM cars ORDER BY created DESC,id DESC')]
@app.post('/api/admin/cars')
def add(req:Request,title:str=Form(...),url:str=Form(''),status:str=Form('active'),image:UploadFile=File(...)):
    require(req); title=title.strip(); url=valid_url(url)
    if not title or len(title)>160 or status not in ('active','hidden','sold'): raise HTTPException(400,'Titel oder Status ungültig.')
    raw=image.file.read(12*1024*1024+1)
    if len(raw)>12*1024*1024: raise HTTPException(413,'Maximal 12 MB pro Karte.')
    try:
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ('PNG','JPEG','WEBP') or im.width*im.height>25_000_000: raise ValueError()
            im=ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((2200,2800)); buf=io.BytesIO(); im.save(buf,'WEBP',quality=94)
    except Exception: raise HTTPException(400,'Bitte eine gültige JPG-, PNG- oder WebP-Datei hochladen.')
    id=secrets.token_hex(12); filename=id+'.webp'; (UPLOAD/filename).write_bytes(buf.getvalue())
    try:
        with db() as c: c.execute('INSERT INTO cars VALUES(?,?,?,?,?,?)',(id,title,url,filename,status,time.time_ns()))
    except Exception: (UPLOAD/filename).unlink(missing_ok=True); raise
    return {'ok':True,'id':id}
@app.post('/api/admin/cars/{id}')
def update(id:str,req:Request,title:str=Form(...),url:str=Form(''),status:str=Form(...)):
    require(req); title=title.strip(); url=valid_url(url)
    if not title or len(title)>160 or status not in ('active','hidden','sold'): raise HTTPException(400,'Titel oder Status ungültig.')
    with db() as c:
        if not c.execute('UPDATE cars SET title=?,url=?,status=? WHERE id=?',(title,url,status,id)).rowcount: raise HTTPException(404)
    return {'ok':True}
@app.delete('/api/admin/cars/{id}')
def delete(id:str,req:Request):
    require(req)
    with db() as c:
        row=c.execute('SELECT image FROM cars WHERE id=?',(id,)).fetchone()
        if not row: raise HTTPException(404)
        c.execute('DELETE FROM cars WHERE id=?',(id,))
    (UPLOAD/row['image']).unlink(missing_ok=True); return {'ok':True}
@app.get('/api/admin/backup')
def backup(req:Request):
    require(req); import tempfile
    out=io.BytesIO()
    with tempfile.TemporaryDirectory() as temp:
        snapshot=Path(temp)/'cars.sqlite3'
        with sqlite3.connect(DB) as src,sqlite3.connect(snapshot) as dst: src.backup(dst)
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            z.write(snapshot,'cars.sqlite3')
            with sqlite3.connect(snapshot) as c:
                for (name,) in c.execute('SELECT image FROM cars'):
                    p=UPLOAD/name
                    if p.is_file(): z.write(p,'uploads/'+name)
    out.seek(0); return StreamingResponse(out,media_type='application/zip',headers={'Content-Disposition':'attachment; filename="preisfeiertage-backup.zip"','Cache-Control':'no-store'})
