"""Conversão entre a lista de prompts de uma sessão e o Google Doc «Prompts — Sessão N» (exportado em Markdown)."""
import re

INSTR = ("Instruções (este parágrafo é ignorado): cada prompt começa com um título no estilo «Título 2». "
         "Na linha seguinte pode indicar a etapa («Etapa: …»). Segue-se o texto do prompt. "
         "No fim pode acrescentar um parágrafo «Nota: …», que aparece por baixo do prompt no site. "
         "Para retirar todos os prompts da sessão, apague todos os títulos.")

def para_markdown(prompts):
    out = [f"_{INSTR}_", ""]
    for p in prompts:
        out += [f"## {p['titulo']}", "", f"Etapa: {p['etapa']}", ""]
        out += [p["texto"].replace("\n", "\n\n").replace("\n\n\n\n", "\n\n"), ""]
        if p.get("nota"):
            out += [f"Nota: {p['nota']}", ""]
    return "\n".join(out)

_ESC = re.compile(r"\\([\\`*_{}\[\]()#+\-.!<>|~=])")

def _limpa(t):
    t = _ESC.sub(r"\1", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", t)
    t = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"\1", t)
    return t

def de_markdown(md, etapa_omissao=""):
    """Devolve a lista de prompts; lista vazia se o documento não tiver títulos."""
    prompts, cur = [], None
    for raw in md.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^\s{0,3}#{1,3}\s+(.*?)\s*#*\s*$", raw)
        if m and _limpa(m.group(1)).strip():
            cur = {"titulo": _limpa(m.group(1)).strip(), "linhas": []}
            prompts.append(cur)
        elif cur is not None:
            cur["linhas"].append(raw)
    res = []
    for p in prompts:
        paras, buf = [], []
        for l in p["linhas"] + [""]:
            if l.strip(): buf.append(_limpa(l.rstrip()))
            elif buf: paras.append("\n".join(buf)); buf = []
        etapa, nota = etapa_omissao, ""
        if paras and re.match(r"(?i)^etapa\s*:", paras[0]):
            etapa = paras.pop(0).split(":", 1)[1].strip() or etapa_omissao
        if paras and re.match(r"(?i)^nota\s*:", paras[-1]):
            nota = paras.pop().split(":", 1)[1].strip()
        texto = "\n\n".join(paras).strip()
        # parágrafos de lista exportados com marcador: manter como texto simples
        texto = re.sub(r"(?m)^[ \t]*[*+-][ \t]+", "- ", texto)
        texto = re.sub(r"(?m)^[ \t]*(\d+)\\?[.)][ \t]+", r"\1. ", texto)
        texto = re.sub(r"\n\n(?=(?:- |\d+\. ))", "\n", texto)
        if texto:
            res.append({"titulo": p["titulo"], "etapa": etapa, "texto": texto, "nota": nota})
    return res
