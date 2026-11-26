"""Local-only two-role inspection demo."""
import json
import os
import sys
from pathlib import Path
from django.conf import settings
from django.core.management import execute_from_command_line
from django.db import connection,transaction
from django.http import FileResponse,JsonResponse
from django.urls import path
from django.views.decorators.http import require_http_methods

ROOT=Path(__file__).resolve().parent
settings.configure(SECRET_KEY='field-ledger-local-synthetic-demo',DEBUG=False,
    ALLOWED_HOSTS=['localhost','127.0.0.1','testserver'],ROOT_URLCONF=__name__,
    DATABASES={'default':{'ENGINE':'django.db.backends.postgresql','NAME':os.getenv('PGDATABASE','fieldledger'),
        'HOST':os.getenv('PGHOST','localhost'),'PORT':os.getenv('PGPORT','55433'),
        'USER':os.getenv('PGUSER','demo'),'PASSWORD':os.getenv('PGPASSWORD','demo')}},
    MIDDLEWARE=['django.middleware.common.CommonMiddleware'])

SCHEMA="""
CREATE TABLE IF NOT EXISTS items(id text primary key, finding text not null, rev integer not null default 0);
CREATE TABLE IF NOT EXISTS operations(id uuid primary key, payload jsonb not null, result jsonb not null);
INSERT INTO items(id,finding) VALUES ('exit','Exit path clear'),('alarm','Alarm inspection pending') ON CONFLICT DO NOTHING;
"""
def snapshot(row):
    return dict(id=row[0],finding=row[1],rev=row[2])
@require_http_methods(['GET','POST'])
def items(request):
    if request.method=='GET':
        with connection.cursor() as cur:
            cur.execute('select * from items order by id')
            return JsonResponse([snapshot(r) for r in cur],safe=False)
    if request.content_type!='application/json':
        return JsonResponse({'error':'Expected JSON'},status=415)
    import uuid
    try:
        op=json.loads(request.body)
        key=str(uuid.UUID(op['op']))
        if op['role'] not in ('Inspector','Supervisor') or not isinstance(op['base'],int) or not isinstance(op['finding'],str) or not 0<len(op['finding'])<=4000:
            raise ValueError
    except (ValueError,TypeError,KeyError):
        return JsonResponse({'error':'Invalid edit'},status=400)
    with transaction.atomic(),connection.cursor() as cur:
        cur.execute('select pg_advisory_xact_lock(hashtextextended(%s,0))',[key])
        cur.execute('select payload::text,result::text from operations where id=%s',[key])
        prior=cur.fetchone()
        if prior:
            if json.loads(prior[0])!=op:
                return JsonResponse({'error':'Operation ID reused'},status=409)
            return JsonResponse(json.loads(prior[1]))
        cur.execute('select * from items where id=%s for update',[op['id']])
        row=cur.fetchone()
        if not row:
            return JsonResponse({'error':'Unknown item'},status=404)
        if row[2]!=op['base']:
            result=dict(state='conflict',item=snapshot(row))
        else:
            cur.execute('update items set finding=%s,rev=rev+1 where id=%s returning *',[op['finding'],op['id']])
            result=dict(state='synced',item=snapshot(cur.fetchone()))
        cur.execute('insert into operations values(%s,%s,%s)',[key,json.dumps(op),json.dumps(result)])
    return JsonResponse(result)

def asset(name,mime):
    return lambda request:FileResponse((ROOT/'static'/name).open('rb'),content_type=mime)
urlpatterns=[path('',asset('index.html','text/html')),path('app.js',asset('app.js','text/javascript')),
    path('sw.js',asset('sw.js','text/javascript')),path('items',items)]
if __name__=='__main__':
    if sys.argv[1:]==['seed']:
        import django
        django.setup()
        with connection.cursor() as cur:
            cur.execute(SCHEMA)
    else:
        execute_from_command_line(sys.argv)

