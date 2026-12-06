# freela_02_automacao_rotinas

Automacao local em Python no Termux para apoio a rotinas diarias de freela, triagem de arquivos e geracao de relatorios executivos.

## Estrutura do projeto
- `rotinas.py`: triagem automatica por categoria, detecao de duplicados via SHA-256, modo de simulacao (`--dry-run`) e registro de log.
- `relatorios.py`: geracao de relatorios sincronizados em CSV (UTF-8 BOM com separador `;`), JSON estruturado e resumo executivo em Markdown.
- `rodar.sh`: script de execucao rapida garantindo as pastas de trabalho.
- `entrada/`: arquivos recebidos para triagem.
- `saida/`: arquivos organizados por categoria, `_duplicados/` e relatorios gerados.
- `logs/`: historico de hashes (`hashes_vistos.json`) e log de execucoes (`execucoes.log`).

## Como usar
- Execucao completa: `./rodar.sh` ou `python rotinas.py`
- Simulacao sem mover arquivos: `python rotinas.py --dry-run`
