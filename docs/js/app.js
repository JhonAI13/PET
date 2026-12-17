/*
 * app.js - Orquestrador do Estagio 0 (WASM Alma + Motor + Regras + Pulo)
 */
(async function () {
  const DEFAULT_DSL = `# Regras iniciais do Pet-Relógio (Estágio 0)
VAR humor = sorteio(1, 10)
SE humor > 6 ENTÃO
  rosto("( ^ ▽ ^ )")
  falar("Estou animado hoje!")
SENÃO
  rosto("( • ‿ • )")
  falar("Dia tranquilo no bolso.")
FIM
log("Ciclo executado com sucesso")`;

  let wasm = null;
  let compiled = null;
  let logs = PetStorage.loadLogs();

  function addLog(msg) {
    const ts = new Date().toLocaleTimeString("pt-BR");
    logs.push(`[${ts}] ${msg}`);
    PetStorage.saveLogs(logs);
    const box = document.getElementById("motorLog");
    box.innerHTML = logs.slice(-40).map(l => `<div>${l}</div>`).join("");
    box.scrollTop = box.scrollHeight;
    if (compiled) ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
  }

  function refreshHeader() {
    const empty = PetStorage.isEmptyBody();
    const born = wasm ? wasm.alma_is_born() : 0;
    const gen = wasm ? wasm.alma_get_gen_id() : 0;
    const dot = document.getElementById("statusDot");
    const badge = document.getElementById("modeBadge");
    document.getElementById("genBadge").textContent = "gen_id: " + gen;

    if (empty) {
      dot.className = "dot empty";
      badge.textContent = "CORPO_VAZIO";
      document.getElementById("petFace").textContent = "[ ⌂ ]";
      document.getElementById("petSpeech").textContent = "Casinha vazia. Puxe da Doca para trazer o Pet de volta.";
      document.getElementById("soulInfo").textContent = "Este corpo está vazio (CORPO_VAZIO).";
    } else if (born) {
      dot.className = "dot alive";
      badge.textContent = "ALMA VIVA";
      document.getElementById("soulInfo").textContent = "Alma única ativa em C/WASM (Seed secreta protegida).";
      document.getElementById("btnBirth").disabled = true;
    } else {
      dot.className = "dot";
      badge.textContent = "DUMMY";
      document.getElementById("soulInfo").textContent = "Modo Boneco Dummy: teste à vontade antes do Nascimento Único.";
    }
  }

  // Carrega alma_core.wasm
  const resp = await fetch("./wasm/alma_core.wasm");
  const bytes = await resp.arrayBuffer();
  const { instance } = await WebAssembly.instantiate(bytes, {});
  wasm = instance.exports;

  // Restaura alma.soul salva localmente se existir
  const savedSoul = PetStorage.loadSoulBytes();
  if (savedSoul && !PetStorage.isEmptyBody()) {
    const ptr = wasm.alma_get_scratch_ptr();
    new Uint8Array(wasm.memory.buffer, ptr, 48).set(savedSoul);
    wasm.alma_import_soul(ptr);
  }

  // Relogio
  setInterval(() => {
    document.getElementById("watchClock").textContent =
      new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  }, 1000);

  // Editor DSL
  const dslEl = document.getElementById("dslEditor");
  dslEl.value = PetStorage.loadDSL(DEFAULT_DSL);

  function compileAndRun() {
    if (PetStorage.isEmptyBody()) return;
    const status = document.getElementById("compileStatus");
    try {
      compiled = DSLCompiler.compile(dslEl.value);
      PetStorage.saveDSL(dslEl.value);
      status.textContent = `Compilado: ${compiled.packed.length} B de bytecode.`;
      status.className = "compile-status";

      MotorExecutor.run(compiled, {
        onFalar: (t) => document.getElementById("petSpeech").textContent = t,
        onRosto: (r) => document.getElementById("petFace").textContent = r,
        onLog: (m) => addLog(m),
        onSorteio: (min, max) => {
          if (wasm.alma_is_born()) {
            const v = wasm.alma_roll_range(min, max);
            const ptr = wasm.alma_get_scratch_ptr();
            wasm.alma_export_soul(ptr);
            PetStorage.saveSoulBytes(new Uint8Array(wasm.memory.buffer, ptr, 48).slice());
            return v;
          }
          return Math.floor(Math.random() * (max - min + 1)) + min;
        }
      });
      ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
    } catch (err) {
      status.textContent = err.message;
      status.className = "compile-status err";
    }
  }

  document.getElementById("btnCompileRun").onclick = compileAndRun;
  document.getElementById("btnA").onclick = compileAndRun;
  document.getElementById("btnB").onclick = compileAndRun;
  document.getElementById("btnC").onclick = () => {
    if (PetStorage.isEmptyBody()) return;
    document.getElementById("petFace").textContent = "( - ‿ - ) zZ";
    document.getElementById("petSpeech").textContent = "Descansando no bolso...";
    addLog("Botão C: descanso");
  };

  document.getElementById("btnBirth").onclick = () => {
    if (wasm.alma_is_born()) return;
    const entropy = new Uint32Array(8);
    crypto.getRandomValues(entropy);
    const ts = Math.floor(Date.now() / 1000);
    wasm.alma_init_birth(
      entropy[0], entropy[1], entropy[2], entropy[3],
      entropy[4], entropy[5], entropy[6], entropy[7], ts
    );
    const ptr = wasm.alma_get_scratch_ptr();
    wasm.alma_export_soul(ptr);
    PetStorage.saveSoulBytes(new Uint8Array(wasm.memory.buffer, ptr, 48).slice());
    PetStorage.setEmptyBody(false);
    refreshHeader();
    addLog("NASCIMENTO ÚNICO realizado!");
  };

  document.getElementById("btnTestRoll").onclick = () => {
    const val = wasm.alma_is_born() ? wasm.alma_roll_range(1, 100) : Math.floor(Math.random() * 100) + 1;
    document.getElementById("rollOutput").textContent = "Último sorteio: " + val;
  };

  document.getElementById("btnClearLog").onclick = () => {
    logs = [];
    PetStorage.saveLogs(logs);
    document.getElementById("motorLog").innerHTML = "";
    if (compiled) ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
  };

  document.getElementById("btnCopyPrompt").onclick = async () => {
    const prompt = `Edite/melhore as regras DSL do meu Pet-Relógio.\nComandos válidos: VAR x = ..., SE cond ENTÃO / SENÃO / FIM, REPITA N / FIM, falar("..."), rosto("..."), log("..."), sorteio(min, max).\n\nREGRAS ATUAIS:\n${dslEl.value}\n\nÚLTIMOS LOGS:\n${logs.slice(-10).join("\n")}`;
    await navigator.clipboard.writeText(prompt);
    addLog("Prompt + Regras copiados para a área de transferência!");
  };

  // Config GitHub Pulo
  const dockMode = document.getElementById("dockMode");
  const ghToken = document.getElementById("ghToken");
  const ghGistId = document.getElementById("ghGistId");
  const ghRepo = document.getElementById("ghRepo");
  const ghPath = document.getElementById("ghPath");

  const savedCfg = PetStorage.loadGitHubCfg();
  if (savedCfg.mode) dockMode.value = savedCfg.mode;
  if (savedCfg.token) ghToken.value = savedCfg.token;
  if (savedCfg.gistId) ghGistId.value = savedCfg.gistId;
  if (savedCfg.repo) ghRepo.value = savedCfg.repo;
  if (savedCfg.path) ghPath.value = savedCfg.path;

  function syncDockFields() {
    const isGist = dockMode.value === "gist";
    document.getElementById("gistFields").classList.toggle("hidden", !isGist);
    document.getElementById("repoFields").classList.toggle("hidden", isGist);
  }
  dockMode.onchange = syncDockFields;
  syncDockFields();

  function readCfg() {
    const cfg = {
      mode: dockMode.value,
      token: ghToken.value.trim(),
      gistId: ghGistId.value.trim(),
      repo: ghRepo.value.trim(),
      path: ghPath.value.trim() || "doca/pacote_alma.json"
    };
    PetStorage.saveGitHubCfg(cfg);
    return cfg;
  }

  document.getElementById("btnDropDock").onclick = async () => {
    const st = document.getElementById("jumpStatus");
    try {
      const cfg = readCfg();
      if (!cfg.token) throw new Error("Informe o GitHub Token.");
      if (!wasm.alma_is_born()) throw new Error("Faça o Nascimento Único antes de soltar na Doca.");
      const ptr = wasm.alma_get_scratch_ptr();
      wasm.alma_export_soul(ptr);
      const soulBytes = new Uint8Array(wasm.memory.buffer, ptr, 48).slice();
      const { compRules, compLog } = ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
      const pkg = {
        estado: "NA_DOCA",
        gen_id: wasm.alma_get_gen_id(),
        alma_soul_b64: PetStorage.toB64(soulBytes),
        regras_dsl: dslEl.value,
        regras_hs_b64: PetStorage.toB64(compRules),
        log_hs_b64: PetStorage.toB64(compLog),
        logs_texto: logs.slice(-40)
      };
      const res = await GitHubJump.dropToDock(cfg, pkg);
      if (res.gistId) ghGistId.value = res.gistId;
      readCfg();
      PetStorage.wipeLocalPet();
      refreshHeader();
      st.textContent = "Solto na Doca! Este aparelho agora é CORPO_VAZIO.";
    } catch (e) {
      st.textContent = "Erro: " + e.message;
    }
  };

  document.getElementById("btnPullDock").onclick = async () => {
    const st = document.getElementById("jumpStatus");
    try {
      const cfg = readCfg();
      if (!cfg.token) throw new Error("Informe o GitHub Token.");
      const pkg = await GitHubJump.pullFromDock(cfg);
      const soulBytes = PetStorage.fromB64(pkg.alma_soul_b64);
      const ptr = wasm.alma_get_scratch_ptr();
      new Uint8Array(wasm.memory.buffer, ptr, 48).set(soulBytes);
      if (!wasm.alma_import_soul(ptr)) throw new Error("CRC32 inválido no alma.soul!");
      PetStorage.saveSoulBytes(soulBytes);
      PetStorage.setEmptyBody(false);
      dslEl.value = pkg.regras_dsl || DEFAULT_DSL;
      logs = pkg.logs_texto || [];
      PetStorage.saveLogs(logs);
      refreshHeader();
      compileAndRun();
      st.textContent = "Puxado com sucesso! gen_id=" + pkg.gen_id;
    } catch (e) {
      st.textContent = "Erro: " + e.message;
    }
  };

  // Navegacao Mobile (Galaxy A36)
  document.querySelectorAll(".nav-btn").forEach(btn => {
    btn.onclick = () => {
      document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
      btn.classList.add("active");
      document.querySelector(`.panel[data-tab="${btn.dataset.target}"]`).classList.add("active");
    };
  });

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }

  refreshHeader();
  compileAndRun();
})();
