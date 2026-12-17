# Decisões

- Consolidar PR 5 por arquivos e integrar a cadeia 6/7 na branch de desenvolvimento. A main não foi alterada.
- Separar dependências online das dependências de áudio e GUI do desktop.
- Usar PostgreSQL como fila e armazenamento para reduzir serviços. Leases expirados falham de forma controlada, sem repetição automática de chamadas externas.
- Limitar execução local a metadados de arquivos. Integrações Google, GitHub, Spotify e ROTINA continuam no desktop e aparecem indisponíveis na interface online até implementação de OAuth e isolamento.
- Usar arquivos de texto como anexos iniciais. Formatos binários exigem validação adicional.
- Usar reservas conservadoras para limites de uso. A contagem de tokens é estimada por bytes e margem, sem conciliação com faturamento.
- A cópia local anterior e o pacote MVP citado não estavam presentes no checkout. A camada online foi implementada neste trabalho.
