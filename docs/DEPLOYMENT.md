# Operação

## Desenvolvimento

Em `online/`, crie um ambiente Python 3.12 e instale `requirements-dev.txt`. Para SQLite local, execute `alembic upgrade head`, `python -m app.admin init-slots` e `python -m app.admin create-user --email seu@email`. Inicie `uvicorn app.main:app --reload` e, em outro terminal, `python -m app.worker`. Abra http://localhost:8000. Para chamar a OpenAI, configure OPENAI_API_KEY apenas no ambiente do backend. Os testes simulam o provedor.

## Docker

Copie `online/.env.example` para `online/.env`. Substitua as senhas e ajuste DATABASE_URL com a mesma senha, codificada para URL. Execute em `online/`:

```sh
docker compose build
docker compose up -d db
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.admin init-slots
docker compose run --rm api python -m app.admin create-user --email seu@email
docker compose up -d
```

Para produção, configure DOMAIN e DNS, mantenha os segredos fora do Git e use `docker compose -f compose.yaml -f compose.prod.yaml up -d` após as migrações. Requer Docker Compose recente com suporte a !reset. Caddy solicita TLS automaticamente. Não foi realizado deploy público. Verifique o acesso HTTPS e a origem encaminhada antes de liberar usuários.

## Backup e atualização

Em `online/`, `sh ops/backup.sh /caminho/novo.dump` cria backup privado sem sobrescrever arquivos. `sh ops/restore.sh /caminho/novo.dump banco_novo` restaura em banco novo. Os scripts usam o compose de desenvolvimento para acessar o serviço db. Teste a restauração e guarde cópias criptografadas fora do servidor. Antes de atualizar, faça backup, registre a imagem e a revisão atuais, pare o worker, aplique migrações e reinicie. Em falha, interrompa os serviços e restaure a versão anterior com banco compatível em ambiente separado. Não execute downgrade destrutivo sobre dados reais.

## Agente

Na interface, cadastre um dispositivo e copie o token exibido uma vez. Em Windows ou Linux, execute `python online/device/agent.py --url https://seu-dominio --roots roots.json`. Informe o token no prompt. Exemplo de roots.json local `{"docs":"/home/usuario/Documentos"}`. Use caminhos apropriados ao sistema. O agente funciona em primeiro plano e deve ser reiniciado após desligamento. Revogue pela interface quando necessário.

## Custos

Consulta de preços em 17/12/2026. A [Render](https://render.com/hosting/postgresql) apresenta web a partir de US$ 7/mês e PostgreSQL a partir de US$ 6/mês, mais armazenamento a US$ 0,30/GB/mês. Um worker separado tem custo adicional, assim como tráfego e OpenAI. A [Railway](https://docs.railway.com/pricing/plans) informa mínimo Hobby de US$ 5/mês com crédito de uso equivalente. O consumo excedente é cobrado. Valores são referências, sujeitos a alteração. Nenhum serviço foi contratado.
