#!/usr/bin/env python3
"""Gera e encripta participantes.html a partir das inscrições (CSV do Google Forms).

Uso:  FORMAAI_PASS=... python3 -I tools/participantes/gerar.py inscricoes.csv
Usa equipa.html como molde (cabeçalho e rodapé do site).
Só volta a encriptar se a lista mudou (ver ultimo.sha).
"""
import csv, difflib, hashlib, html, os, re, subprocess, sys, tempfile, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK_SVG = '<svg width="150" style="display:block;margin:0 auto 1.2rem" viewBox="0 0 700 160" aria-hidden="true"><path fill="none" stroke="#18355d" stroke-dasharray="5 6" opacity="0.6" d="M50,88 C230,0 470,0 650,88" vector-effect="non-scaling-stroke" stroke-width="1.6"/><path fill="none" stroke="#b3d9d7" d="M50,112 C100.0,112 100.0,132 150,132 C200.0,132 200.0,112 250,112 C300.0,112 300.0,132 350,132 C400.0,132 400.0,112 450,112 C500.0,112 500.0,132 550,132 C600.0,132 600.0,112 650,112" vector-effect="non-scaling-stroke" stroke-width="1.6"/><circle fill="#f6f8fa" stroke="#00807c" cx="50" cy="112" r="20" vector-effect="non-scaling-stroke" stroke-width="1.6"/><circle fill="#f6f8fa" stroke="#00807c" cx="150" cy="132" r="20" vector-effect="non-scaling-stroke" stroke-width="1.6"/><circle fill="#f6f8fa" stroke="#00807c" cx="250" cy="112" r="20" vector-effect="non-scaling-stroke" stroke-width="1.6"/><circle fill="#f6f8fa" stroke="#00807c" cx="350" cy="132" r="20" vector-effect="non-scaling-stroke" stroke-width="1.6"/><circle fill="#f6f8fa" stroke="#00807c" cx="450" cy="112" r="20" vector-effect="non-scaling-stroke" stroke-width="1.6"/><circle fill="#f6f8fa" stroke="#00807c" cx="550" cy="132" r="20" vector-effect="non-scaling-stroke" stroke-width="1.6"/><circle fill="#f6f8fa" stroke="#00807c" cx="650" cy="112" r="20" vector-effect="non-scaling-stroke" stroke-width="1.6"/></svg>'
ROOT = HERE.parent.parent
E = html.escape

def norm(x):
    return "".join(c for c in unicodedata.normalize("NFD", x.lower()) if unicodedata.category(c) != "Mn")

def docentes():
    out = []
    for line in (HERE / "docentes_essa.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        slug, foto, nome, cat, dep = line.split("|")
        out.append(dict(slug=slug, nome=nome, cat=cat, dep=dep,
                        foto=None if "sem-foto" in foto else f"https://www.essa.pt/wp-content/uploads/{foto}"))
    return out

def overrides():
    """correspondencias.txt: linhas 'email|slug-do-docente' para casos que o nome não resolve."""
    f = HERE / "correspondencias.txt"
    out = {}
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "|" in line and not line.startswith("#"):
                e, slug = line.split("|", 1)
                out[e.strip().lower()] = slug.strip()
    return out

def match(primeiro, ultimo, email, docs, ov):
    if email.strip().lower() in ov:
        return next((d for d in docs if d["slug"] == ov[email.strip().lower()]), None)
    p, u = norm(primeiro).split(), norm(ultimo).split()
    if not p or not u: return None
    hits = [d for d in docs if p[0] in norm(d["nome"]).split() and u[-1] in norm(d["nome"]).split()]
    if len(hits) == 1: return hits[0]
    if hits: return None
    # tolerância a gralhas no último nome (ex.: "Loppes" -> "Lopes")
    near = [d for d in docs if p[0] in norm(d["nome"]).split()
            and any(difflib.SequenceMatcher(None, u[-1], t).ratio() >= 0.8 for t in norm(d["nome"]).split()[1:])]
    return near[0] if len(near) == 1 else None

def main(csv_path):
    docs = docentes()
    ov = overrides()
    rows, sem = [], []
    text = Path(csv_path).read_text(encoding="utf-8-sig")
    r = list(csv.reader(text.splitlines()))
    seen = set()
    for row in r[1:]:
        if len(row) < 5 or not row[1].strip(): continue
        if not row[4].strip().lower().startswith("sim"): continue
        key = row[3].strip().lower() or norm(row[1] + row[2])
        if key in seen: continue
        seen.add(key)
        nome = f"{row[1].strip()} {row[2].strip()}"
        d = match(row[1], row[2], row[3], docs, ov)
        if not d: sem.append(nome)
        rows.append((nome, d))
    rows.sort(key=lambda x: norm(x[0]))

    cards = ""
    for nome, d in rows:
        w = nome.split()
        ini = (w[0][0] + w[-1][0]).upper()
        if d and d["foto"]:
            av = (f'<span class="avatar photo"><img src="{d["foto"]}" alt="" loading="lazy" '
                  f'onerror="this.parentNode.classList.remove(\'photo\');this.parentNode.textContent=\'{ini}\'"></span>')
        else:
            av = f'<span class="avatar" aria-hidden="true">{ini}</span>'
        cat = f'{E(d["cat"])}<br>{E(d["dep"])}' if d else "Docente da ESSAlcoitão"
        if d and d["foto"]:
            cards += (f'<div class="participant-flip" tabindex="0" aria-label="{E(nome)}"><div class="flip-inner">'
                      f'<div class="card participant flip-front">{av}<h3>{E(nome)}</h3><p class="small muted">{cat}</p></div>'
                      f'<div class="flip-back" aria-hidden="true"><img src="{d["foto"]}" alt="" loading="lazy">'
                      f'<span class="flip-name">{E(nome)}</span></div></div></div>')
        else:
            cards += f'<div class="card participant">{av}<h3>{E(nome)}</h3><p class="small muted">{cat}</p></div>'
    if not cards:
        cards = '<div class="placeholder" style="grid-column:1/-1">Ainda não existem participantes a apresentar. A lista é atualizada diariamente com as novas inscrições.</div>'
    n = len(rows)
    lede = "Participantes na 2.ª edição da formação."
    main_html = f"""
<div class="page-head"><div class="wrap head-grid"><div><p class="eyebrow">Participantes</p><h1>Participantes na formação</h1><p class="lede">{lede}</p></div>{{motif_svg}}</div></div>
<section><div class="wrap"><div class="participants">{cards}</div><p class="small muted" style="margin-top:1.25rem">Informação pública retirada da <a href="https://www.essa.pt/escola/docentes/" target="_blank" rel="noopener">página de docentes</a> do site da ESSAlcoitão.</p></div></section>
"""
    shell = (ROOT / "equipa.html").read_text(encoding="utf-8")
    m = re.search(r'<svg class="motif motif-sm".*?</svg>', shell, flags=re.S)
    motif_svg = m.group(0) if m else ""
    main_html = main_html.replace("{motif_svg}", motif_svg)
    page = re.sub(r'<main id="conteudo">.*?</main>', lambda m: f'<main id="conteudo">{main_html}</main>', shell, flags=re.S)
    page = re.sub(r"<title>.*?</title>", "<title>Participantes · Ciênc·IA</title>", page, flags=re.S)
    page = page.replace(' aria-current="page"', "")
    page = page.replace('<a href="participantes.html">', '<a href="participantes.html" aria-current="page">')

    digest = hashlib.sha256(page.encode()).hexdigest()
    sha_file = HERE / "ultimo.sha"
    if sha_file.exists() and sha_file.read_text().strip() == digest and (ROOT / "participantes.html").exists():
        print(f"SEM ALTERACOES ({n} participantes)")
        return
    pw = os.environ.get("FORMAAI_PASS")
    if not pw: sys.exit("Falta a variável FORMAAI_PASS")
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "participantes.html"
        src.write_text(page, encoding="utf-8")
        subprocess.run(["npx", "--yes", "staticrypt@3", str(src), "-p", pw, "--short", "--remember", "30",
            "-c", "staticrypt.json", "-d", str(ROOT),
            "--template-title", "Conteúdo reservado · Ciênc·IA",
            "--template-instructions", LOCK_SVG + "Conteúdo de acesso reservado às pessoas inscritas na formação <em>Processo científico e inteligência artificial</em>. A palavra-passe será partilhada com os participantes antes do início da formação. <a href='inscricao.html'>Formulário de inscrição</a>.",
            "--template-placeholder", "Palavra-passe", "--template-button", "Entrar",
            "--template-remember", "Lembrar-me neste dispositivo", "--template-error", "Palavra-passe incorreta.",
            "--template-toggle-show", "Mostrar palavra-passe", "--template-toggle-hide", "Ocultar palavra-passe",
            "--template-color-primary", "#00807c", "--template-color-secondary", "#f6f8fa"],
            check=True, stdout=subprocess.DEVNULL, cwd=HERE)
    sha_file.write_text(digest + "\n")
    print(f"ATUALIZADO ({n} participantes)")
    if sem: print("SEM CORRESPONDENCIA NA LISTA DA ESSA:", "; ".join(sem))

if __name__ == "__main__":
    main(sys.argv[1])
