# Vagas Polly

Automação em Python + GitHub Actions + Cloudflare Worker + GitHub Pages para buscar vagas em **Gupy, Vagas.com e Catho** (sem LinkedIn) aderentes ao currículo de **Pollyana Santana da Silva** (Engenharia Mecânica, Projetos/CAPEX, Processos Industriais, Qualidade e Simulação CFD) e enviar a curadoria por e-mail via SMTP.

## Painel Web (GitHub Pages)
- **URL:** https://henriquebrisola.github.io/vagaspolly/

A página exibe apenas os filtros de busca (e-mail de destino, período, quantidade máxima de vagas e palavras-chave extras) e o histórico de execuções — nenhuma credencial ou URL técnica é solicitada ao usuário no navegador.

---

## Configuração Completa

### 1. Cloudflare Worker (Backend de disparo)
O código está em `cloudflare-worker/worker.js` (e `cloudflare-worker/wrangler.jsonc`).

**Opção A — Pelo painel da Cloudflare:**
1. Acesse **Cloudflare Dashboard → Workers & Pages → Create Worker** (ex.: `vagaspolly-trigger`).
2. Clique em **Edit Code**, cole o conteúdo de `cloudflare-worker/worker.js` e clique em **Deploy**.
3. Em **Settings → Variables and Secrets**, adicione o secret:
   - `GITHUB_TOKEN` *(Secret, obrigatório)*: Fine-grained PAT com acesso a `henriquebrisola/vagaspolly` e permissão `Actions: Read and write`.
4. Copie a URL publicada do Worker (ex.: `https://vagaspolly-trigger.<seu-subdominio>.workers.dev`).

**Opção B — Via Wrangler CLI:**
```bash
cd cloudflare-worker
npx wrangler secret put GITHUB_TOKEN
npx wrangler deploy
```

### 2. Variável `REFRESH_WEBHOOK_URL` no GitHub
Para conectar o GitHub Pages ao seu Cloudflare Worker sem expor ou pedir configurações técnicas na tela:
1. No repositório no GitHub, acesse **Settings → Secrets and variables → Actions**.
2. Na aba **Variables** (ou **Secrets**), crie:
   - **`REFRESH_WEBHOOK_URL`**: URL do Cloudflare Worker (ex.: `https://vagaspolly-trigger.<seu-subdominio>.workers.dev`).
3. Acesse a aba **Actions → Deploy GitHub Pages → Run workflow** para republicar a página com a URL injetada.

### 3. Secrets de SMTP no GitHub Actions
Em **Settings → Secrets and variables → Actions → Secrets**:
- `SMTP_HOST` (ex.: `smtp.gmail.com`)
- `SMTP_PORT` (ex.: `465`)
- `SMTP_USER`
- `SMTP_PASSWORD`

---

## Execução Local
Crie um arquivo `.env` na raiz (ignorado pelo Git) com as variáveis SMTP acima e execute:
```bash
python scripts/buscar_vagas.py
```

Para testar sem enviar e-mail:
```powershell
$env:DRY_RUN="true"
python scripts/buscar_vagas.py
```
