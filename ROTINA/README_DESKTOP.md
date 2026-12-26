# ROTINA Desktop — Linux

Interface independente em uma janela nativa, com o mesmo backend REST e os mesmos dados usados pelo JARVIS.

## Instalação (Kali / Mint)

No diretório ROTINA:

```bash
chmod +x install_linux.sh
./install_linux.sh
```

Em distribuições Debian/Kali, caso faltem bibliotecas gráficas: `sudo apt install python3-venv python3-gi gir1.2-webkit2-4.1` (o nome do pacote WebKit pode variar com a versão). O aplicativo aparece como **ROTINA** no menu e abre sem aba de navegador. Também pode ser iniciado com `~/.local/bin/rotina-desktop`.

## Atualizações automáticas

Em instalações obtidas por `git clone https://github.com/limazk/JARVIS.git`, o launcher procura e aplica atualizações ao abrir, mesmo se um servidor ROTINA já estiver em execução. Nesse caso, o backend em memória só passa para a nova versão após reiniciar o serviço. O atualizador usa apenas `origin/main` oficial, valida a origem e executa **Git fast-forward**. Não atualiza branches de desenvolvimento nem repositórios com modificações rastreadas, e não usa `reset --hard`.

Se houver um serviço systemd ativo, a janela se conecta ao serviço sem encerrá-lo. Para atualizar o servidor que roda no systemd, reinicie-o após uma atualização de código (não é feito automaticamente para não interromper sessões).

**Dados e senhas:** `data.json`, `config.json` e arquivos locais devem permanecer fora do controle de versão (conforme .gitignore). Faça backup desses arquivos regularmente. Atualização de código nunca substitui dados intencionalmente.

Para desativar o auto-update: `ROTINA_AUTO_UPDATE=0 ~/.local/bin/rotina-desktop`. Para porta alternativa: `ROTINA_PORT=9000 ~/.local/bin/rotina-desktop`. Porta padrão: **8766**, evitando conflito conhecido com ATLAS LIFE em 8765.

## Limites conhecidos

- O mecanismo atualiza **instalações via Git**; diretórios copiados, ZIPs e pacotes instalados não são autoatualizados.
- Não distribui ainda binários .deb/AppImage nem executa atualização em segundo plano com app aberto.
- Exige conexão para buscar novidades; funciona offline com a versão instalada.
