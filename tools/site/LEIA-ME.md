# Gerador do site e materiais das sessões

O repositório é público, por isso o código que gera as páginas (com o conteúdo das sessões) está
encriptado em `fonte.enc`. Todos os comandos precisam de `FORMAAI_PASS` (palavra-passe do site) e de node/npx.

## Materiais (Google Drive)

Pasta **formaAI – Materiais** no Google Drive, com uma subpasta por sessão (IDs em `materiais.json`).
Em cada subpasta:

- **Apresentação em PDF** — o PDF mais recente da pasta é publicado na página da sessão.
- **Google Doc «Prompts — Sessão N»** — substitui os prompts da sessão no site.
  Cada prompt começa com um título (estilo Título 2); linha opcional «Etapa: …»; texto; parágrafo final opcional «Nota: …».
  Um documento sem títulos deixa a sessão sem prompts próprios (na Sessão 6 aparece então a lista das sessões anteriores).

Sincronizar (o que a tarefa diária faz):

1. Para cada sessão, listar os ficheiros da subpasta e comparar `id` e `modifiedTime` com `materiais.json`.
2. PDF novo ou alterado: descarregar e correr
   `python3 -I tools/site/gerir.py pdf N ficheiro.pdf --nome "<título no Drive>" --drive-id <id> --modificado <modifiedTime>`
3. Doc de prompts novo ou alterado: exportar como `text/markdown` e correr
   `python3 -I tools/site/gerir.py prompts N ficheiro.md --drive-id <id> --modificado <modifiedTime>`
4. `python3 -I tools/site/gerir.py gerar`
5. Commit de `*.html`, `materiais/`, `tools/site/` e push.

## Proteção

- As páginas das sessões são encriptadas com StatiCrypt (mesmo sal de `tools/participantes/staticrypt.json`).
- Cada PDF é guardado em `materiais/` encriptado (AES-256-CBC). A chave deriva da palavra-passe e de um valor
  aleatório por ficheiro, e só aparece dentro da página da sessão, que também está encriptada.
- Nunca fazer commit de PDFs, CSV de inscrições ou da pasta temporária `/tmp/formaai-fonte`.

## Editar o conteúdo das páginas

    python3 -I tools/site/gerir.py fonte-abrir     # desencripta para /tmp/formaai-fonte/src
    # editar build.py, detalhe_sessoes.py, recursos_src.py …
    python3 -I tools/site/gerir.py gerar           # gera o site e volta a encriptar a fonte

A página de Participantes é gerada à parte por `tools/participantes/gerar.py`.
