# Vagas Polly

Automação em Python + GitHub Actions + GitHub Pages para buscar vagas em **Gupy, Vagas.com e Catho** (sem LinkedIn) aderentes ao currículo de **Pollyana Santana da Silva** (Engenharia Mecânica, Projetos/CAPEX, Processos Industriais, Qualidade e Simulação CFD) e enviar a curadoria por e-mail via SMTP.

## Painel Web (GitHub Pages)
Acesse o painel para disparar a busca manualmente e acompanhar as execuções em tempo real:
- **URL:** https://henriquebrisola.github.io/vagaspolly/

### Como disparar pelo GitHub Pages
1. Gere um **Fine-grained Personal Access Token** em [GitHub Settings → Personal access tokens](https://github.com/settings/personal-access-tokens/new):
   - **Repository access:** `Only select repositories` → `henriquebrisola/vagaspolly`
   - **Repository permissions:** `Actions` → **Read and write**
2. Cole o token no painel (fica salvo apenas no `localStorage` do seu navegador).
3. Ajuste os filtros desejados e clique em **Executar Busca e Enviar E-mail**.

## Secrets necessários no GitHub Actions
Configure em **Settings → Secrets and variables → Actions**:
- `SMTP_HOST` (ex.: `smtp.gmail.com`)
- `SMTP_PORT` (ex.: `465`)
- `SMTP_USER`
- `SMTP_PASSWORD`

## Execução Local
Crie um arquivo `.env` na raiz (ignorado pelo Git) com as variáveis SMTP acima e execute:
```bash
python scripts/buscar_vagas.py
```
