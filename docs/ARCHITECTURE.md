# JARVIS Online

A aplicação desktop permanece em `JARVIS/`. A nova aplicação independente reside em `online/`. O navegador acessa a API de mesma origem. PostgreSQL armazena contas, sessões, conversas, memórias, tarefas e dispositivos. O worker consulta a fila persistente e utiliza três slots com leases. O agente opcional consulta a API por HTTPS e aceita exclusivamente leitura de metadados em raízes configuradas localmente.

O chat envia contexto limitado ao provedor OpenAI pelo backend. A resposta é transmitida por SSE e persistida ao encerrar. A memória automática é opt-in e aceita comandos explícitos “lembre que”, com filtro heurístico de segredos. A recuperação utiliza sobreposição lexical. Os seis papéis do NEXUS executam etapas textuais com dependências. A etapa supervisionada exige aprovação.

Integrações legadas permanecem no desktop. A API online não disponibiliza ferramentas de shell nem credenciais dessas integrações. O serviço funciona sem dispositivos conectados.
