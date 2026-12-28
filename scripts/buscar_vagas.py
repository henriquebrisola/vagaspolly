#!/usr/bin/env python3
"""
Busca automatizada de vagas aderentes ao currículo de Pollyana Santana da Silva
(Engenharia Mecânica | Projetos/CAPEX | Processos Industriais | Qualidade | CFD)
e envio por e-mail via SMTP.
"""

import datetime
import html
import json
import os
import re
import smtplib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
}

DEFAULT_SEARCHES = [
    ("Engenheiro Mecanico Junior", "Jundiaí, São Paulo, Brazil"),
    ("Engenheiro de Projetos Junior", "Jundiaí, São Paulo, Brazil"),
    ("Analista de Engenharia Projetos", "Jundiaí, São Paulo, Brazil"),
    ("Engenheiro CAPEX", "Jundiaí, São Paulo, Brazil"),
    ("Engenheiro de Processos Junior", "Jundiaí, São Paulo, Brazil"),
    ("Engenheiro de Qualidade Junior", "Jundiaí, São Paulo, Brazil"),
    ("Engenheiro Mecanico SolidWorks", "Jundiaí, São Paulo, Brazil"),
    ("Engenheiro Mecanico Junior", "Campinas, São Paulo, Brazil"),
    ("Engenheiro de Projetos Junior", "Campinas, São Paulo, Brazil"),
    ("Engenheiro de Processos Junior", "Campinas, São Paulo, Brazil"),
    ("Engenheiro CFD", "Brazil"),
    ("Engenheiro CAE Simulacao", "Brazil"),
    ("Trainee Engenharia", "São Paulo, Brazil"),
]

JUNDIAI_CAMPINAS_CITIES = [
    "jundiaí", "jundiai", "louveira", "vinhedo", "itupeva", "cajamar",
    "várzea paulista", "varzea paulista", "campo limpo", "itatiba", "cabreúva",
    "cabreuva", "campinas", "valinhos", "indaiatuba", "hortolândia",
    "hortolandia", "sumaré", "sumare", "jaguariúna", "jaguariuna",
    "paulínia", "paulinia", "americana", "sorocaba", "porto feliz",
    "salto", "itu", "atibaia", "bragança paulista",
]

SP_METRO_CITIES = [
    "são paulo", "sao paulo", "barueri", "osasco", "guarulhos",
    "diadema", "santo andré", "são bernardo", "são caetano", "cotia",
    "alphaville", "taboão", "santana de parnaíba",
]

EXCLUDE_TITLE_WORDS = [
    "estágio", "estagio", "estagiári", "estagiari", "aprendiz",
    "sênior", "senior", " sr", "sr.", "gerente", "coordenador", "diretor",
    "líder", "lider", "supervisor", "especialista", "head ", "manager",
    "lead ", "principal", "técnico", "tecnico", "técnica", "tecnica",
    "operador", "auxiliar", "civil", "software", "dados", "data ",
    "elétric", "eletric", "automação", "automacao", "segurança do trabalho",
    "seguranca do trabalho", "agronom", "florestal", "ambiental",
    "computação", "computacao", "redes", "cloud", "devops", "qa ",
    "frontend", "backend", "fullstack", "vendas", "comercial", "vendedor",
    "financeiro", "contábil", "fiscal", "rh ", "marketing", "compras",
    "suprimentos", "arquitet", "predial", "obras", "estrutural", "saneamento",
    "pavimentos", "rodoviár", "geotec", "enferm", "médic", "farmac",
    "químic", "quimic", "soldador", "torneiro", "usinagem",
    "mecânico de manutenção", "mecanico de manutencao", "eletromecânico",
    "eletricista", "encarregado", "inspetor", "desenhista", "cadista",
    "pleno/sênior", "pl/sr", "assistente administrativo",
]

INCLUDE_TITLE_HINTS = [
    "mecânic", "mecanic", "projeto", "processo", "qualidade", "engenhari",
    "engenheir", "capex", "cfd", "cae", "simula", "trainee", "manufatura",
    "produção", "producao", "melhoria", "industrial", "produto", "p&d",
    "r&d", "mechanical", "project", "process", "quality", "manufacturing",
    "aplicação", "aplicacao",
]

SKILL_HIGHLIGHTS = [
    ("openfoam", 20, "OpenFOAM"),
    ("cfd", 18, "CFD"),
    ("elementos finitos", 14, "Elementos Finitos"),
    ("hypermesh", 16, "HyperMesh"),
    ("malha", 10, "Malhas Computacionais"),
    ("capex", 16, "CAPEX"),
    ("solidworks", 14, "SolidWorks"),
    ("comissionamento", 10, "Comissionamento"),
    ("retrofit", 10, "Retrofit"),
    ("fat", 6, "FAT/SAT"),
    ("pdca", 9, "PDCA"),
    ("ishikawa", 9, "Ishikawa"),
    ("5w2h", 9, "5W2H"),
    ("causa raiz", 9, "Análise de Causa Raiz"),
    ("auditoria", 8, "Auditorias Internas"),
    ("não conformidade", 8, "Não Conformidades"),
    ("cpk", 10, "Cp/Cpk"),
    ("melhoria contínua", 8, "Melhoria Contínua"),
    ("engenharia mecânica", 12, "Eng. Mecânica"),
    ("mechanical engineering", 12, "Eng. Mecânica"),
    ("sap", 6, "SAP"),
    ("python", 7, "Python"),
    ("matlab", 7, "MATLAB"),
    ("inglês intermediário", 8, "Inglês Intermediário"),
]


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def fetch_url(url: str, retries: int = 3) -> str:
    delay = 1.5
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                time.sleep(delay)
                delay *= 2
                continue
            raise
        except Exception:
            if attempt < retries - 1:
                time.sleep(delay)
                delay *= 2
                continue
            raise
    return ""


def clean_html(text: str, preserve_newlines: bool = False) -> str:
    if preserve_newlines:
        text = re.sub(r"<br\s*/?>", "\n", text)
        text = re.sub(r"</p>|</li>|</div>", "\n", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    if preserve_newlines:
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n\s*\n+", "\n", text)
    else:
        text = re.sub(r"\s+", " ", text)
    return text.strip()


def search_linkedin_jobs(days_back: int, extra_keywords: list[str]) -> list[dict]:
    searches = list(DEFAULT_SEARCHES)
    for kw in extra_keywords:
        kw = kw.strip()
        if kw:
            searches.append((kw, "Jundiaí, São Paulo, Brazil"))
            searches.append((kw, "São Paulo, Brazil"))

    seconds = max(1, days_back) * 86400
    jobs: dict[str, dict] = {}

    for kw, loc in searches:
        params = urllib.parse.urlencode(
            {
                "keywords": kw,
                "location": loc,
                "f_TPR": f"r{seconds}",
                "start": 0,
            }
        )
        url = (
            "https://www.linkedin.com/jobs-guest/jobs/api/"
            f"seeMoreJobPostings/search?{params}"
        )
        try:
            body = fetch_url(url)
        except Exception as e:
            print(f"[WARN] Falha na busca ({kw} | {loc}): {e}", file=sys.stderr)
            time.sleep(1.0)
            continue

        cards = re.findall(r"<li[^>]*>(.*?)</li>", body, re.S)
        for card in cards:
            m_id = re.search(r'data-entity-urn="urn:li:jobPosting:(\d+)"', card)
            if not m_id:
                continue
            jid = m_id.group(1)
            if jid in jobs:
                continue

            m_title = re.search(
                r'class="base-search-card__title[^"]*"[^>]*>(.*?)</h3>', card, re.S
            )
            m_company = re.search(
                r'class="base-search-card__subtitle[^"]*"[^>]*>(.*?)</h4>', card, re.S
            )
            m_loc = re.search(
                r'class="job-search-card__location[^"]*"[^>]*>(.*?)</span>', card, re.S
            )
            m_date = re.search(
                r'<time[^>]*datetime="([^"]+)"[^>]*>(.*?)</time>', card, re.S
            )

            jobs[jid] = {
                "id": jid,
                "title": clean_html(m_title.group(1)) if m_title else "",
                "company": clean_html(m_company.group(1)) if m_company else "",
                "location": clean_html(m_loc.group(1)) if m_loc else "",
                "date_iso": m_date.group(1) if m_date else "",
                "date_txt": clean_html(m_date.group(2)) if m_date else "",
                "url": f"https://www.linkedin.com/jobs/view/{jid}/",
            }
        time.sleep(0.7)

    return list(jobs.values())


def is_jundiai_region(location: str) -> bool:
    loc_l = location.lower()
    return any(c in loc_l for c in JUNDIAI_CAMPINAS_CITIES)


def initial_score(job: dict) -> int:
    tl = job["title"].lower()
    locl = job["location"].lower()

    if any(ex in tl for ex in EXCLUDE_TITLE_WORDS):
        return -1
    if not any(inc in tl for inc in INCLUDE_TITLE_HINTS):
        return -1

    score = 0
    if any(c in locl for c in ["jundiaí", "jundiai", "louveira", "vinhedo", "itupeva", "cajamar", "várzea paulista", "campo limpo", "itatiba", "cabreúva"]):
        score += 35
    elif is_jundiai_region(locl):
        score += 25
    elif any(c in locl for c in SP_METRO_CITIES):
        score += 15
    elif "remoto" in locl or "remote" in locl or "brazil" in locl or "brasil" in locl:
        score += 10
    else:
        score += 4

    if any(w in tl for w in ["júnior", "junior", " jr", "jr.", "trainee", " i ", " i-", "associate", "entry"]):
        score += 24
    elif "pleno" in tl or " ii" in tl:
        score += 4
    else:
        score += 12

    if any(w in tl for w in ["mecânic", "mecanic", "mechanical"]):
        score += 20
    if any(w in tl for w in ["projeto", "project", "capex"]):
        score += 18
    if any(w in tl for w in ["cfd", "cae", "simula"]):
        score += 22
    if any(w in tl for w in ["processo", "process", "manufatura", "melhoria"]):
        score += 15
    if any(w in tl for w in ["qualidade", "quality"]):
        score += 14
    if "trainee" in tl:
        score += 14

    return score


def enrich_and_rescore(candidates: list[dict]) -> list[dict]:
    enriched = []
    for job in candidates:
        url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job['id']}"
        desc = ""
        try:
            body = fetch_url(url, retries=2)
            m_desc = re.search(
                r'class="show-more-less-html__markup[^"]*"[^>]*>(.*?)</div>',
                body,
                re.S,
            )
            if m_desc:
                desc = clean_html(m_desc.group(1), preserve_newlines=True)
        except Exception as e:
            print(f"[WARN] Falha ao detalhar vaga {job['id']}: {e}", file=sys.stderr)

        desc_l = desc.lower()
        # Filter out clearly mismatched roles discovered in description
        if desc_l:
            if any(bad in desc_l for bad in ["infraestrutura rodoviária", "ensino médio completo;\n", "superior completo em eng. metalúrgica, eng. materiais ou eng. química"]):
                if "mecânica" not in desc_l and "mecanica" not in desc_l:
                    time.sleep(0.8)
                    continue

        matched_skills = []
        bonus = 0
        for kw, pts, label in SKILL_HIGHLIGHTS:
            if kw in desc_l or kw in job["title"].lower():
                bonus += pts
                if label not in matched_skills:
                    matched_skills.append(label)

        work_mode = ""
        if "híbrido" in desc_l or "hibrido" in desc_l or "hybrid" in desc_l:
            work_mode = "Híbrido"
        elif "remoto" in desc_l or "remote" in desc_l or "home office" in desc_l:
            work_mode = "Remoto"
        elif "presencial" in desc_l:
            work_mode = "Presencial"

        job_copy = dict(job)
        job_copy["score"] = job["score"] + min(bonus, 60)
        job_copy["skills"] = matched_skills[:6]
        job_copy["work_mode"] = work_mode
        job_copy["snippet"] = (desc[:260].replace("\n", " ").strip() + "...") if len(desc) > 260 else desc.replace("\n", " ").strip()
        enriched.append(job_copy)
        time.sleep(0.9)

    enriched.sort(key=lambda x: (x["score"], x["date_iso"]), reverse=True)
    return enriched


def format_date_br(date_iso: str) -> str:
    if not date_iso or len(date_iso) < 10:
        return "Recente"
    try:
        dt = datetime.date.fromisoformat(date_iso[:10])
        return dt.strftime("%d/%m/%Y")
    except ValueError:
        return date_iso


def build_email_content(selected_jobs: list[dict], days_back: int) -> tuple[str, str]:
    now_str = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    region_jobs = [j for j in selected_jobs if is_jundiai_region(j["location"])]
    other_jobs = [j for j in selected_jobs if not is_jundiai_region(j["location"])]

    def render_card(idx: int, j: dict) -> str:
        mode_badge = f" &bull; {j['work_mode']}" if j.get("work_mode") else ""
        skills_html = ""
        if j.get("skills"):
            pills = "".join(
                f'<span style="display:inline-block;background:#eff6ff;color:#1d4ed8;border:1px solid #bfdbfe;border-radius:999px;padding:2px 8px;font-size:11.5px;margin:2px 4px 2px 0;">{html.escape(s)}</span>'
                for s in j["skills"]
            )
            skills_html = f'<div style="margin:6px 0 8px 0;">{pills}</div>'
        snippet_html = (
            f'<div style="font-size:13px;color:#334155;line-height:1.45;margin-bottom:8px;">{html.escape(j["snippet"])}</div>'
            if j.get("snippet")
            else ""
        )
        return f"""
        <div style="border:1px solid #e2e8f0;border-radius:8px;padding:14px 16px;margin-bottom:12px;background:#ffffff;">
          <div style="font-size:15px;font-weight:700;color:#1e3a8a;margin-bottom:4px;">
            {idx}. <a href="{j['url']}" style="color:#1e3a8a;text-decoration:none;">{html.escape(j['title'])}</a> — {html.escape(j['company'])}
          </div>
          <div style="font-size:12.5px;color:#475569;margin-bottom:6px;">
            <strong>Local:</strong> {html.escape(j['location'])}{mode_badge} &nbsp;|&nbsp;
            <strong>Publicada:</strong> {format_date_br(j['date_iso'])}
          </div>
          {skills_html}
          {snippet_html}
          <div style="font-size:13px;">
            <a href="{j['url']}" style="color:#2563eb;font-weight:600;">Ver vaga no LinkedIn &rarr;</a>
          </div>
        </div>
        """

    sections_html = []
    counter = 1
    if region_jobs:
        cards = "".join(render_card(i, j) for i, j in enumerate(region_jobs, counter))
        counter += len(region_jobs)
        sections_html.append(
            f'<h3 style="color:#1e3a8a;margin-top:22px;margin-bottom:12px;">1. Jundiaí e Região (Campinas, Valinhos, Americana, Paulínia e entorno)</h3>{cards}'
        )
    if other_jobs:
        title_num = "2" if region_jobs else "1"
        cards = "".join(render_card(i, j) for i, j in enumerate(other_jobs, counter))
        sections_html.append(
            f'<h3 style="color:#1e3a8a;margin-top:22px;margin-bottom:12px;">{title_num}. São Paulo, Grande SP, Interior e Simulação (CFD / CAE)</h3>{cards}'
        )

    if not selected_jobs:
        sections_html.append(
            '<p style="color:#475569;">Nenhuma nova vaga aderente encontrada no período selecionado.</p>'
        )

    html_body = f"""
    <html>
    <body style="font-family:'Segoe UI',Arial,sans-serif;color:#1e293b;background:#f8fafc;padding:20px;">
      <div style="max-width:740px;margin:0 auto;background:#ffffff;border-radius:10px;padding:24px 28px;border:1px solid #e2e8f0;">
        <h2 style="color:#0f172a;margin-top:0;border-bottom:2px solid #2563eb;padding-bottom:10px;">
          Curadoria de Vagas — Pollyana Santana da Silva
        </h2>
        <div style="background:#eff6ff;border-left:4px solid #2563eb;padding:12px 16px;border-radius:4px;margin-bottom:20px;font-size:13.5px;line-height:1.5;">
          <strong>Perfil-base:</strong> Engenheira Mecânica (UFLA) &bull; Jundiaí - SP<br>
          <strong>Áreas:</strong> Engenharia de Projetos/CAPEX (JDE Peet's), Qualidade/Auditoria Interna (Magneti Marelli), Processos Industriais e Simulação CFD (OpenFOAM, Salome, HyperMesh, SolidWorks, SAP, Python, MATLAB).
        </div>
        {"".join(sections_html)}
        <hr style="border:none;border-top:1px solid #e2e8f0;margin:24px 0 12px 0;">
        <p style="font-size:12px;color:#64748b;margin:0;">
          Executado automaticamente em {now_str} (últimos {days_back} dias &bull; {len(selected_jobs)} vagas selecionadas).
        </p>
      </div>
    </body>
    </html>
    """

    text_lines = [
        "CURADORIA DE VAGAS — POLLYANA SANTANA DA SILVA",
        f"Executado em {now_str} | Últimos {days_back} dias | {len(selected_jobs)} vagas selecionadas",
        "",
    ]
    for idx, j in enumerate(selected_jobs, 1):
        skills = ", ".join(j.get("skills", []))
        text_lines.append(
            f"{idx}. {j['title']} — {j['company']} ({j['location']} | {format_date_br(j['date_iso'])})"
        )
        if skills:
            text_lines.append(f"   Match: {skills}")
        text_lines.append(f"   Link: {j['url']}\n")

    return "\n".join(text_lines), html_body


def send_email(subject: str, text_body: str, html_body: str, recipient: str) -> None:
    smtp_host = os.environ.get("SMTP_HOST", "").strip()
    smtp_port = int(os.environ.get("SMTP_PORT", "465"))
    smtp_user = os.environ.get("SMTP_USER", "").strip()
    smtp_password = os.environ.get("SMTP_PASSWORD", "").strip()

    if not all([smtp_host, smtp_user, smtp_password]):
        raise RuntimeError(
            "Variáveis SMTP_HOST, SMTP_USER e SMTP_PASSWORD precisam estar configuradas."
        )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = recipient
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    if smtp_port == 465:
        with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=30) as server:
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, [recipient], msg.as_string())
    else:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, [recipient], msg.as_string())


def write_github_summary(selected_jobs: list[dict], recipient: str, dry_run: bool) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    lines = [
        "## Curadoria de Vagas — Pollyana Santana da Silva",
        f"- **Vagas selecionadas:** {len(selected_jobs)}",
        f"- **Destinatário:** `{recipient}` ({'Dry-run (não enviado)' if dry_run else 'E-mail enviado'})",
        "",
        "| # | Cargo | Empresa | Local | Publicação | Link |",
        "|---|-------|---------|-------|------------|------|",
    ]
    for i, j in enumerate(selected_jobs, 1):
        lines.append(
            f"| {i} | {j['title']} | {j['company']} | {j['location']} | {format_date_br(j['date_iso'])} | [Abrir]({j['url']}) |"
        )
    Path(summary_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    load_dotenv(ENV_PATH)

    recipient = os.environ.get("RECIPIENT_EMAIL", "henriquebrisola@gmail.com").strip() or "henriquebrisola@gmail.com"
    days_back = int(os.environ.get("DAYS_BACK", "30") or "30")
    max_jobs = int(os.environ.get("MAX_JOBS", "15") or "15")
    extra_kw_raw = os.environ.get("EXTRA_KEYWORDS", "").strip()
    extra_keywords = [k.strip() for k in extra_kw_raw.split(",") if k.strip()] if extra_kw_raw else []
    dry_run = os.environ.get("DRY_RUN", "false").strip().lower() in ("1", "true", "yes", "sim")

    print(f"Iniciando busca de vagas (últimos {days_back} dias, máx. {max_jobs}, destino: {recipient})...")
    raw_jobs = search_linkedin_jobs(days_back=days_back, extra_keywords=extra_keywords)
    print(f"Total de vagas coletadas: {len(raw_jobs)}")

    scored = []
    for j in raw_jobs:
        s = initial_score(j)
        if s >= 0:
            j["score"] = s
            scored.append(j)
    scored.sort(key=lambda x: (x["score"], x["date_iso"]), reverse=True)
    print(f"Vagas pré-filtradas: {len(scored)}")

    top_pool = scored[: min(len(scored), max_jobs + 10)]
    enriched = enrich_and_rescore(top_pool)
    selected = enriched[:max_jobs]
    print(f"Vagas selecionadas após análise detalhada: {len(selected)}")

    text_body, html_body = build_email_content(selected, days_back=days_back)
    write_github_summary(selected, recipient=recipient, dry_run=dry_run)

    if dry_run:
        print("[DRY RUN] E-mail não enviado. Resumo:")
        print(text_body)
    else:
        subject = (
            f"Vagas para Pollyana ({len(selected)} selecionadas) — "
            "Engenharia Mecânica / Projetos / Processos / CFD"
        )
        send_email(subject, text_body, html_body, recipient)
        print(f"E-mail enviado com sucesso para {recipient}!")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
