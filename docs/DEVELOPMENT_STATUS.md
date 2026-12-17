# Estado de desenvolvimento

Branch feature/jarvis-online. Base verificada 13e424b31ea096ef892b896022c22ee597e50fbd. PRs 5, 6 e 7 estavam abertos durante a auditoria. PR 7 depende de 6. Política de terminal do PR 5 consolidada por arquivos. Sem merge na main ou deploy.

Implementados API, autenticação, persistência, streaming, memória, fila NEXUS textual, PWA, voz básica, agente de metadados, migrações, Docker e documentação. Os testes desktop foram executados em Python 3.12 com dependências de teste selecionadas.

Pendências de homologação incluem PostgreSQL e Docker reais, interface em dispositivos físicos, voz e OpenAI com credenciais, integração OAuth dos serviços externos e instaladores nativos do agente. A consolidação local ee36f5a e o pacote MVP não foram recuperados. O estado geral é parcial até essas verificações e implementações.

## Verificação local

- Desktop: 388 testes aprovados.
- Online: 7 testes aprovados em SQLite.
- Alembic: migração e verificação de esquema aprovadas em SQLite.
- JavaScript: verificação sintática aprovada.
- A tentativa de PostgreSQL local foi bloqueada pela restrição de sockets Unix do ambiente. Docker não estava instalado. O workflow de CI inclui migração em PostgreSQL.

## Auditoria incremental — 17/12/2026

- GitHub: a branch `feature/jarvis-online` já existia e estava 24 commits à frente da `main` antes desta intervenção, sem commits pendentes da `main`.
- Adicionada a suíte `online/tests/test_device_security.py` (commit `2f321c06`) cobrindo leitura autorizada, travessia, caminhos absolutos, raiz desconhecida e symlinks internos/externos.
- **Execução pendente:** a escrita remota foi confirmada, mas o ambiente desta sessão não permitiu clonar o repositório por DNS; portanto nenhum teste novo foi declarado aprovado.
- **Segurança pendente:** verificar resistência a trocas de symlink entre resolução e `stat` (TOCTOU) para operações em diretórios modificáveis por outros processos, e homologar agente em Windows/Linux reais.
- **Operação pendente:** validar autenticação/streaming, fila e migrações em PostgreSQL e Docker reais, HTTPS via proxy, backups/restauração e revogação em dispositivos reais antes de qualquer deploy público.
- A branch `main` e a implantação pública permanecem inalteradas.
