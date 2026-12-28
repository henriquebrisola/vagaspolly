# Vagas Polly

Automação em Python + GitHub Actions + GitHub Pages + Cloudflare Worker para buscar vagas em **Gupy, Vagas.com e Catho** (sem LinkedIn) aderentes ao currículo de **Pollyana Santana da Silva** (Engenharia Mecânica, Projetos/CAPEX, Processos Industriais, Qualidade e Simulação CFD) e enviar a curadoria por e-mail via SMTP.

## Painel Web (GitHub Pages)
- **URL:** https://henriquebrisola.github.io/vagaspolly/

## Cloudflare Worker (Recomendado — sem expor PAT no navegador)
O código pronto para o Cloudflare Worker está em `cloudflare-worker/worker.js` (e `cloudflare-worker/wrangler.jsonc`).

### Opção A — Pelo painel da Cloudflare (copiar e colar)
1. Acesse o **Cloudflare Dashboard → Workers & Pages → Create Worker** e dê um nome (ex.: `vagaspolly-trigger`).
2. Clique em **Edit Code**, cole o conteúdo de `cloudflare-worker/worker.js` e clique em **Deploy**.
3. Em **Settings → Variables and Secrets**, adicione:
   - `GITHUB_TOKEN` (*Secret*, obrigatório): Fine-grained PAT com acesso a `henriquebrisola/vagaspolly` e permissão `Actions: Read and write`.
   - `TRIGGER_KEY` (*Secret*, opcional): senha simples para proteger o disparo pela página pública.
4. Cole a URL do Worker (`https://vagaspolly-trigger.<subdominio>.workers.dev`) no painel do GitHub Pages.

### Opção B — Via Wrangler CLI
```bash
cd cloudflare-worker
npx wrangler secret put GITHUB_TOKEN
# Opcional:
npx wrangler secret put TRIGGER_KEY
npx wrangler deploy
```

## Secrets necessários no GitHub Actions
Em **Settings → Secrets and variables → Actions**:
- `SMTP_HOST` (ex.: `smtp.gmail.com`)
- `SMTP_PORT` (ex.: `465`)
- `SMTP_USER`
- `SMTP_PASSWORD`

## Execução Local
Crie um arquivo `.env` na raiz (ignorado pelo Git) com as variáveis SMTP acima e execute:
```bash
python scripts/buscar_vagas.py
```
