/*
 * github_jump.js - Pulo Indivisivel (2 Botoes) via Gist Privado ou Repositorio Privado
 */
(function (global) {
  async function ghFetch(url, token, options = {}) {
    const res = await fetch(url, {
      ...options,
      headers: {
        "Accept": "application/vnd.github+json",
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        ...(options.headers || {})
      }
    });
    if (!res.ok) {
      const txt = await res.text();
      throw new Error("GitHub API " + res.status + ": " + txt.slice(0, 140));
    }
    return res.json();
  }

  async function dropToDock(cfg, pkg) {
    const content = JSON.stringify(pkg, null, 2);
    if (cfg.mode === "gist") {
      const body = {
        description: "Pet-Relogio Doca Indivisivel (Estagio 0)",
        public: false,
        files: { "pacote_alma.json": { content } }
      };
      if (cfg.gistId) {
        const data = await ghFetch("https://api.github.com/gists/" + cfg.gistId, cfg.token, {
          method: "PATCH",
          body: JSON.stringify(body)
        });
        return { gistId: data.id };
      } else {
        const data = await ghFetch("https://api.github.com/gists", cfg.token, {
          method: "POST",
          body: JSON.stringify(body)
        });
        return { gistId: data.id };
      }
    } else {
      const url = `https://api.github.com/repos/${cfg.repo}/contents/${cfg.path}`;
      let sha = undefined;
      try {
        const cur = await ghFetch(url, cfg.token);
        sha = cur.sha;
      } catch {}
      const b64 = btoa(unescape(encodeURIComponent(content)));
      await ghFetch(url, cfg.token, {
        method: "PUT",
        body: JSON.stringify({
          message: "Pulo: soltar na doca gen_id=" + pkg.gen_id,
          content: b64,
          sha
        })
      });
      return { repo: cfg.repo };
    }
  }

  async function pullFromDock(cfg) {
    if (cfg.mode === "gist") {
      if (!cfg.gistId) throw new Error("Informe o Gist ID para puxar.");
      const data = await ghFetch("https://api.github.com/gists/" + cfg.gistId, cfg.token);
      const raw = data.files["pacote_alma.json"].content;
      const pkg = JSON.parse(raw);
      if (pkg.estado === "EM_POSSE") {
        throw new Error("Bloqueado: pacote já está EM_POSSE de outro corpo (anti-clone)!");
      }
      // Marca como EM_POSSE na doca
      pkg.estado = "EM_POSSE";
      await ghFetch("https://api.github.com/gists/" + cfg.gistId, cfg.token, {
        method: "PATCH",
        body: JSON.stringify({ files: { "pacote_alma.json": { content: JSON.stringify(pkg, null, 2) } } })
      });
      return pkg;
    } else {
      const url = `https://api.github.com/repos/${cfg.repo}/contents/${cfg.path}`;
      const cur = await ghFetch(url, cfg.token);
      const raw = decodeURIComponent(escape(atob(cur.content.replace(/\n/g, ""))));
      const pkg = JSON.parse(raw);
      if (pkg.estado === "EM_POSSE") {
        throw new Error("Bloqueado: pacote já está EM_POSSE de outro corpo (anti-clone)!");
      }
      pkg.estado = "EM_POSSE";
      const b64 = btoa(unescape(encodeURIComponent(JSON.stringify(pkg, null, 2))));
      await ghFetch(url, cfg.token, {
        method: "PUT",
        body: JSON.stringify({
          message: "Pulo: puxar da doca gen_id=" + pkg.gen_id,
          content: b64,
          sha: cur.sha
        })
      });
      return pkg;
    }
  }

  global.GitHubJump = { dropToDock, pullFromDock };
})(window);
