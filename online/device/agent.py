"""Read-only device agent. Local configuration explicitly maps names to directories."""
import argparse
import getpass
import json
import os
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit

def safe_stat(roots, root, relative):
    if root not in roots or not relative or '\\' in relative or PureWindowsPath(relative).drive:
        raise ValueError('Caminho inválido')
    base=Path(roots[root]).resolve(strict=True)
    p=Path(relative)
    if p.is_absolute() or '..' in p.parts: raise ValueError('Caminho inválido')
    target=(base/p).resolve(strict=True)
    if not target.is_relative_to(base): raise ValueError('Fora da pasta autorizada')
    st=target.stat()
    return {'size':st.st_size,'modified':st.st_mtime,'directory':target.is_dir()}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--url',required=True)
    p.add_argument('--roots',required=True,help='JSON local com nomes e caminhos permitidos')
    a=p.parse_args()
    url=a.url.rstrip('/')
    parsed=urlsplit(url)
    if parsed.scheme!='https' and not (parsed.scheme=='http' and parsed.hostname in ('localhost','127.0.0.1')):
        p.error('HTTPS obrigatório')
    roots=json.loads(Path(a.roots).read_text(encoding='utf-8'))
    token=getpass.getpass('Token do dispositivo: ')
    def post(path,data=None):
        req=urllib.request.Request(url+path,data=json.dumps(data or {}).encode(),method='POST',
            headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=20,context=ssl.create_default_context()) as r:
            return json.load(r)
    delay=5
    while True:
        try:
            for job in post('/device/poll')['jobs']:
                try:
                    if job['operation']!='stat': raise ValueError('Operação desconhecida')
                    result=json.dumps(safe_stat(roots,job['root'],job['path']))
                except (OSError,ValueError,KeyError):
                    result='Operação negada ou caminho indisponível'
                post('/device/jobs/'+job['id'],{'result':result})
            delay=5
        except urllib.error.HTTPError as e:
            if e.code in (401,403): raise SystemExit('Dispositivo revogado ou não autorizado')
            delay=min(delay*2,60)
        except (OSError,ValueError):
            delay=min(delay*2,60)
        time.sleep(delay)

if __name__=='__main__': main()
