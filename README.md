# formaAI

Site da formação **Processo científico e inteligência artificial: da ideação à divulgação científica** (2.ª edição, ESSAlcoitão, 2026/27), publicado com GitHub Pages.

## Atualizar datas, horários e salas

Edite apenas `assets/config.js`. Os campos vazios aparecem no site como "A definir".

## Estrutura

| Página | Ficheiro |
|---|---|
| Início | `index.html` |
| O curso | `curso.html` |
| Programa | `programa.html` |
| Sessões 1–6, com os prompts de cada sessão (reservado) | `sessao-1.html` … `sessao-6.html` |
| Avaliação (integrada em O curso) | `curso.html#avaliacao` |
| Recursos (ferramentas, ética, referenciais, bibliografia) | `recursos.html` |
| Inscrição | `inscricao.html` |
| Participantes (reservado) | `participantes.html` |
| Equipa | `equipa.html` |

Estilo em `assets/style.css`; comportamento (menu, datas, copiar, filtros, lista de verificação) em `assets/site.js`.

O site tem `noindex` e `robots.txt` para não aparecer em motores de pesquisa, mas continua acessível a quem tiver o endereço.

## Conteúdo reservado

As páginas `sessao-1.html` … `sessao-6.html` e `participantes.html` estão encriptadas (StatiCrypt) e só abrem com a palavra-passe dos formandos. Não as edite diretamente no GitHub: são geradas a partir de fontes que não estão neste repositório.

A inscrição é feita num Google Form (página `inscricao.html`); as respostas ficam numa folha Google Sheets na conta do coordenador.

`ferramentas.html`, `etica-recursos.html`, `prompts.html` e `avaliacao.html` redirecionam para as novas páginas.
