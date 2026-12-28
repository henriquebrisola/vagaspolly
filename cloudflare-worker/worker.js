/**
 * Cloudflare Worker — Proxy seguro para disparar o GitHub Actions workflow
 * do repositório henriquebrisola/vagaspolly a partir do GitHub Pages.
 *
 * Secrets obrigatórios (Cloudflare Dashboard -> Settings -> Variables and Secrets):
 *   - GITHUB_TOKEN : Fine-grained PAT com permissão "Actions: Read and write" no repo
 *
 * Secret opcional:
 *   - TRIGGER_KEY  : Senha simples para proteger o botão na página pública
 *
 * Variáveis opcionais (possuem defaults abaixo):
 *   - GITHUB_OWNER   (default: "henriquebrisola")
 *   - GITHUB_REPO    (default: "vagaspolly")
 *   - WORKFLOW_FILE  (default: "buscar-vagas.yml")
 *   - GITHUB_REF     (default: "main")
 *   - ALLOWED_ORIGIN (default: "https://henriquebrisola.github.io")
 */

const ALLOWED_DAYS = new Set(["7", "15", "30"]);

function corsHeaders(request, env) {
  const allowedOrigin = (env.ALLOWED_ORIGIN || "https://henriquebrisola.github.io").trim();
  const reqOrigin = request.headers.get("Origin") || "";
  const origin =
    allowedOrigin === "*"
      ? "*"
      : reqOrigin === allowedOrigin
        ? reqOrigin
        : allowedOrigin;

  return {
    "Access-Control-Allow-Origin": origin,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, X-Trigger-Key",
    "Access-Control-Max-Age": "86400",
    "Vary": "Origin",
  };
}

function jsonResponse(data, status, request, env) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      ...corsHeaders(request, env),
    },
  });
}

function githubHeaders(env) {
  const headers = {
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "vagaspolly-cloudflare-worker",
  };
  if (env.GITHUB_TOKEN) {
    headers["Authorization"] = `Bearer ${env.GITHUB_TOKEN.trim()}`;
  }
  return headers;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";

    // CORS preflight
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(request, env) });
    }

    const owner = (env.GITHUB_OWNER || "henriquebrisola").trim();
    const repo = (env.GITHUB_REPO || "vagaspolly").trim();
    const workflow = (env.WORKFLOW_FILE || "buscar-vagas.yml").trim();
    const ref = (env.GITHUB_REF || "main").trim();

    // Health check
    if (request.method === "GET" && (path === "/" || path === "/health")) {
      return jsonResponse(
        {
          ok: true,
          service: "vagaspolly-trigger",
          repo: `${owner}/${repo}`,
          workflow,
          requiresKey: Boolean(env.TRIGGER_KEY && env.TRIGGER_KEY.trim()),
        },
        200,
        request,
        env
      );
    }

    // Listar execuções recentes do workflow
    if (request.method === "GET" && path === "/runs") {
      const ghUrl = `https://api.github.com/repos/${owner}/${repo}/actions/workflows/${workflow}/runs?per_page=6`;
      const ghResp = await fetch(ghUrl, { headers: githubHeaders(env) });
      const text = await ghResp.text();

      if (!ghResp.ok) {
        console.error(
          JSON.stringify({ event: "list_runs_error", status: ghResp.status })
        );
        return jsonResponse(
          { ok: false, error: `GitHub API retornou HTTP ${ghResp.status}` },
          ghResp.status,
          request,
          env
        );
      }

      const data = JSON.parse(text);
      const runs = (data.workflow_runs || []).map((r) => ({
        id: r.id,
        run_number: r.run_number,
        status: r.status,
        conclusion: r.conclusion,
        event: r.event,
        head_branch: r.head_branch,
        created_at: r.created_at,
        html_url: r.html_url,
      }));

      return jsonResponse({ ok: true, workflow_runs: runs }, 200, request, env);
    }

    // Disparar workflow manualmente (workflow_dispatch)
    if (request.method === "POST" && path === "/dispatch") {
      if (!env.GITHUB_TOKEN || !env.GITHUB_TOKEN.trim()) {
        return jsonResponse(
          { ok: false, error: "Secret GITHUB_TOKEN não configurado no Cloudflare Worker." },
          500,
          request,
          env
        );
      }

      // Validação opcional por senha (TRIGGER_KEY)
      if (env.TRIGGER_KEY && env.TRIGGER_KEY.trim()) {
        const provided = (request.headers.get("X-Trigger-Key") || "").trim();
        if (provided !== env.TRIGGER_KEY.trim()) {
          console.warn(JSON.stringify({ event: "dispatch_unauthorized" }));
          return jsonResponse(
            { ok: false, error: "Chave de acesso inválida." },
            401,
            request,
            env
          );
        }
      }

      let body = {};
      try {
        body = await request.json();
      } catch {
        return jsonResponse({ ok: false, error: "JSON inválido no corpo da requisição." }, 400, request, env);
      }

      const recipientEmail = String(body.recipient_email || "henriquebrisola@gmail.com").trim();
      const daysBack = ALLOWED_DAYS.has(String(body.days_back)) ? String(body.days_back) : "30";
      const maxJobsNum = Math.min(30, Math.max(5, parseInt(body.max_jobs, 10) || 15));
      const extraKeywords = String(body.extra_keywords || "").trim().slice(0, 200);
      const dryRun = Boolean(body.dry_run);

      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(recipientEmail)) {
        return jsonResponse({ ok: false, error: "E-mail de destino inválido." }, 400, request, env);
      }

      const ghUrl = `https://api.github.com/repos/${owner}/${repo}/actions/workflows/${workflow}/dispatches`;
      const ghResp = await fetch(ghUrl, {
        method: "POST",
        headers: {
          ...githubHeaders(env),
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          ref,
          inputs: {
            recipient_email: recipientEmail,
            days_back: daysBack,
            max_jobs: String(maxJobsNum),
            extra_keywords: extraKeywords,
            dry_run: dryRun,
          },
        }),
      });

      if (ghResp.status === 204) {
        console.log(
          JSON.stringify({
            event: "workflow_dispatched",
            repo: `${owner}/${repo}`,
            workflow,
            days_back: daysBack,
            max_jobs: maxJobsNum,
            dry_run: dryRun,
          })
        );
        return jsonResponse(
          { ok: true, message: "Workflow disparado com sucesso!" },
          200,
          request,
          env
        );
      }

      const errText = await ghResp.text();
      console.error(
        JSON.stringify({
          event: "workflow_dispatch_failed",
          status: ghResp.status,
          detail: errText.slice(0, 300),
        })
      );
      return jsonResponse(
        { ok: false, error: `Falha ao disparar workflow no GitHub (HTTP ${ghResp.status}).` },
        ghResp.status,
        request,
        env
      );
    }

    return jsonResponse({ ok: false, error: "Rota não encontrada." }, 404, request, env);
  },
};
