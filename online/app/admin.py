import argparse
import getpass
from .db import Session, User, Slot
from .security import hasher

def main():
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=['create-user','init-slots'])
    p.add_argument('--email')
    a=p.parse_args()
    with Session.begin() as db:
        if a.command=='init-slots':
            for i in range(1,4):
                if not db.get(Slot,i): db.add(Slot(id=i))
        else:
            if not a.email: p.error('--email obrigatório')
            email=a.email.strip().lower()
            if db.query(User).filter_by(email=email).first(): p.error('Conta existente')
            password=getpass.getpass('Senha (mínimo 12 caracteres): ')
            if len(password)<12 or password!=getpass.getpass('Confirme a senha: '): p.error('Senha inválida')
            db.add(User(email=email,password=hasher.hash(password)))

if __name__=='__main__': main()
