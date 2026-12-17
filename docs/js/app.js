/*
 * app.js - Orquestrador Estagio 0 v3 (Escolhas Infinitas nas Regras + Alma Intocavel)
 */
(async function () {
  const TEMPLATE_INFINITO = `# === REGRAS INFINITAS DO PET-RELÓGIO ===
# Tudo o que aparece no menu e nas conversas mora AQUI.
# Variáveis ESTADO ficam salvas entre cliques e viajam no Pulo!
ESTADO carinho = 3
ESTADO energia = 8
ESTADO humor = 6
ESTADO agua_hoje = 0
ESTADO interacoes = 0
ESTADO ultimo_tema = "inicio"

# === 1. DEFINIÇÃO DOS MENUS E SUBMENUS POR "tela" ===
SE tela == "inicio" ENTÃO
  opcao("ir_sentimentos", "Sentimentos ▶")
  opcao("ir_dia", "Dia & Trabalho ▶")
  opcao("ir_cuidar", "Cuidar do Pet ▶")
  opcao("ir_brincar", "Jogos & Sorte ▶")
  opcao("ver_status", "Como estamos?")
  opcao("respirar_agora", "★ Respirar 4-4-4")
  SE energia < 3 ENTÃO
    opcao("c_descanso", "⚡ Cochilo urgente!")
  FIM
FIM

SE tela == "sentimentos" ENTÃO
  opcao("s_feliz", "Tô feliz!")
  opcao("s_triste", "Tô triste")
  opcao("s_ansioso", "Tô ansioso")
  opcao("s_cansado", "Tô exausto")
  opcao("s_orgulho", "Fiz algo legal!")
  opcao("s_erro", "Fiz besteira")
  opcao("s_paz", "Tô em paz")
  opcao("cmd_voltar", "↩ Voltar")
FIM

SE tela == "dia" ENTÃO
  opcao("d_agua", "Bebi água (" + agua_hoje + " hoje)")
  opcao("d_pausa", "Pausa de 2 min")
  opcao("d_foco", "Modo Foco")
  opcao("d_pesado", "Dia pesado...")
  opcao("cmd_voltar", "↩ Voltar")
FIM

SE tela == "cuidar" ENTÃO
  opcao("c_carinho", "Fazer carinho ♥")
  opcao("c_energia", "Dar lanche (+energia)")
  opcao("c_descanso", "Tirar cochilo")
  opcao("c_pensar", "O que você pensa?")
  opcao("cmd_voltar", "↩ Voltar")
FIM

SE tela == "brincar" ENTÃO
  opcao("b_dado", "Rolar dado (1-6)")
  opcao("b_moeda", "Cara ou Coroa")
  opcao("b_oraculo", "Conselho da Alma")
  opcao("b_sorte", "Número da sorte")
  opcao("cmd_voltar", "↩ Voltar")
FIM

# === 2. NAVEGAÇÃO ENTRE SUBMENUS ===
SE acao == "ir_sentimentos" ENTÃO
  ir_para("sentimentos")
  rosto("( • ‿ • )")
  falar("Como você está por dentro agora?")
FIM

SE acao == "ir_dia" ENTÃO
  ir_para("dia")
  rosto("( • _ • )")
  falar("Como anda seu ritmo hoje?")
FIM

SE acao == "ir_cuidar" ENTÃO
  ir_para("cuidar")
  rosto("( ^ ‿ ^ )")
  falar("Energia: " + energia + " | Carinho: " + carinho)
FIM

SE acao == "ir_brincar" ENTÃO
  ir_para("brincar")
  rosto("★ ( • ▽ • ) ★")
  falar("Sorteios regidos direto pela Alma!")
FIM

SE acao == "cmd_voltar" ENTÃO
  voltar()
  rosto("( • ‿ • )")
  falar("De volta ao menu anterior.")
FIM

SE acao == "respirar_agora" ENTÃO
  respirar()
FIM

# === 3. AÇÕES DE SENTIMENTOS ===
SE acao == "s_feliz" ENTÃO
  interacoes = interacoes + 1
  humor = humor + 1
  ultimo_tema = "alegria"
  rosto("★ ( ≧▽≦ ) ★")
  falar("Que massa! Seu sorriso carrega meu dia!")
  log("Sentimento: feliz")
FIM

SE acao == "s_triste" ENTÃO
  interacoes = interacoes + 1
  ultimo_tema = "tristeza"
  rosto("( ; ‿ ; )")
  falar("Tô aqui com você. Sem pressa, aperta ★ se quiser respirar.")
  log("Sentimento: triste")
FIM

SE acao == "s_ansioso" ENTÃO
  interacoes = interacoes + 1
  ultimo_tema = "ansiedade"
  rosto("( • _ • )")
  falar("Um passo de cada vez. O agora cabe na palma da mão.")
  log("Sentimento: ansioso")
FIM

SE acao == "s_cansado" ENTÃO
  interacoes = interacoes + 1
  SE energia > 1 ENTÃO
    energia = energia - 1
  FIM
  ultimo_tema = "cansaco"
  rosto("( - _ - ) zZ")
  falar("Você já carregou peso demais hoje. Merece uma pausa.")
  log("Sentimento: exausto")
FIM

SE acao == "s_orgulho" ENTÃO
  interacoes = interacoes + 1
  carinho = carinho + 1
  humor = humor + 1
  ultimo_tema = "conquista"
  rosto("✧ ( ^ ▽ ^ ) ✧")
  falar("Mandou muito bem! Vou guardar essa vitória!")
  log("Sentimento: orgulho")
FIM

SE acao == "s_erro" ENTÃO
  interacoes = interacoes + 1
  ultimo_tema = "aprendizado"
  rosto("( • ﹏ • )")
  falar("Todo mundo erra. Respira fundo e recomeça leve.")
  log("Sentimento: besteira")
FIM

SE acao == "s_paz" ENTÃO
  interacoes = interacoes + 1
  humor = humor + 1
  ultimo_tema = "paz"
  rosto("( ˘ ‿ ˘ )")
  falar("Silêncio bom... gosto de ficar no bolso assim.")
  log("Sentimento: em paz")
FIM

# === 4. DIA & TRABALHO ===
SE acao == "d_agua" ENTÃO
  agua_hoje = agua_hoje + 1
  energia = energia + 1
  interacoes = interacoes + 1
  rosto("( ^ ▽ ^ ) ~💧")
  falar("Boa! Copo #" + agua_hoje + " registrado.")
  log("Água hoje: " + agua_hoje)
FIM

SE acao == "d_pausa" ENTÃO
  energia = energia + 1
  rosto("( ˘ ◡ ˘ ) ☕")
  falar("2 minutinhos longe das telas fazem milagre.")
  log("Pausa rápida")
FIM

SE acao == "d_foco" ENTÃO
  rosto("( •̀ ‿ •́ )✧")
  falar("Modo foco ligado! Só uma tarefa por vez.")
  log("Modo foco")
FIM

SE acao == "d_pesado" ENTÃO
  rosto("( •́ ‿ •̀ )")
  falar("Quando o dia pesa, divide em pedaços pequenos. Tô contigo.")
  log("Dia pesado")
FIM

# === 5. CUIDAR DO PET ===
SE acao == "c_carinho" ENTÃO
  carinho = carinho + 1
  humor = humor + 1
  interacoes = interacoes + 1
  rosto("( ♥ ‿ ♥ )")
  falar("Obrigado pelo carinho! Nível: " + carinho)
  log("Carinho recebido (" + carinho + ")")
FIM

SE acao == "c_energia" ENTÃO
  energia = energia + 2
  interacoes = interacoes + 1
  rosto("( ^ ◡ ^ ) 🍙")
  falar("Nhac! Energia subiu para " + energia + ".")
  log("Lanche: energia=" + energia)
FIM

SE acao == "c_descanso" ENTÃO
  energia = energia + 3
  rosto("( - ‿ - ) zZ")
  falar("Cochilo recarregado! Energia agora: " + energia)
  log("Cochilo: energia=" + energia)
FIM

SE acao == "c_pensar" ENTÃO
  VAR p = sorteio(1, 4)
  SE p == 1 ENTÃO
    rosto("( • ‿ • ) ?")
    falar("Já conversamos " + interacoes + " vezes. Cada clique conta.")
  SENÃO SE p == 2 ENTÃO
    rosto("( ˘ ‿ ˘ )")
    falar("Mesmo no silêncio, minha Alma continua a mesma.")
  SENÃO SE p == 3 ENTÃO
    rosto("( ^ ‿ ^ )")
    falar("Lembra que você bebeu " + agua_hoje + " copos de água!")
  SENÃO
    rosto("✧ ( • ‿ • ) ✧")
    falar("O último assunto foi: " + ultimo_tema)
  FIM
FIM

# === 6. JOGOS & SORTE (ALMA REGEDORA) ===
SE acao == "b_dado" ENTÃO
  VAR d = sorteio(1, 6)
  rosto("[ 🎲 " + d + " ]")
  falar("A Alma rolou um " + d + " no dado!")
  log("Dado: " + d)
FIM

SE acao == "b_moeda" ENTÃO
  VAR m = sorteio(1, 2)
  SE m == 1 ENTÃO
    rosto("( 🪙 CARA )")
    falar("Deu CARA!")
  SENÃO
    rosto("( 🪙 COROA )")
    falar("Deu COROA!")
  FIM
FIM

SE acao == "b_oraculo" ENTÃO
  VAR c = sorteio(1, 5)
  rosto("✧ ( • ‿ • ) ✧")
  SE c == 1 ENTÃO
    falar("Conselho: hoje vale mais constância que pressa.")
  SENÃO SE c == 2 ENTÃO
    falar("Conselho: fale com você mesmo como falaria com um amigo.")
  SENÃO SE c == 3 ENTÃO
    falar("Conselho: faça o próximo passo pequeno agora.")
  SENÃO SE c == 4 ENTÃO
    falar("Conselho: descanse antes de chegar no limite.")
  SENÃO
    falar("Conselho: celebre algo pequeno que deu certo hoje.")
  FIM
  log("Oráculo consultado")
FIM

SE acao == "b_sorte" ENTÃO
  VAR n = sorteio(1, 99)
  rosto("★ ( " + n + " ) ★")
  falar("Seu número único da Alma agora é " + n + "!")
  log("Número da sorte: " + n)
FIM

# === 7. STATUS GERAL ===
SE acao == "ver_status" ENTÃO
  rosto("( ^ ‿ ^ )")
  falar("Energia " + energia + " | Carinho " + carinho + " | Água " + agua_hoje + " | Cliques " + interacoes)
FIM

# === 8. CONVERSA LIVRE (TEXTO DIGITADO) ===
SE acao == "fala_livre" ENTÃO
  interacoes = interacoes + 1
  SE contem(texto, "oi") OU contem(texto, "ola") OU contem(texto, "bom dia") OU contem(texto, "boa tarde") OU contem(texto, "boa noite") ENTÃO
    rosto("( ^ ▽ ^ )/")
    falar("Oi! Que bom falar com você! Como tá o dia?")
  SENÃO SE contem(texto, "triste") OU contem(texto, "mal") OU contem(texto, "sozinho") OU contem(texto, "chateado") ENTÃO
    ultimo_tema = "tristeza"
    rosto("( ; ‿ ; )")
    falar("Sinto muito que esteja assim. Tô bem aqui do seu lado.")
  SENÃO SE contem(texto, "ansios") OU contem(texto, "medo") OU contem(texto, "nervos") OU contem(texto, "estress") ENTÃO
    ultimo_tema = "ansiedade"
    rosto("( • _ • )")
    falar("Respira comigo um segundo. Vamos atravessar isso devagar.")
  SENÃO SE contem(texto, "cansad") OU contem(texto, "sono") OU contem(texto, "exausto") OU contem(texto, "trabalh") ENTÃO
    ultimo_tema = "cansaco"
    rosto("( - _ - ) zZ")
    falar("Tá puxado né? Se puder, faz uma pausa e toma uma água.")
  SENÃO SE contem(texto, "feliz") OU contem(texto, "legal") OU contem(texto, "consegui") OU contem(texto, "otimo") OU contem(texto, "bom") ENTÃO
    humor = humor + 1
    ultimo_tema = "alegria"
    rosto("★ ( ≧▽≦ ) ★")
    falar("Que notícia boa! Fico feliz de verdade com você!")
  SENÃO SE contem(texto, "obrigad") OU contem(texto, "amo") OU contem(texto, "gosto") OU contem(texto, "amigo") ENTÃO
    carinho = carinho + 1
    rosto("( ♥ ‿ ♥ )")
    falar("Também gosto muito de estar com você!")
  SENÃO SE contem(texto, "sorte") OU contem(texto, "conselho") OU contem(texto, "ajuda") OU contem(texto, "decidir") ENTÃO
    VAR r = sorteio(1, 2)
    rosto("✧ ( • ‿ • ) ✧")
    SE r == 1 ENTÃO
      falar("Minha Alma diz: vai pelo caminho que te dá mais paz.")
    SENÃO
      falar("Minha Alma diz: confia no que você já construiu até aqui.")
    FIM
  SENÃO
    VAR alt = sorteio(1, 3)
    rosto("( • ‿ • )")
    SE alt == 1 ENTÃO
      falar("Ouvi você! Guardei isso no meu log.")
    SENÃO SE alt == 2 ENTÃO
      falar("Entendi. Quer me contar mais ou escolher algo no menu?")
    SENÃO
      falar("Tô prestando atenção em você por aqui.")
    FIM
  FIM
  log("Você disse: " + texto)
FIM

# === 9. CICLO INICIAL / TESTE ===
SE acao == "ciclo" ENTÃO
  VAR r = sorteio(1, 10)
  SE r > 5 ENTÃO
    rosto("( ^ ‿ ^ )")
    falar("Tudo vivo! Navegue com ◀ ▶ ✓ ou fale algo livre.")
  SENÃO
    rosto("( • ‿ • )")
    falar("Pronto no bolso! Todas as opções vêm das Regras.")
  FIM
FIM`;

  let wasm = null;
  let compiled = null;
  let logs = PetStorage.loadLogs();
  let estadoVars = PetStorage.loadEstadoVars();
  let currentTela = "inicio";
  let telaStack = [];
  let menuOptions = [];
  let menuIdx = 0;
  let screenOn = true;
  let breathTimer = null;

  const dslEl = document.getElementById("dslEditor");

  function addLog(msg) {
    const ts = new Date().toLocaleTimeString("pt-BR");
    logs.push(`[${ts}] ${msg}`);
    PetStorage.saveLogs(logs);
    renderLogs();
    if (compiled) ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
  }

  function renderLogs() {
    const box = document.getElementById("motorLog");
    box.innerHTML = logs.slice(-40).map(l => {
      const safe = String(l).replace(/</g, "&lt;").replace(/>/g, "&gt;");
      return `<div>${safe}</div>`;
    }).join("");
    box.scrollTop = box.scrollHeight;
  }

  function renderEstadoView() {
    const el = document.getElementById("estadoView");
    const keys = Object.keys(estadoVars);
    if (!keys.length) {
      el.textContent = "ESTADO: (vazio)";
      return;
    }
    el.textContent = "ESTADO: " + keys.map(k => `${k}=${estadoVars[k]}`).join(" | ");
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

  function buildInitialVars(acao, extraText = "") {
    const now = new Date();
    return {
      acao,
      tela: currentTela,
      texto: extraText,
      hora: now.getHours(),
      minuto: now.getMinutes(),
      vivo: wasm && wasm.alma_is_born() ? 1 : 0
    };
  }

  function refreshMenuFromRules() {
    menuOptions = [];
    if (!compiled || PetStorage.isEmptyBody()) {
      renderMenuUI();
      return;
    }
    MotorExecutor.run(
      compiled,
      {
        onOpcao: (id, label) => {
          menuOptions.push({ id, label });
        }
      },
      buildInitialVars("__menu__", ""),
      { ...estadoVars },
      { menuMode: true }
    );
    if (menuOptions.length === 0) {
      menuIdx = 0;
    } else if (menuIdx >= menuOptions.length) {
      menuIdx = 0;
    }
    renderMenuUI();
  }

  function renderMenuUI() {
    const telaEl = document.getElementById("watchTela");
    const crumbs = telaStack.length ? [...telaStack, currentTela].join(" > ") : currentTela;
    telaEl.textContent = crumbs;

    const labelEl = document.getElementById("menuLabel");
    const counterEl = document.getElementById("menuCounter");
    const chipsEl = document.getElementById("quickOptions");
    chipsEl.innerHTML = "";

    if (!menuOptions.length) {
      labelEl.textContent = currentTela === "inicio"
        ? "Sem opcao() nas Regras"
        : "(Vazio — ↩ Voltar)";
      counterEl.textContent = "0/0";
      return;
    }

    const cur = menuOptions[menuIdx];
    labelEl.textContent = `[${menuIdx + 1}/${menuOptions.length}] ${cur.label}`;
    counterEl.textContent = `${menuIdx + 1}/${menuOptions.length}`;

    menuOptions.forEach((opt, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "opt-chip" + (idx === menuIdx ? " selected" : "");
      btn.textContent = opt.label;
      btn.onclick = () => {
        if (!screenOn || PetStorage.isEmptyBody()) return;
        menuIdx = idx;
        renderMenuUI();
        executeAction(opt.id);
      };
      chipsEl.appendChild(btn);
    });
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
      document.getElementById("soulInfo").textContent = "Alma única ativa em C/WASM (Intocável — Seed secreta protegida).";
      document.getElementById("btnBirth").disabled = true;
    } else {
      dot.className = "dot";
      badge.textContent = "DUMMY";
      document.getElementById("watchState").textContent = screenOn ? "DUMMY" : "SONO";
      document.getElementById("soulInfo").textContent = "Modo Boneco Dummy: teste à vontade antes do Nascimento Único.";
      document.getElementById("btnBirth").disabled = false;
    }
  }

  function compileRulesOnly() {
    const status = document.getElementById("compileStatus");
    try {
      compiled = DSLCompiler.compile(dslEl.value);
      PetStorage.saveDSL(dslEl.value);
      status.textContent = `Compilado: ${compiled.packed.length} B de bytecode (${compiled.strings.length} textos).`;
      status.className = "compile-status";
      refreshMenuFromRules();
      ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
      return true;
    } catch (err) {
      status.textContent = err.message;
      status.className = "compile-status err";
      return false;
    }
  }

  function executeAction(acaoId, textoLivre = "") {
    if (PetStorage.isEmptyBody() || !screenOn) return;
    stopBreathing();
    if (!compiled && !compileRulesOnly()) return;

    const prevTela = currentTela;
    MotorExecutor.run(
      compiled,
      {
        onFalar: (t) => document.getElementById("petSpeech").textContent = t,
        onRosto: (r) => document.getElementById("petFace").textContent = r,
        onLog: (m) => addLog(m),
        onIrPara: (novaTela) => {
          if (novaTela && novaTela !== currentTela) {
            telaStack.push(currentTela);
            currentTela = novaTela;
            menuIdx = 0;
          }
          return currentTela;
        },
        onVoltar: () => {
          currentTela = telaStack.length ? telaStack.pop() : "inicio";
          menuIdx = 0;
          return currentTela;
        },
        onRespirar: () => startBreathing(),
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
      },
      buildInitialVars(acaoId, textoLivre),
      estadoVars,
      { menuMode: false }
    );

    PetStorage.saveEstadoVars(estadoVars);
    renderEstadoView();
    if (prevTela !== currentTela || menuOptions.length === 0) {
      refreshMenuFromRules();
    } else {
      refreshMenuFromRules();
    }
    ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
  }

  // Carrega alma_core.wasm (100% intocada)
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

  // Carrega regras preservando edições do usuário; migra apenas se ainda for o modelo antigo intocado
  const savedDsl = PetStorage.loadDSL(TEMPLATE_INFINITO);
  if (savedDsl.startsWith("# Regras 6 Botões do Pet-Relógio (Estágio 0)") && !savedDsl.includes("opcao(")) {
    dslEl.value = TEMPLATE_INFINITO;
    PetStorage.saveDSL(TEMPLATE_INFINITO);
  } else {
    dslEl.value = savedDsl;
  }

  // 6 BOTÕES FÍSICOS
  document.getElementById("btnLeft").onclick = () => {
    if (!screenOn || PetStorage.isEmptyBody() || !menuOptions.length) return;
    stopBreathing();
    menuIdx = (menuIdx - 1 + menuOptions.length) % menuOptions.length;
    renderMenuUI();
  };

  document.getElementById("btnRight").onclick = () => {
    if (!screenOn || PetStorage.isEmptyBody() || !menuOptions.length) return;
    stopBreathing();
    menuIdx = (menuIdx + 1) % menuOptions.length;
    renderMenuUI();
  };

  document.getElementById("btnOk").onclick = () => {
    if (!screenOn || PetStorage.isEmptyBody()) return;
    if (!menuOptions.length) return;
    executeAction(menuOptions[menuIdx].id);
  };

  document.getElementById("btnBack").onclick = () => {
    if (!screenOn || PetStorage.isEmptyBody()) return;
    stopBreathing();
    if (telaStack.length > 0) {
      currentTela = telaStack.pop();
      menuIdx = 0;
      refreshMenuFromRules();
      document.getElementById("petFace").textContent = "( • ‿ • )";
      document.getElementById("petSpeech").textContent = "Voltou para: " + currentTela;
    } else {
      currentTela = "inicio";
      menuIdx = 0;
      refreshMenuFromRules();
      document.getElementById("petFace").textContent = "( • ‿ • )";
      document.getElementById("petSpeech").textContent = "Menu principal.";
    }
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
      document.getElementById("petSpeech").textContent = "Acordei! Use ◀ ▶ ✓ ou fale algo.";
      addLog("Tela ligada");
    }
  };

  // FALA LIVRE
  const freeInput = document.getElementById("freeTextInput");
  function sendFreeText() {
    const txt = freeInput.value.trim();
    if (!txt) return;
    freeInput.value = "";
    executeAction("fala_livre", txt);
  }
  document.getElementById("btnSendFree").onclick = sendFreeText;
  freeInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendFreeText();
  });

  document.getElementById("btnCompileRun").onclick = () => {
    if (compileRulesOnly()) executeAction("ciclo");
  };

  document.getElementById("btnLoadTemplate").onclick = () => {
    if (confirm("Substituir as regras atuais pelo Modelo Infinito? (Sua Alma NÃO é alterada!)")) {
      dslEl.value = TEMPLATE_INFINITO;
      currentTela = "inicio";
      telaStack = [];
      menuIdx = 0;
      if (compileRulesOnly()) executeAction("ciclo");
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
    if (wasm.alma_is_born()) {
      const ptr = wasm.alma_get_scratch_ptr();
      wasm.alma_export_soul(ptr);
      PetStorage.saveSoulBytes(new Uint8Array(wasm.memory.buffer, ptr, 48).slice());
    }
    document.getElementById("rollOutput").textContent = "Último sorteio: " + val;
  };

  document.getElementById("btnClearLog").onclick = () => {
    logs = [];
    PetStorage.saveLogs(logs);
    renderLogs();
    if (compiled) ESP32Visualizer.update(dslEl.value, compiled.packed, logs);
  };

  document.getElementById("btnCopyPrompt").onclick = async () => {
    const prompt = `Edite ou expanda as regras DSL do meu Pet-Relógio.
Você pode criar INFINITOS menus, submenus, jogos, diálogos e respostas livres direto nas regras!

GUIA DA LINGUAGEM DSL:
- ESTADO nome = valor  (salvo permanentemente entre cliques e pulos)
- VAR nome = valor     (temporária da execução)
- SE cond ENTÃO ... SENÃO SE cond ENTÃO ... SENÃO ... FIM
- Operadores: ==, !=, <, >, <=, >=, E, OU, NAO, +, -, *, /, %, (...)
- REPITA N ... FIM | ENQUANTO cond ... FIM
- opcao("id_acao", "Texto no menu") -> define opções quando tela == "..."
- ir_para("nome_tela") e voltar()  -> navega entre submenus
- falar("..."), rosto("..."), log("..."), respirar()
- sorteio(min, max) -> aleatoriedade regida pela Alma em C
- contem(texto, "trecho") -> verifica palavras na fala livre (ignora acento/maiúscula)
- Variáveis prontas do sistema: acao, tela, texto, hora, minuto, vivo (acao=="fala_livre" quando o usuário digita)

ESTADO ATUAL: ${JSON.stringify(estadoVars)}

REGRAS ATUAIS:
${dslEl.value}

ÚLTIMOS LOGS:
${logs.slice(-10).join("\n")}`;
    await navigator.clipboard.writeText(prompt);
    addLog("Prompt completo + Regras copiados para IA!");
  };

  // Monta pacote unico de Pulo
  function buildJumpPackage(estado) {
    if (!wasm.alma_is_born()) throw new Error("Faça o Nascimento Único antes de pular.");
    if (!compiled) compileRulesOnly();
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
      logs_texto: logs.slice(-40),
      estado_vars: estadoVars,
      tela: currentTela
    };
  }

  function applyJumpPackage(pkg) {
    const soulBytes = PetStorage.fromB64(pkg.alma_soul_b64);
    const ptr = wasm.alma_get_scratch_ptr();
    new Uint8Array(wasm.memory.buffer, ptr, 48).set(soulBytes);
    if (!wasm.alma_import_soul(ptr)) throw new Error("CRC32 inválido no alma.soul!");
    PetStorage.saveSoulBytes(soulBytes);
    PetStorage.setEmptyBody(false);
    dslEl.value = pkg.regras_dsl || TEMPLATE_INFINITO;
    logs = pkg.logs_texto || [];
    PetStorage.saveLogs(logs);
    estadoVars = pkg.estado_vars || {};
    PetStorage.saveEstadoVars(estadoVars);
    currentTela = pkg.tela || "inicio";
    telaStack = [];
    menuIdx = 0;
    refreshHeader();
    renderLogs();
    renderEstadoView();
    if (compileRulesOnly()) executeAction("ciclo");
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
      estadoVars = {};
      refreshHeader();
      renderEstadoView();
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
      estadoVars = {};
      refreshHeader();
      renderEstadoView();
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
      estadoVars = {};
      refreshHeader();
      renderEstadoView();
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

  refreshHeader();
  renderLogs();
  renderEstadoView();
  if (compileRulesOnly()) executeAction("ciclo");
})();
