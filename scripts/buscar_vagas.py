#!/usr/bin/env python3
"""
Busca automatizada de vagas (Gupy, Vagas.com e Catho — sem LinkedIn)
aderentes ao currículo de Pollyana Santana da Silva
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
import unicodedata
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
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}

GUPY_TERMS = [
    "Engenheiro Mecanico",
    "Engenharia de Projetos",
    "Engenheiro de Projetos",
    "CAPEX",
    "Engenheiro de Processos",
    "Analista de Qualidade Junior",
    "SolidWorks",
    "CFD",
    "Elementos Finitos",
    "Melhoria Continua",
    "Trainee Engenharia",
]

VAGAS_COM_SLUGS = [
    ("engenheiro-mecanico", True),
    ("engenharia-de-projetos", True),
    ("engenheiro-de-projetos", True),
    ("engenheiro-de-processos", True),
    ("analista-de-qualidade-junior", True),
    ("engenharia-capex", True),
    ("cfd", False),
    ("simulacao-cae", False),
]

CATHO_QUERIES = [
    ("engenheiro-mecanico", "jundiai-sp"),
    ("engenheiro-de-projetos", "jundiai-sp"),
    ("engenheiro-de-processos", "jundiai-sp"),
    ("analista-de-qualidade-junior", "jundiai-sp"),
    ("engenheiro-mecanico", "campinas-sp"),
    ("engenheiro-de-projetos", "campinas-sp"),
    ("engenheiro-de-processos", "campinas-sp"),
    ("engenheiro-mecanico-junior", "sao-paulo-sp"),
]

JUNDIAI_CAMPINAS_CITIES = [
    "jundiai", "louveira", "vinhedo", "itupeva", "cajamar",
    "varzea paulista", "campo limpo", "itatiba", "cabreuva",
    "campinas", "valinhos", "indaiatuba", "hortolandia",
    "sumare", "jaguariuna", "paulinia", "americana",
    "sorocaba", "porto feliz", "salto", "itu", "atibaia",
    "braganca paulista", "santa barbara", "monte mor",
]

SP_METRO_CITIES = [
    "sao paulo", "barueri", "osasco", "guarulhos", "diadema",
    "santo andre", "sao bernardo", "sao caetano", "cotia",
    "alphaville", "taboao", "santana de parnaiba", "maua", "suzano",
]

EXCLUDE_TITLE_WORDS = [
    "estagio", "estagiari", "aprendiz", "jovem aprendiz",
    "senior", " sr", "sr.", "gerente", "coordenador", "diretor",
    "lider", "supervisor", "especialista", "head ", "manager",
    "lead ", "principal", "tecnico", "tecnica", "operador", "auxiliar",
    "civil", "software", "dados", "data ", "eletric", "automacao",
    "seguranca do trabalho", "agronom", "florestal", "ambiental",
    "computacao", "redes", "cloud", "devops", "qa ", "frontend",
    "backend", "fullstack", "vendas", "comercial", "vendedor",
    "financeiro", "contabil", "fiscal", "rh ", "marketing", "compras",
    "suprimentos", "arquitet", "predial", "obras", "estrutural",
    "saneamento", "pavimentos", "rodoviar", "geotec", "enferm", "medic",
    "farmac", "quimic", "soldador", "torneiro", "usinagem",
    "mecanico de manutencao", "eletromecanico", "eletricista",
    "encarregado", "inspetor", "desenhista", "cadista",
    "pleno/senior", "pl/sr", "assistente administrativo", "banco de talentos",
    "consultor sap", "telemarketing", "motorista", "recepcionista",
    "professor", "docente", "pessoa com deficiencia", "exclusiva pcd",
    "vaga pcd", "(pcd)", " pcd",
]

INCLUDE_TITLE_HINTS = [
    "mecanic", "projeto", "processo", "qualidade", "engenhari",
    "engenheir", "capex", "cfd", "cae", "simula", "trainee", "manufatura",
    "producao", "melhoria", "industrial", "produto", "p&d", "r&d",
    "mechanical", "project", "process", "quality", "manufacturing",
    "aplicacao", "projetista",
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
    ("nao conformidade", 8, "Não Conformidades"),
    ("cpk", 10, "Cp/Cpk"),
    ("melhoria continua", 8, "Melhoria Contínua"),
    ("engenharia mecanica", 12, "Eng. Mecânica"),
    ("mechanical engineering", 12, "Eng. Mecânica"),
    ("sap", 6, "SAP"),
    ("python", 7, "Python"),
    ("matlab", 7, "MATLAB"),
    ("ingles intermediario", 8, "Inglês Intermediário"),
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


def normalize(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()


def clean_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def fetch_url(url: str, retries: int = 2) -> str:
    delay = 1.5
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=18) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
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


def parse_relative_date_br(text: str) -> str:
    """Converte textos como 'Há 5 dias', 'Hoje', 'Ontem', 'Publicada em 21/12' para YYYY-MM-DD."""
    t = normalize(text)
    today = datetime.date.today()
    if "hoje" in t or "agora" in t or "hora" in t:
        return today.isoformat()
    if "ontem" in t:
        return (today - datetime.timedelta(days=1)).isoformat()
    m_days = re.search(r"(\d+)\s*dia", t)
    if m_days:
        return (today - datetime.timedelta(days=int(m_days.group(1)))).isoformat()
    m_dm = re.search(r"(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?", t)
    if m_dm:
        day, month = int(m_dm.group(1)), int(m_dm.group(2))
        year = int(m_dm.group(3)) if m_dm.group(3) else today.year
        if year < 100:
            year += 2000
        try:
            dt = datetime.date(year, month, day)
            if dt > today + datetime.timedelta(days=2) and not m_dm.group(3):
                dt = datetime.date(year - 1, month, day)
            return dt.isoformat()
        except ValueError:
            pass
    return ""


def extract_gupy_jobs_from_html(page_html: str) -> list[dict]:
    """Extrai objetos JSON de vagas embutidos no SSR do portal.gupy.io."""
    # Next.js App Router escapa aspas dentro de self.__next_f.push([...])
    unescaped = page_html.replace('\\"', '"').replace("\\/", "/")
    decoder = json.JSONDecoder()
    results = []
    seen_ids = set()

    for m in re.finditer(r'\{"id":\d+,"name":"', unescaped):
        start = m.start()
        try:
            obj, _ = decoder.raw_decode(unescaped, start)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict) or "jobUrl" not in obj:
            continue
        jid = str(obj.get("id", ""))
        if not jid or jid in seen_ids:
            continue
        seen_ids.add(jid)

        city = (obj.get("city") or "").strip()
        state = (obj.get("state") or "").strip()
        location = f"{city}, {state}" if city and state else (city or state or "Brasil")

        wp = (obj.get("workplaceType") or "").lower()
        work_mode = {"on-site": "Presencial", "hybrid": "Híbrido", "remote": "Remoto"}.get(wp, "")

        pub = (obj.get("publishedDate") or "")[:10]
        desc = clean_html(obj.get("description") or "")

        results.append(
            {
                "source": "Gupy",
                "title": (obj.get("name") or "").strip(),
                "company": (obj.get("careerPageName") or "Empresa via Gupy").strip(),
                "location": location,
                "work_mode": work_mode,
                "date_iso": pub,
                "url": (obj.get("jobUrl") or "").split("?")[0],
                "description": desc,
            }
        )
    return results


def search_gupy(extra_keywords: list[str]) -> list[dict]:
    terms = list(GUPY_TERMS) + [k for k in extra_keywords if k]
    collected: dict[str, dict] = {}
    for term in terms:
        url = f"https://portal.gupy.io/job-search/term={urllib.parse.quote(term)}"
        try:
            page_html = fetch_url(url)
            for job in extract_gupy_jobs_from_html(page_html):
                if job["url"] and job["url"] not in collected:
                    collected[job["url"]] = job
        except Exception as e:
            print(f"[WARN] Gupy ({term}): {e}", file=sys.stderr)
        time.sleep(0.6)
    return list(collected.values())


def search_vagas_com(extra_keywords: list[str]) -> list[dict]:
    slugs = list(VAGAS_COM_SLUGS)
    for kw in extra_keywords:
        slug = re.sub(r"[^a-z0-9]+", "-", normalize(kw)).strip("-")
        if slug:
            slugs.append((slug, True))

    collected: dict[str, dict] = {}
    for slug, _sp_only in slugs:
        url = f"https://www.vagas.com.br/vagas-de-{slug}?ordenar_por=mais_recentes"
        try:
            page_html = fetch_url(url)
        except Exception as e:
            print(f"[WARN] Vagas.com ({slug}): {e}", file=sys.stderr)
            continue

        items = re.findall(r'<li class="vaga[^"]*"[^>]*>(.*?)</li>', page_html, re.S)
        for item in items:
            m_link = re.search(
                r'<a[^>]*class="link-detalhes-vaga"[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                item,
                re.S,
            )
            if not m_link:
                continue
            href = m_link.group(1).strip()
            full_url = f"https://www.vagas.com.br{href}" if href.startswith("/") else href
            if full_url in collected:
                continue

            title = clean_html(m_link.group(2))
            m_comp = re.search(r'<span class="emprVaga"[^>]*>(.*?)</span>', item, re.S)
            m_level = re.search(r'<span class="nivelVaga"[^>]*>(.*?)</span>', item, re.S)
            m_desc = re.search(r'<div class="detalhes"[^>]*>\s*<p[^>]*>(.*?)</p>', item, re.S)
            m_loc = re.search(r'<div class="vaga-local"[^>]*>(.*?)<div class="tooltip-place"', item, re.S)
            if not m_loc:
                m_loc = re.search(r'<span class="vaga-local"[^>]*>(.*?)</span>', item, re.S)
            if not m_loc:
                m_loc = re.search(r'<div class="vaga-local"[^>]*>(.*?)</div>', item, re.S)
            m_date = re.search(r'<span class="data-publicacao"[^>]*>(.*?)</span>', item, re.S)

            company = clean_html(m_comp.group(1)) if m_comp else "Empresa via Vagas.com"
            level = clean_html(m_level.group(1)) if m_level else ""
            desc = clean_html(m_desc.group(1)) if m_desc else ""
            location = clean_html(m_loc.group(1)) if m_loc else "São Paulo, SP"
            date_txt = clean_html(m_date.group(1)) if m_date else ""

            work_mode = ""
            loc_n = normalize(location + " " + desc)
            if "home office" in loc_n or "remoto" in loc_n:
                work_mode = "Remoto"
            elif "hibrido" in loc_n:
                work_mode = "Híbrido"

            if level and normalize(level) in ("supervisao/coordenacao", "gerencia", "diretoria", "estagio", "ensino medio", "auxiliar/operacional"):
                continue

            collected[full_url] = {
                "source": "Vagas.com",
                "title": title,
                "company": company,
                "location": location,
                "work_mode": work_mode,
                "date_iso": parse_relative_date_br(date_txt),
                "url": full_url,
                "description": (f"[{level}] " if level else "") + desc,
            }
        time.sleep(0.5)

    return list(collected.values())


def search_catho(extra_keywords: list[str]) -> list[dict]:
    queries = list(CATHO_QUERIES)
    for kw in extra_keywords:
        slug = re.sub(r"[^a-z0-9]+", "-", normalize(kw)).strip("-")
        if slug:
            queries.append((slug, "jundiai-sp"))
            queries.append((slug, "campinas-sp"))

    collected: dict[str, dict] = {}
    for slug, city_slug in queries:
        url = f"https://www.catho.com.br/vagas/{slug}/{city_slug}/"
        try:
            page_html = fetch_url(url)
        except Exception as e:
            print(f"[WARN] Catho ({slug}/{city_slug}): {e}", file=sys.stderr)
            continue

        articles = re.findall(r"<article[^>]*>(.*?)</article>", page_html, re.S)
        for art in articles:
            m_link = re.search(
                r'<h2[^>]*class="title_offer"[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                art,
                re.S,
            )
            if not m_link:
                continue
            href = m_link.group(1).strip()
            full_url = f"https://www.catho.com.br{href}" if href.startswith("/") else href
            if full_url in collected:
                continue

            title = clean_html(m_link.group(2))
            m_comp = re.search(r'<p class="mb-2"[^>]*>\s*<span[^>]*>(.*?)</span>', art, re.S)
            m_loc = re.search(r'i_job_location[^>]*></span>(.*?)</p>', art, re.S)
            m_date = re.search(r'<span class="tag[^"]*"[^>]*>(.*?)</span>', art, re.S)
            m_desc = re.search(r'<p class="[^"]*description[^"]*"[^>]*>(.*?)</p>', art, re.S)

            company = clean_html(m_comp.group(1)) if m_comp else "Empresa confidencial (Catho)"
            loc_raw = clean_html(m_loc.group(1)) if m_loc else city_slug.replace("-", " ").title()
            loc_clean = re.sub(r"^\d+\s*vagas?\s*[-–]\s*", "", loc_raw, flags=re.I).strip()
            if loc_clean and "sp" not in normalize(loc_clean) and city_slug.endswith("-sp"):
                loc_clean = f"{loc_clean}, SP"

            date_txt = clean_html(m_date.group(1)) if m_date else ""
            desc = clean_html(m_desc.group(1)) if m_desc else ""

            collected[full_url] = {
                "source": "Catho",
                "title": title,
                "company": company,
                "location": loc_clean or "São Paulo, SP",
                "work_mode": "",
                "date_iso": parse_relative_date_br(date_txt),
                "url": full_url,
                "description": desc,
            }
        time.sleep(0.5)

    return list(collected.values())


def is_jundiai_region(location: str) -> bool:
    loc_n = normalize(location)
    return any(c in loc_n for c in JUNDIAI_CAMPINAS_CITIES)


def score_and_filter(raw_jobs: list[dict], days_back: int) -> list[dict]:
    cutoff = (datetime.date.today() - datetime.timedelta(days=max(1, days_back))).isoformat()
    seen_sig = set()
    scored = []

    for job in raw_jobs:
        title_n = normalize(job["title"])
        loc_n = normalize(job["location"])
        desc_n = normalize(job.get("description", ""))

        if not title_n:
            continue
        if any(ex in title_n for ex in EXCLUDE_TITLE_WORDS):
            continue
        if not any(inc in title_n for inc in INCLUDE_TITLE_HINTS):
            continue

        # Date filter (if date was parsed)
        if job.get("date_iso") and len(job["date_iso"]) == 10 and job["date_iso"] < cutoff:
            continue

        # Deduplicate across portals by (normalized title, company)
        sig = (re.sub(r"[^a-z0-9]", "", title_n)[:40], re.sub(r"[^a-z0-9]", "", normalize(job["company"]))[:25])
        if sig in seen_sig:
            continue
        seen_sig.add(sig)

        score = 0
        is_remote = normalize(job.get("work_mode", "")) == "remoto" or "remoto" in loc_n or "home office" in loc_n
        is_sp = ("sao paulo" in loc_n) or bool(re.search(r"[/,\-\s]sp\b", loc_n))

        if any(c in loc_n for c in ["jundiai", "louveira", "vinhedo", "itupeva", "cajamar", "varzea paulista", "campo limpo", "itatiba", "cabreuva"]):
            score += 38
        elif is_jundiai_region(loc_n):
            score += 28
        elif any(c in loc_n for c in SP_METRO_CITIES):
            score += 18
        elif is_remote:
            score += 20
        elif is_sp:
            score += 10
        else:
            # Keep non-SP only if strongly CFD/OpenFOAM/CAE related
            if any(k in title_n or k in desc_n for k in ("cfd", "openfoam", "elementos finitos", "hypermesh")):
                score += 12
            else:
                continue

        # Level fit
        if any(w in title_n for w in ["junior", " jr", "jr.", "trainee", " i ", " i-", "associate", "recem"]):
            score += 24
        elif "pleno" in title_n or " ii" in title_n:
            score += 6
        else:
            score += 12

        # Domain fit
        if any(w in title_n for w in ["mecanic", "mechanical"]):
            score += 20
        if any(w in title_n for w in ["projeto", "project", "capex"]):
            score += 18
        if any(w in title_n for w in ["cfd", "cae", "simula"]):
            score += 22
        if any(w in title_n for w in ["processo", "process", "manufatura", "melhoria"]):
            score += 15
        if any(w in title_n for w in ["qualidade", "quality"]):
            score += 14
        if "trainee" in title_n:
            score += 14

        matched_skills = []
        skill_bonus = 0
        combined = f"{title_n} {desc_n}"
        for kw, pts, label in SKILL_HIGHLIGHTS:
            if len(kw) <= 4:
                found = bool(re.search(rf"\b{re.escape(kw)}\b", combined))
            else:
                found = kw in combined
            if found:
                skill_bonus += pts
                if label not in matched_skills:
                    matched_skills.append(label)

        score += min(skill_bonus, 55)

        desc_raw = job.get("description", "").strip()
        snippet = (desc_raw[:260] + "...") if len(desc_raw) > 260 else desc_raw

        item = dict(job)
        item["score"] = score
        item["skills"] = matched_skills[:6]
        item["snippet"] = snippet
        scored.append(item)

    scored.sort(key=lambda x: (x["score"], x.get("date_iso", "")), reverse=True)
    return scored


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

    source_colors = {
        "Gupy": ("#0ea5e9", "#f0f9ff"),
        "Vagas.com": ("#7c3aed", "#f5f3ff"),
        "Catho": ("#d97706", "#fffbeb"),
    }

    def render_card(idx: int, j: dict) -> str:
        src = j.get("source", "Portal")
        fg, bg = source_colors.get(src, ("#334155", "#f1f5f9"))
        mode_badge = f" &bull; {html.escape(j['work_mode'])}" if j.get("work_mode") else ""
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
            <span style="display:inline-block;margin-left:6px;background:{bg};color:{fg};border:1px solid {fg}44;border-radius:6px;padding:1px 7px;font-size:11px;font-weight:600;vertical-align:middle;">{html.escape(src)}</span>
          </div>
          <div style="font-size:12.5px;color:#475569;margin-bottom:6px;">
            <strong>Local:</strong> {html.escape(j['location'])}{mode_badge} &nbsp;|&nbsp;
            <strong>Publicada:</strong> {format_date_br(j.get('date_iso', ''))}
          </div>
          {skills_html}
          {snippet_html}
          <div style="font-size:13px;">
            <a href="{j['url']}" style="color:#2563eb;font-weight:600;">Ver vaga em {html.escape(src)} &rarr;</a>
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
            f'<h3 style="color:#1e3a8a;margin-top:22px;margin-bottom:12px;">{title_num}. São Paulo, Grande SP, Interior e Remoto (Projetos / Qualidade / CFD)</h3>{cards}'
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
          <strong>Áreas:</strong> Engenharia de Projetos/CAPEX (JDE Peet's), Qualidade/Auditoria Interna (Magneti Marelli), Processos Industriais e Simulação CFD (OpenFOAM, Salome, HyperMesh, SolidWorks, SAP, Python, MATLAB).<br>
          <strong>Fontes consultadas:</strong> Gupy, Vagas.com e Catho.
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
        f"Fontes: Gupy, Vagas.com e Catho | Executado em {now_str} | Últimos {days_back} dias | {len(selected_jobs)} vagas",
        "",
    ]
    for idx, j in enumerate(selected_jobs, 1):
        skills = ", ".join(j.get("skills", []))
        text_lines.append(
            f"{idx}. [{j['source']}] {j['title']} — {j['company']} ({j['location']} | {format_date_br(j.get('date_iso', ''))})"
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
        "- **Fontes:** Gupy, Vagas.com e Catho",
        f"- **Vagas selecionadas:** {len(selected_jobs)}",
        f"- **Destinatário:** `{recipient}` ({'Dry-run (não enviado)' if dry_run else 'E-mail enviado'})",
        "",
        "| # | Fonte | Cargo | Empresa | Local | Publicação | Link |",
        "|---|-------|-------|---------|-------|------------|------|",
    ]
    for i, j in enumerate(selected_jobs, 1):
        lines.append(
            f"| {i} | {j['source']} | {j['title']} | {j['company']} | {j['location']} | {format_date_br(j.get('date_iso', ''))} | [Abrir]({j['url']}) |"
        )
    Path(summary_path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    load_dotenv(ENV_PATH)

    recipient = (
        os.environ.get("RECIPIENT_EMAIL", "").strip()
        or os.environ.get("SMTP_USER", "").strip()
    )
    if not recipient:
        raise RuntimeError("RECIPIENT_EMAIL (ou SMTP_USER) precisa estar definido.")
    days_back = int(os.environ.get("DAYS_BACK", "30") or "30")
    max_jobs = int(os.environ.get("MAX_JOBS", "15") or "15")
    extra_kw_raw = os.environ.get("EXTRA_KEYWORDS", "").strip()
    extra_keywords = [k.strip() for k in extra_kw_raw.split(",") if k.strip()] if extra_kw_raw else []
    dry_run = os.environ.get("DRY_RUN", "false").strip().lower() in ("1", "true", "yes", "sim")

    print(f"Iniciando busca em Gupy, Vagas.com e Catho (últimos {days_back} dias, máx. {max_jobs})...")
    gupy_jobs = search_gupy(extra_keywords)
    print(f"  - Gupy: {len(gupy_jobs)} vagas coletadas")
    vagas_jobs = search_vagas_com(extra_keywords)
    print(f"  - Vagas.com: {len(vagas_jobs)} vagas coletadas")
    catho_jobs = search_catho(extra_keywords)
    print(f"  - Catho: {len(catho_jobs)} vagas coletadas")

    all_jobs = gupy_jobs + vagas_jobs + catho_jobs
    ranked = score_and_filter(all_jobs, days_back=days_back)
    selected = ranked[:max_jobs]
    print(f"Total após filtro e ranqueamento: {len(ranked)} | Selecionadas: {len(selected)}")

    text_body, html_body = build_email_content(selected, days_back=days_back)
    write_github_summary(selected, recipient=recipient, dry_run=dry_run)

    if dry_run:
        print("[DRY RUN] E-mail não enviado. Resumo:")
        print(text_body)
    else:
        subject = (
            f"Vagas para Pollyana ({len(selected)} selecionadas) — "
            "Gupy, Vagas.com e Catho"
        )
        send_email(subject, text_body, html_body, recipient)
        print(f"E-mail enviado com sucesso para {recipient}!")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
