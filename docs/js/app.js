/*
 * app.js - Orquestrador Estagio 0 v2 (6 Botoes + Menu + Respiracao + Pulo Facil)
 */
(async function () {
  const TEMPLATE_6_BOTOES = `# Regras 6 Botões do Pet-Relógio (Estágio 0)
# Variável "acao" recebe o item escolhido no menu com ◀ ▶ ✓
SE acao == "carinho" ENTÃO
  rosto("( ^ ▽ ^ ) ♥")
  falar("Que bom te ver por aqui!")
  log("Ação: carinho")
FIM
SE acao == "triste" ENTÃO
  rosto("( ; ‿ ; )")
  falar("Tô com você. Aperte ★ se quiser respirar.")
  log("Ação: triste")
FIM
SE acao == "ansioso" ENTÃO
  rosto("( • _ • )")
  falar("Devagar. Um passo de cada vez.")
  log("Ação: ansioso")
FIM
SE acao == "legal" ENTÃO
  rosto("★ ( ≧▽≦ ) ★")
  falar("Mandou muito bem! Vou guardar isso!")
  log("Ação: algo legal")
FIM
SE acao == "besteira" ENTÃO
  rosto("( • ﹏ • )")
  falar("Acontece. Respira e recomeça.")
  log("Ação: besteira")
FIM
SE acao == "ciclo" ENTÃO
  VAR humor = sorteio(1, 10)
  SE humor > 5 ENTÃO
    rosto("( ^ ‿ ^ )")
    falar("Tudo firme no bolso!")
  SENÃO
    rosto("( • ‿ • )")
    falar("Dia calmo por aqui.")
  FIM
  log("Ciclo completo executado")
FIM`;

  const MENU_ITEMS = [
    { id: "carinho", label: "Oi / Carinho" },
    { id: "triste", label: "Tô triste" },
    { id: "ansioso", label: "Tô ansioso" },
    { id: "legal", label: "Fiz algo legal" },
    { id: "besteira", label: "Fiz besteira" },
    { id: "respirar", label: "Respirar 4-4-4" },
    { id: "ciclo", label: "Rodar Regras" }
  ];

  let wasm = null;
  let compiled = null;
  let logs = PetStorage.loadLogs();
  let menuIdx = 0;
  let screenOn = true;
  let breathTimer = null;

  function addLog(msg) {
    const ts = new Date().toLocaleTimeString("pt-BR");
    logs.push(`[${ts}] ${msg}`);
    PetStorage.saveLogs(logs);
    const box = document.getElementById("motorLog");
    box.innerHTML = logs.slice(-40).map(l => `<div>${l}</div>`).join("");
    box.scrollTop = box.scrollHeight;
    if (compiled) ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
  }

  function stopBreathing() {
    if (breathTimer) {
      clearInterval(breathTimer);
      breathTimer = null;
    }
  }

  function startBreathing() {
    if (!screenOn || PetStorage.isEmptyBody()) return;
    stopBreathing();
    const phases = [
      { face: "(   o   )", msg: "Inspire fundo... (4s)" },
      { face: "(  (O)  )", msg: "Segure o ar... (4s)" },
      { face: "(   .   )", msg: "Solte devagar... (4s)" }
    ];
    let step = 0;
    const renderPhase = () => {
      const p = phases[step % phases.length];
      document.getElementById("petFace").textContent = p.face;
      document.getElementById("petSpeech").textContent = p.msg;
      step++;
    };
    renderPhase();
    addLog("Modo Respiração iniciado (★)");
    breathTimer = setInterval(() => {
      if (step >= 9) {
        stopBreathing();
        document.getElementById("petFace").textContent = "( • ‿ • )";
        document.getElementById("petSpeech").textContent = "Respiração concluída. Tudo bem agora.";
        return;
      }
      renderPhase();
    }, 4000);
  }

  function updateMenuLabel() {
    document.getElementById("menuLabel").textContent = MENU_ITEMS[menuIdx].label;
  }

  function refreshHeader() {
    const empty = PetStorage.isEmptyBody();
    const born = wasm ? wasm.alma_is_born() : 0;
    const gen = wasm ? wasm.alma_get_gen_id() : 0;
    const dot = document.getElementById("statusDot");
    const badge = document.getElementById("modeBadge");
    document.getElementById("genBadge").textContent = "gen_id: " + gen;
    document.getElementById("powerBadge").textContent = "Tela: " + (screenOn ? "ON" : "OFF");

    const screenEl = document.getElementById("watchScreen");
    screenEl.classList.toggle("screen-off", !screenOn);

    if (empty) {
      dot.className = "dot empty";
      badge.textContent = "CORPO_VAZIO";
      document.getElementById("watchState").textContent = "VAZIO";
      document.getElementById("petFace").textContent = "[ ⌂ ]";
      document.getElementById("petSpeech").textContent = "Casinha vazia. Puxe na aba Pulo para trazer o Pet de volta.";
      document.getElementById("soulInfo").textContent = "Este corpo está vazio (CORPO_VAZIO).";
      document.getElementById("btnBirth").disabled = false;
    } else if (born) {
      dot.className = "dot alive";
      badge.textContent = "ALMA VIVA";
      document.getElementById("watchState").textContent = screenOn ? "ALMA" : "SONO";
      document.getElementById("soulInfo").textContent = "Alma única ativa em C/WASM (Seed secreta protegida).";
      document.getElementById("btnBirth").disabled = true;
    } else {
      dot.className = "dot";
      badge.textContent = "DUMMY";
      document.getElementById("watchState").textContent = screenOn ? "DUMMY" : "SONO";
      document.getElementById("soulInfo").textContent = "Modo Boneco Dummy: teste à vontade antes do Nascimento Único.";
      document.getElementById("btnBirth").disabled = false;
    }
  }

  // Carrega alma_core.wasm
  const resp = await fetch("./wasm/alma_core.wasm");
  const bytes = await resp.arrayBuffer();
  const { instance } = await WebAssembly.instantiate(bytes, {});
  wasm = instance.exports;

  // Preserva alma ja nascida no localStorage
  const savedSoul = PetStorage.loadSoulBytes();
  if (savedSoul && !PetStorage.isEmptyBody()) {
    const ptr = wasm.alma_get_scratch_ptr();
    new Uint8Array(wasm.memory.buffer, ptr, 48).set(savedSoul);
    wasm.alma_import_soul(ptr);
  }

  setInterval(() => {
    document.getElementById("watchClock").textContent =
      new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  }, 1000);

  const dslEl = document.getElementById("dslEditor");
  dslEl.value = PetStorage.loadDSL(TEMPLATE_6_BOTOES);

  function compileAndRun(acaoId = "ciclo") {
    if (PetStorage.isEmptyBody() || !screenOn) return;
    stopBreathing();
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
      }, { acao: acaoId, menu: menuIdx });
      ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
    } catch (err) {
      status.textContent = err.message;
      status.className = "compile-status err";
    }
  }

  // 6 BOTÕES FÍSICOS
  document.getElementById("btnLeft").onclick = () => {
    if (!screenOn || PetStorage.isEmptyBody()) return;
    stopBreathing();
    menuIdx = (menuIdx - 1 + MENU_ITEMS.length) % MENU_ITEMS.length;
    updateMenuLabel();
  };

  document.getElementById("btnRight").onclick = () => {
    if (!screenOn || PetStorage.isEmptyBody()) return;
    stopBreathing();
    menuIdx = (menuIdx + 1) % MENU_ITEMS.length;
    updateMenuLabel();
  };

  document.getElementById("btnOk").onclick = () => {
    if (!screenOn || PetStorage.isEmptyBody()) return;
    const item = MENU_ITEMS[menuIdx];
    if (item.id === "respirar") {
      startBreathing();
    } else {
      compileAndRun(item.id);
    }
  };

  document.getElementById("btnBack").onclick = () => {
    if (!screenOn || PetStorage.isEmptyBody()) return;
    stopBreathing();
    menuIdx = 0;
    updateMenuLabel();
    document.getElementById("petFace").textContent = "( • ‿ • )";
    document.getElementById("petSpeech").textContent = "Voltou ao menu principal.";
  };

  document.getElementById("btnStar").onclick = () => startBreathing();

  document.getElementById("btnPower").onclick = () => {
    stopBreathing();
    screenOn = !screenOn;
    refreshHeader();
    if (!screenOn) {
      document.getElementById("petFace").textContent = "[ TELA OFF ]";
      document.getElementById("petSpeech").textContent = "Modo bolso. Aperte ⏻ para acordar.";
      addLog("Tela desligada (Modo Bolso)");
    } else if (!PetStorage.isEmptyBody()) {
      document.getElementById("petFace").textContent = "( • ‿ • )";
      document.getElementById("petSpeech").textContent = "Acordei! Use ◀ ▶ e ✓.";
      addLog("Tela ligada");
    }
  };

  document.getElementById("btnCompileRun").onclick = () => compileAndRun("ciclo");
  document.getElementById("btnLoadTemplate").onclick = () => {
    if (confirm("Substituir o texto atual do editor pelo modelo de 6 botões?")) {
      dslEl.value = TEMPLATE_6_BOTOES;
      compileAndRun("carinho");
    }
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
    const prompt = `Edite/melhore as regras DSL do meu Pet-Relógio.\nA variável "acao" recebe: "carinho", "triste", "ansioso", "legal", "besteira", "ciclo".\nComandos: VAR x = ..., SE cond ENTÃO / SENÃO / FIM, REPITA N / FIM, falar("..."), rosto("..."), log("..."), sorteio(min, max).\n\nREGRAS ATUAIS:\n${dslEl.value}\n\nÚLTIMOS LOGS:\n${logs.slice(-10).join("\n")}`;
    await navigator.clipboard.writeText(prompt);
    addLog("Prompt + Regras copiados!");
  };

  // Monta pacote unico de Pulo
  function buildJumpPackage(estado) {
    if (!wasm.alma_is_born()) throw new Error("Faça o Nascimento Único antes de pular.");
    if (!compiled) compileAndRun("ciclo");
    const ptr = wasm.alma_get_scratch_ptr();
    wasm.alma_export_soul(ptr);
    const soulBytes = new Uint8Array(wasm.memory.buffer, ptr, 48).slice();
    const { compRules, compLog } = ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
    return {
      estado,
      gen_id: wasm.alma_get_gen_id(),
      alma_soul_b64: PetStorage.toB64(soulBytes),
      regras_dsl: dslEl.value,
      regras_hs_b64: PetStorage.toB64(compRules),
      log_hs_b64: PetStorage.toB64(compLog),
      logs_texto: logs.slice(-40)
    };
  }

  function applyJumpPackage(pkg) {
    const soulBytes = PetStorage.fromB64(pkg.alma_soul_b64);
    const ptr = wasm.alma_get_scratch_ptr();
    new Uint8Array(wasm.memory.buffer, ptr, 48).set(soulBytes);
    if (!wasm.alma_import_soul(ptr)) throw new Error("CRC32 inválido no alma.soul!");
    PetStorage.saveSoulBytes(soulBytes);
    PetStorage.setEmptyBody(false);
    dslEl.value = pkg.regras_dsl || TEMPLATE_6_BOTOES;
    logs = pkg.logs_texto || [];
    PetStorage.saveLogs(logs);
    refreshHeader();
    compileAndRun("carinho");
  }

  // JEITO RÁPIDO (SEM TOKEN)
  document.getElementById("btnQuickExport").onclick = () => {
    const st = document.getElementById("quickJumpStatus");
    try {
      const pkg = buildJumpPackage("PACOTE_UNICO");
      const json = JSON.stringify(pkg);
      const blob = new Blob([json], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `pet_gen${pkg.gen_id}.soulpkg`;
      a.click();
      document.getElementById("quickPkgBox").value = json;
      PetStorage.wipeLocalPet();
      refreshHeader();
      st.textContent = "Arquivo .soulpkg baixado! Este aparelho agora é CORPO_VAZIO.";
    } catch (e) {
      st.textContent = "Erro: " + e.message;
    }
  };

  document.getElementById("btnQuickCopy").onclick = async () => {
    const st = document.getElementById("quickJumpStatus");
    try {
      const pkg = buildJumpPackage("PACOTE_UNICO");
      const json = JSON.stringify(pkg);
      document.getElementById("quickPkgBox").value = json;
      await navigator.clipboard.writeText(json);
      PetStorage.wipeLocalPet();
      refreshHeader();
      st.textContent = "Código copiado! Cole no outro aparelho. Aqui ficou CORPO_VAZIO.";
    } catch (e) {
      st.textContent = "Erro: " + e.message;
    }
  };

  document.getElementById("quickFileInput").onchange = async (ev) => {
    const file = ev.target.files[0];
    if (!file) return;
    document.getElementById("quickPkgBox").value = await file.text();
    document.getElementById("quickJumpStatus").textContent = "Arquivo carregado! Clique em '2. Receber Pet Aqui'.";
  };

  document.getElementById("btnQuickImport").onclick = () => {
    const st = document.getElementById("quickJumpStatus");
    try {
      const raw = document.getElementById("quickPkgBox").value.trim();
      if (!raw) throw new Error("Cole o código ou escolha um arquivo .soulpkg primeiro.");
      const pkg = JSON.parse(raw);
      applyJumpPackage(pkg);
      document.getElementById("quickPkgBox").value = "";
      st.textContent = "Pet recebido neste aparelho! gen_id=" + pkg.gen_id;
    } catch (e) {
      st.textContent = "Erro: " + e.message;
    }
  };

  // JEITO AUTOMÁTICO (GITHUB)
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

  document.getElementById("btnCopyGistId").onclick = async () => {
    if (ghGistId.value.trim()) {
      await navigator.clipboard.writeText(ghGistId.value.trim());
      document.getElementById("jumpStatus").textContent = "Gist ID copiado!";
    }
  };

  document.getElementById("btnDropDock").onclick = async () => {
    const st = document.getElementById("jumpStatus");
    try {
      const cfg = readCfg();
      if (!cfg.token) throw new Error("Informe o GitHub Token.");
      const pkg = buildJumpPackage("NA_DOCA");
      const res = await GitHubJump.dropToDock(cfg, pkg);
      if (res.gistId) ghGistId.value = res.gistId;
      readCfg();
      PetStorage.wipeLocalPet();
      refreshHeader();
      st.textContent = "Solto na Doca! Guarde o Gist ID e puxe no outro aparelho.";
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
      applyJumpPackage(pkg);
      st.textContent = "Puxado da Doca com sucesso! gen_id=" + pkg.gen_id;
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
    navigator.serviceWorker.register("./sw.js").then(reg => reg.update()).catch(() => {});
  }

  updateMenuLabel();
  refreshHeader();
  compileAndRun("ciclo");
})();
