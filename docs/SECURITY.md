# Segurança

Senhas são protegidas com Argon2. Tokens aleatórios de sessão e dispositivo são armazenados como SHA-256. Cookies são HttpOnly, SameSite=Strict e Secure em produção. Operações da API exigem cabeçalho CSRF de mesma origem. Recursos são filtrados pelo usuário autenticado. A API não habilita CORS. HTTPS é obrigatório em produção, atrás do proxy configurado. Use apenas um proxy confiável e mantenha o banco em rede privada.

O agente aceita uma operação estruturada de leitura de metadados. Caminhos são resolvidos contra raízes locais autorizadas e bloqueiam travessia e links externos. Revogue tokens pela interface. Não execute o agente como administrador. Os textos recebidos são dados e não autorizam ações locais.

A limitação de login e de frequência é por processo. Para múltiplas réplicas, configure rate limiting compartilhado na borda antes da exposição. A reserva diária de tokens e chamadas é transacional no banco. Custos são estimativas conservadoras dependentes da tarifa máxima configurada. Áudio possui cobrança própria do provedor. Revise tarifas e limites antes de habilitar uso real.

O filtro de segredos de memória é heurístico. Evite inserir credenciais em conversas ou arquivos. O banco e backups contêm dados privados. Restrinja acesso e use criptografia de disco e backup. Sessões expiram em 24 horas. Conversas e memórias permanecem até exclusão explícita. Anexos textuais permanecem até exclusão via API. Backups devem seguir a política de retenção definida pelo operador. Antes de uso público, execute revisão independente, testes de carga e verificação de restauração.

OPENAI_MODEL_PRICES aceita um objeto JSON com tarifas de entrada e saída por modelo, em USD por milhão de tokens. O relatório de chat usa o consumo informado pelo provedor quando disponível. O limite diário usa reservas estimadas. Para ativar o teto estimado em USD, configure também MAX_USD_PER_MILLION_TOKENS com a maior tarifa aplicável e DAILY_USD_LIMIT. A transcrição de áudio possui cobrança própria e deve ser limitada no provedor.
