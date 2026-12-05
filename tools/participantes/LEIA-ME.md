# Atualização da página de Participantes

Corre todos os dias (tarefa agendada). Passos:

1. Exportar como CSV a folha Google Sheets "formaAI — Inscrições (respostas)" (ID `1t-4mBbkizd9g_-nlyLxbnlWho1l3xleFJMAuN0bIRoc`).
2. `FORMAAI_PASS=<palavra-passe> python3 -I tools/participantes/gerar.py inscricoes.csv`
3. Se o script disser `ATUALIZADO`, fazer commit e push de `participantes.html` e `tools/participantes/ultimo.sha`.

Se alguém não for reconhecido (nome diferente do site da ESSA), acrescente uma linha `email|slug` em `correspondencias.txt`.

Só entram as pessoas que responderam "Sim" à autorização (as respostas antigas "Sim, autorizo" também contam). A fotografia e a categoria vêm de `docentes_essa.txt` (página de docentes da ESSA). O CSV das inscrições nunca é guardado no repositório.
