#!/usr/bin/env python3
"""Gerador do site Ciênc·IA.

O código-fonte das páginas (que inclui o conteúdo das sessões) está encriptado em tools/site/fonte.enc,
porque o repositório é público. Tudo exige a variável de ambiente FORMAAI_PASS (palavra-passe do site).

Comandos:
  gerir.py estado                      mostra os materiais registados (JSON)
  gerir.py pdf N ficheiro.pdf --nome NOME --drive-id ID --modificado DATA
                                      encripta a apresentação da sessão N para materiais/
  gerir.py prompts N ficheiro.md --drive-id ID --modificado DATA
                                      importa os prompts da sessão N (Google Doc exportado em Markdown)
  gerir.py remover-pdf N / remover-prompts N
                                      retira o PDF da sessão / repõe os prompts pré-definidos
  gerir.py gerar                       gera todas as páginas e encripta as das sessões
  gerir.py fonte-abrir / fonte-fechar  desencripta / volta a encriptar a fonte (para editar o código)

Depois de «pdf», «prompts» ou de editar a fonte, correr «gerar»; a fonte é guardada automaticamente.
"""
import argparse, hashlib, io, json, os, re, secrets, shutil, subprocess, sys, tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
FONTE_ENC = HERE / "fonte.enc"
FONTE_SHA = HERE / "fonte.sha"
MATERIAIS = HERE / "materiais.json"
WORK = Path(os.environ.get("FORMAAI_WORK", "/tmp/formaai-fonte"))
SRC = WORK / "src"
SESSOES = [f"sessao-{n}.html" for n in range(1, 7)]
NAO_COPIAR = set(SESSOES) | {"participantes.html"}
sys.path.insert(0, str(REPO / "tools" / "participantes"))


def pw():
    p = os.environ.get("FORMAAI_PASS")
    if not p:
        sys.exit("Falta a variável de ambiente FORMAAI_PASS.")
    return p


def openssl(args, data):
    env = dict(os.environ, _FP=pw())
    r = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-pass", "env:_FP"] + args,
                       input=data, capture_output=True, env=env)
    if r.returncode:
        sys.exit("Erro do openssl (palavra-passe errada?): " + r.stderr.decode(errors="replace"))
    return r.stdout


def _tar(pasta):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as t:
        for p in sorted(pasta.rglob("*")):
            if p.is_dir() or "__pycache__" in p.parts:
                continue
            info = tarfile.TarInfo(str(p.relative_to(pasta)))
            data = p.read_bytes()
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def fonte_abrir():
    if SRC.exists():
        return
    data = openssl(["-d"], FONTE_ENC.read_bytes())
    SRC.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        for m in t.getmembers():
            if m.name.startswith("/") or ".." in Path(m.name).parts or not m.isfile():
                sys.exit("Arquivo da fonte inválido.")
        t.extractall(SRC)


def fonte_fechar():
    data = _tar(SRC)
    sha = hashlib.sha256(data).hexdigest()
    if FONTE_SHA.exists() and FONTE_SHA.read_text().strip() == sha:
        return False
    FONTE_ENC.write_bytes(openssl([], data))
    FONTE_SHA.write_text(sha + "\n")
    return True


def mat():
    return json.loads(MATERIAIS.read_text(encoding="utf-8"))


def guardar_mat(m):
    MATERIAIS.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_pdf(a):
    src = Path(a.ficheiro)
    data = src.read_bytes()
    if not data.startswith(b"%PDF"):
        sys.exit(f"{src} não é um PDF.")
    m = mat()
    s = m["sessoes"].setdefault(str(a.n), {})
    antigo = (s.get("pdf") or {}).get("ficheiro")
    nonce = secrets.token_hex(16)
    key = hashlib.sha256(f"{pw()}:{nonce}".encode()).hexdigest()
    iv = hashlib.sha256(f"iv:{nonce}".encode()).hexdigest()[:32]
    rel = f"materiais/sessao-{a.n}-{nonce[:10]}.bin"
    (REPO / "materiais").mkdir(exist_ok=True)
    r = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-K", key, "-iv", iv], input=data, capture_output=True)
    if r.returncode:
        sys.exit("Erro ao encriptar o PDF: " + r.stderr.decode(errors="replace"))
    (REPO / rel).write_bytes(r.stdout)
    if antigo and antigo != rel and (REPO / antigo).exists():
        (REPO / antigo).unlink()
    nome = re.sub(r'[\\/:*?"<>|]+', "-", a.nome or src.name).strip() or f"sessao-{a.n}.pdf"
    if not nome.lower().endswith(".pdf"):
        nome += ".pdf"
    s["pdf"] = dict(ficheiro=rel, nonce=nonce, nome=nome, tamanho=len(data),
                    drive_id=a.drive_id, modificado=a.modificado)
    guardar_mat(m)
    mb = len(data) / 1048576
    print(f"PDF da sessão {a.n} registado ({mb:.1f} MB).")
    if mb > 50:
        print("AVISO: ficheiro acima de 50 MB; o GitHub pode recusá-lo. Convém reduzir o tamanho do PDF.")


def cmd_prompts(a):
    from prompts_doc import de_markdown  # noqa
    fonte_abrir()
    ps = de_markdown(Path(a.ficheiro).read_text(encoding="utf-8"))
    d = SRC / "prompts"
    d.mkdir(exist_ok=True)
    (d / f"sessao-{a.n}.json").write_text(json.dumps(ps, ensure_ascii=False, indent=1), encoding="utf-8")
    m = mat()
    m["sessoes"].setdefault(str(a.n), {})["prompts"] = dict(drive_id=a.drive_id, modificado=a.modificado, total=len(ps))
    guardar_mat(m)
    print(f"Prompts da sessão {a.n}: {len(ps)} importados." + (" (sem títulos: a sessão fica sem prompts próprios)" if not ps else ""))


def cmd_remover_pdf(a):
    m = mat()
    s = m["sessoes"].setdefault(str(a.n), {})
    pdf = s.pop("pdf", None)
    if pdf and (REPO / pdf["ficheiro"]).exists():
        (REPO / pdf["ficheiro"]).unlink()
    guardar_mat(m)
    print(f"PDF da sessão {a.n} retirado." if pdf else f"A sessão {a.n} não tinha PDF.")


def cmd_remover_prompts(a):
    fonte_abrir()
    f = SRC / "prompts" / f"sessao-{a.n}.json"
    if f.exists():
        f.unlink()
    m = mat()
    m["sessoes"].setdefault(str(a.n), {}).pop("prompts", None)
    guardar_mat(m)
    print(f"Sessão {a.n}: repostos os prompts pré-definidos.")


def cmd_gerar(_):
    fonte_abrir()
    out = WORK / "out"
    enc = WORK / "enc"
    for p in (out, enc):
        shutil.rmtree(p, ignore_errors=True)
        p.mkdir(parents=True)
    shutil.copytree(REPO / "assets", out / "assets")
    env = dict(os.environ, FORMAAI_REPO=str(REPO))
    subprocess.run([sys.executable, "-I", str(SRC / "build.py"), str(out)], check=True, env=env, stdout=subprocess.DEVNULL)
    for f in sorted(out.iterdir()):
        if f.is_file() and f.name not in NAO_COPIAR and (f.suffix == ".html" or f.name == "robots.txt"):
            shutil.copy2(f, REPO / f.name)
    for n in SESSOES:
        shutil.copy2(out / n, enc / n)
    from gerar import LOCK_SVG  # mesmo ecrã de entrada da página de Participantes
    subprocess.run(["npx", "--yes", "staticrypt@3", *[str(enc / n) for n in SESSOES], "-p", pw(), "--short",
                    "--remember", "30", "-c", "staticrypt.json", "-d", str(REPO),
                    "--template-title", "Conteúdo reservado · Ciênc·IA",
                    "--template-instructions", LOCK_SVG + "Conteúdo de acesso reservado às pessoas inscritas na formação <em>Processo científico e inteligência artificial</em>. A palavra-passe é partilhada com as pessoas inscritas antes do início da formação. <a href='inscricao.html'>Formulário de inscrição</a>.",
                    "--template-placeholder", "Palavra-passe", "--template-button", "Entrar",
                    "--template-remember", "Lembrar-me neste dispositivo", "--template-error", "Palavra-passe incorreta.",
                    "--template-toggle-show", "Mostrar palavra-passe", "--template-toggle-hide", "Ocultar palavra-passe",
                    "--template-color-primary", "#2f6f6a", "--template-color-secondary", "#f7f8f7"],
                   check=True, stdout=subprocess.DEVNULL, cwd=REPO / "tools" / "participantes")
    for n in SESSOES:
        if "staticrypt" not in (REPO / n).read_text(encoding="utf-8", errors="ignore").lower():
            sys.exit(f"ERRO: {n} não ficou encriptada.")
    print("Fonte atualizada." if fonte_fechar() else "Fonte sem alterações.")
    print("GERADO")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("estado")
    for c in ("pdf", "prompts"):
        p = sp.add_parser(c)
        p.add_argument("n", type=int, choices=range(1, 7))
        p.add_argument("ficheiro")
        p.add_argument("--drive-id", default="")
        p.add_argument("--modificado", default="")
        if c == "pdf":
            p.add_argument("--nome", default="")
    for c in ("remover-pdf", "remover-prompts"):
        sp.add_parser(c).add_argument("n", type=int, choices=range(1, 7))
    sp.add_parser("gerar")
    sp.add_parser("fonte-abrir")
    sp.add_parser("fonte-fechar")
    a = ap.parse_args()
    sys.path.insert(0, str(HERE))
    if a.cmd == "estado":
        print(json.dumps(mat(), ensure_ascii=False, indent=2))
    elif a.cmd == "pdf":
        cmd_pdf(a)
    elif a.cmd == "prompts":
        cmd_prompts(a)
    elif a.cmd == "remover-pdf":
        cmd_remover_pdf(a)
    elif a.cmd == "remover-prompts":
        cmd_remover_prompts(a)
    elif a.cmd == "gerar":
        cmd_gerar(a)
    elif a.cmd == "fonte-abrir":
        fonte_abrir(); print(SRC)
    elif a.cmd == "fonte-fechar":
        print("Fonte atualizada." if fonte_fechar() else "Fonte sem alterações.")


if __name__ == "__main__":
    main()
