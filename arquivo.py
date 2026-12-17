#!/usr/bin/env python3
"""
Fábrica e Validador do Estágio 0 (v3 - Escolhas Infinitas nas Regras)
REGRA INVIOLÁVEL: Não altera a Alma (alma_core.c, alma_core.wasm e soul no localStorage).
"""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "src"
DOCS_DIR = ROOT / "docs"
WASM_DIR = DOCS_DIR / "wasm"
JS_DIR = DOCS_DIR / "js"
CSS_DIR = DOCS_DIR / "css"
TESTS_DIR = ROOT / "tests"
WORKFLOWS_DIR = ROOT / ".github" / "workflows"


# ==============================================================================
# A ALMA EM C — 100% INTOCADA (não alterada nem por atualização nem por IA)
# ==============================================================================
ALMA_CORE_C = r'''#include <stdint.h>
#include <stddef.h>

/*
 * alma_core.c - A Alma Indivisivel (Estagio 0 -> ESP32)
 * Regedor unico da aleatoriedade. NUNCA exporta get_seed().
 * Compilacao freestanding (sem libc) para WebAssembly e ESP32.
 */

static uint32_t g_seed[8];
static uint32_t g_counter = 0;
static uint32_t g_gen_id = 0;
static uint8_t  g_born = 0;
static uint8_t  g_scratch[64];

static inline uint32_t rotl32(uint32_t x, int n) {
    return (x << n) | (x >> (32 - n));
}

static void quarter_round(uint32_t *a, uint32_t *b, uint32_t *c, uint32_t *d) {
    *a += *b; *d ^= *a; *d = rotl32(*d, 16);
    *c += *d; *b ^= *c; *b = rotl32(*b, 12);
    *a += *b; *d ^= *a; *d = rotl32(*d, 8);
    *c += *d; *b ^= *c; *b = rotl32(*b, 7);
}

static void alma_mutate(uint32_t tweak) {
    g_counter++;
    g_seed[0] ^= g_counter;
    g_seed[1] ^= tweak;
    for (int i = 0; i < 4; i++) {
        quarter_round(&g_seed[0], &g_seed[1], &g_seed[2], &g_seed[3]);
        quarter_round(&g_seed[4], &g_seed[5], &g_seed[6], &g_seed[7]);
        quarter_round(&g_seed[0], &g_seed[5], &g_seed[2], &g_seed[7]);
        quarter_round(&g_seed[4], &g_seed[1], &g_seed[6], &g_seed[3]);
    }
}

uint32_t alma_crc32(const uint8_t *data, uint32_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (uint32_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int j = 0; j < 8; j++) {
            uint32_t mask = -(crc & 1u);
            crc = (crc >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~crc;
}

uint8_t* alma_get_scratch_ptr(void) {
    return g_scratch;
}

uint32_t alma_is_born(void) {
    return (uint32_t)g_born;
}

uint32_t alma_get_gen_id(void) {
    return g_gen_id;
}

void alma_set_gen_id(uint32_t new_gen_id) {
    if (g_born && new_gen_id > g_gen_id) {
        g_gen_id = new_gen_id;
    }
}

uint32_t alma_init_birth(
    uint32_t s0, uint32_t s1, uint32_t s2, uint32_t s3,
    uint32_t s4, uint32_t s5, uint32_t s6, uint32_t s7,
    uint32_t timestamp_s
) {
    if (g_born) {
        return 0;
    }
    g_seed[0] = s0 ^ 0x61707865u;
    g_seed[1] = s1 ^ 0x3320646Eu;
    g_seed[2] = s2 ^ 0x79622D32u;
    g_seed[3] = s3 ^ 0x6B206574u;
    g_seed[4] = s4 ^ timestamp_s;
    g_seed[5] = s5;
    g_seed[6] = s6;
    g_seed[7] = s7;
    g_counter = 1;
    g_gen_id = 1;
    g_born = 1;
    alma_mutate(timestamp_s);
    return 1;
}

uint32_t alma_roll_u32(void) {
    if (!g_born) return 0;
    alma_mutate(0x9E3779B9u);
    return g_seed[0] ^ g_seed[3] ^ g_seed[6];
}

uint32_t alma_roll_range(uint32_t min_val, uint32_t max_val) {
    if (!g_born) return min_val;
    if (max_val <= min_val) return min_val;
    uint32_t span = (max_val - min_val) + 1u;
    uint32_t r = alma_roll_u32();
    return min_val + (r % span);
}

static void write_u32_le(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFFu);
    p[1] = (uint8_t)((v >> 8) & 0xFFu);
    p[2] = (uint8_t)((v >> 16) & 0xFFu);
    p[3] = (uint8_t)((v >> 24) & 0xFFu);
}

static uint32_t read_u32_le(const uint8_t *p) {
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

uint32_t alma_export_soul(uint8_t *out_buf) {
    if (!g_born || !out_buf) return 0;
    out_buf[0] = 'A'; out_buf[1] = 'L'; out_buf[2] = 'M'; out_buf[3] = 'A';
    write_u32_le(out_buf + 4, g_gen_id);
    write_u32_le(out_buf + 8, g_counter);
    for (int i = 0; i < 8; i++) {
        write_u32_le(out_buf + 12 + (i * 4), g_seed[i]);
    }
    uint32_t crc = alma_crc32(out_buf, 44);
    write_u32_le(out_buf + 44, crc);
    return 48;
}

uint32_t alma_import_soul(const uint8_t *in_buf) {
    if (!in_buf) return 0;
    if (in_buf[0] != 'A' || in_buf[1] != 'L' || in_buf[2] != 'M' || in_buf[3] != 'A') {
        return 0;
    }
    uint32_t expected_crc = read_u32_le(in_buf + 44);
    uint32_t actual_crc = alma_crc32(in_buf, 44);
    if (expected_crc != actual_crc) {
        return 0;
    }
    g_gen_id = read_u32_le(in_buf + 4);
    g_counter = read_u32_le(in_buf + 8);
    for (int i = 0; i < 8; i++) {
        g_seed[i] = read_u32_le(in_buf + 12 + (i * 4));
    }
    g_born = 1;
    return 1;
}
'''


INDEX_HTML = r'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="theme-color" content="#0b0f17" />
  <title>Pet-Relógio Evolutivo — Estágio 0</title>
  <link rel="manifest" href="./manifest.json" />
  <link rel="stylesheet" href="./css/style.css" />
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <span class="dot" id="statusDot"></span>
      <strong>Pet-Relógio</strong>
      <span class="badge" id="modeBadge">DUMMY</span>
    </div>
    <div class="top-meta">
      <span id="genBadge">gen_id: 0</span>
      <span id="powerBadge">Tela: ON</span>
    </div>
  </header>

  <main class="dashboard">
    <!-- ABA 1: PET / RELÓGIO DE 6 BOTÕES + FALA LIVRE -->
    <section class="panel active" data-tab="pet">
      <div class="card watch-card">
        <div class="watch-bezel">
          <div class="watch-screen" id="watchScreen">
            <div class="watch-header">
              <span id="watchClock">00:00</span>
              <span id="watchTela" class="watch-tela">inicio</span>
              <span id="watchState">ATIVO</span>
            </div>
            <pre class="pet-face" id="petFace">( • ‿ • )</pre>
            <div class="pet-speech" id="petSpeech">Use ◀ ▶ para escolher e ✓ para confirmar.</div>
            <div class="watch-menu-bar" id="watchMenuBar">
              <span>◀</span>
              <strong id="menuLabel">Carregando...</strong>
              <span>▶</span>
            </div>
          </div>

          <!-- 6 BOTÕES DO RELÓGIO -->
          <div class="watch-buttons-6">
            <button class="hw-btn" id="btnLeft" title="Esquerda">◀</button>
            <button class="hw-btn hw-ok" id="btnOk" title="Confirmar">✓ OK</button>
            <button class="hw-btn" id="btnRight" title="Direita">▶</button>

            <button class="hw-btn" id="btnBack" title="Voltar / Cancelar">↩ Voltar</button>
            <button class="hw-btn hw-star" id="btnStar" title="Respiração Guiada">★ Respirar</button>
            <button class="hw-btn hw-power" id="btnPower" title="Ligar / Desligar Tela">⏻ Tela</button>
          </div>
        </div>

        <!-- ATALHOS DAS OPÇÕES DEFINIDAS NAS REGRAS -->
        <div class="quick-options-wrap">
          <div class="quick-options-head">
            <span>Opções desta tela (vêm das Regras)</span>
            <span id="menuCounter">0/0</span>
          </div>
          <div class="quick-options" id="quickOptions"></div>
        </div>

        <!-- INTERAÇÃO LIVRE POR TEXTO -->
        <div class="free-talk-row">
          <input type="text" id="freeTextInput" placeholder="Diga qualquer coisa pro Pet..." />
          <button class="btn primary" id="btnSendFree" type="button">Falar</button>
        </div>
      </div>

      <div class="card soul-card">
        <h3>Identidade &amp; Alma (C / WASM — Intocável)</h3>
        <p class="muted" id="soulInfo">Carregando Alma...</p>
        <div class="btn-row">
          <button class="btn primary" id="btnBirth">Nascimento Único</button>
          <button class="btn secondary" id="btnTestRoll">Testar Sorteio</button>
        </div>
        <div class="mini-out" id="rollOutput">Último sorteio: —</div>
      </div>
    </section>

    <!-- ABA 2: REGRAS DSL + MOTOR + IA -->
    <section class="panel" data-tab="rules">
      <div class="card">
        <div class="card-head">
          <h3>Regras Dinâmicas (DSL → Bytecode)</h3>
          <div class="btn-row">
            <button class="btn ghost" id="btnLoadTemplate">Modelo Infinito</button>
            <button class="btn secondary" id="btnCompileRun">Compilar &amp; Aplicar</button>
            <button class="btn primary" id="btnCopyPrompt">Copiar p/ IA</button>
          </div>
        </div>

        <details class="help-details">
          <summary>Como criar menus, submenus e falas infinitas nas Regras</summary>
          <p class="muted">
            • <code>ESTADO x = 0</code>: variável que fica salva entre cliques e pulos.<br/>
            • <code>VAR y = 1</code>: variável temporária só desta execução.<br/>
            • <code>SE tela == "inicio" ENTÃO</code> + <code>opcao("id", "Texto")</code>: define as opções do menu desta tela.<br/>
            • <code>ir_para("subtela")</code> / <code>voltar()</code>: navega entre quantos submenus quiser.<br/>
            • <code>SE acao == "fala_livre" E contem(texto, "cansado") ENTÃO</code>: responde ao que você digitar!<br/>
            • Operadores: <code>==</code>, <code>!=</code>, <code>&lt;</code>, <code>&gt;</code>, <code>&lt;=</code>, <code>&gt;=</code>, <code>E</code>, <code>OU</code>, <code>NAO</code>, <code>+ - * / %</code>, <code>SENÃO SE</code>, <code>ENQUANTO</code>, <code>REPITA</code>.
          </p>
        </details>

        <textarea id="dslEditor" spellcheck="false"></textarea>
        <div class="compile-status" id="compileStatus">Pronto.</div>
      </div>

      <div class="card">
        <div class="card-head">
          <h3>Console do Motor &amp; Estado</h3>
          <button class="btn ghost" id="btnClearLog">Limpar Log</button>
        </div>
        <div class="mini-out" id="estadoView">ESTADO: —</div>
        <div class="log-box" id="motorLog"></div>
      </div>
    </section>

    <!-- ABA 3: VISUALIZADOR ESP32 -->
    <section class="panel" data-tab="esp32">
      <div class="card">
        <h3>Visualizador de Tamanho &amp; Limites ESP32</h3>
        <p class="muted">Compressão real <strong>Heatshrink</strong> (janela 256B, &lt;100B RAM no ESP32).</p>

        <div class="metric-grid">
          <div class="metric">
            <span>Texto DSL Bruto</span>
            <strong id="mRawRules">0 B</strong>
          </div>
          <div class="metric">
            <span>Bytecode Micro-VM</span>
            <strong id="mBytecode">0 B</strong>
          </div>
          <div class="metric">
            <span>Regras Comprimidas</span>
            <strong id="mCompRules">0 B</strong>
          </div>
          <div class="metric">
            <span>Log Comprimido</span>
            <strong id="mCompLog">0 B</strong>
          </div>
        </div>

        <div class="bar-group">
          <div class="bar-label">
            <span>RAM Alvo (Regras + Log + VM / 32 KB)</span>
            <span id="ramPct">0%</span>
          </div>
          <div class="bar-track"><div class="bar-fill" id="ramBar"></div></div>
        </div>

        <div class="bar-group">
          <div class="bar-label">
            <span>Flash Livre ESP32 (Pacote / 1.5 MB)</span>
            <span id="flashPct">0%</span>
          </div>
          <div class="bar-track"><div class="bar-fill" id="flashBar"></div></div>
        </div>

        <div class="esp-verdict" id="espVerdict">Cabe com folga no ESP32.</div>
      </div>
    </section>

    <!-- ABA 4: PULO FACILITADO -->
    <section class="panel" data-tab="jump">
      <div class="card">
        <h3>Como funciona o Pulo (Sem Clones)</h3>
        <ol class="steps-list">
          <li><strong>No aparelho atual (ex: PC):</strong> você <em>Solta</em> o Pet. Este aparelho vira casinha vazia (<code>CORPO_VAZIO</code>).</li>
          <li><strong>No outro aparelho (ex: Galaxy A36):</strong> você <em>Puxa</em> o mesmo pacote. A Alma, as Regras e o ESTADO vão juntos!</li>
        </ol>
      </div>

      <!-- MODO A: PULO RÁPIDO SEM TOKEN -->
      <div class="card">
        <h3>Jeito Rápido (Sem Token — Código ou Arquivo)</h3>
        <p class="muted">Gera um pacote único, esvazia este aparelho e você envia o código/arquivo pro A36.</p>
        <div class="btn-row">
          <button class="btn danger" id="btnQuickExport">1. Soltar &amp; Baixar .soulpkg</button>
          <button class="btn secondary" id="btnQuickCopy">Soltar &amp; Copiar Código</button>
        </div>
        <textarea id="quickPkgBox" rows="3" placeholder="Cole aqui o código de pulo recebido ou escolha o arquivo .soulpkg abaixo..."></textarea>
        <div class="btn-row">
          <label class="btn secondary file-btn">
            Escolher .soulpkg
            <input type="file" id="quickFileInput" accept=".soulpkg,.json" hidden />
          </label>
          <button class="btn primary" id="btnQuickImport">2. Receber Pet Aqui</button>
        </div>
        <div class="mini-out" id="quickJumpStatus">Pronto para pulo rápido.</div>
      </div>

      <!-- MODO B: PULO AUTOMÁTICO VIA GITHUB -->
      <div class="card">
        <h3>Jeito Automático (Doca GitHub)</h3>
        <details class="help-details">
          <summary>Não sabe pegar o Token? Clique aqui (30 segundos)</summary>
          <p class="muted">
            1. Acesse <code>github.com/settings/tokens</code> → <strong>Tokens (classic)</strong> → <strong>Generate new token</strong>.<br/>
            2. Marque só a caixinha <strong>gist</strong> e gere.<br/>
            3. Cole o token no PC e clique em <strong>Soltar na Doca</strong>. Vai aparecer um <strong>Gist ID</strong>.<br/>
            4. No Galaxy A36, cole o mesmo Token + Gist ID e clique em <strong>Puxar da Doca</strong>.
          </p>
        </details>

        <label class="field">
          <span>Modo da Doca</span>
          <select id="dockMode">
            <option value="gist">GitHub Gist Privado (Mais fácil)</option>
            <option value="repo">Repositório Privado (Dispara Actions)</option>
          </select>
        </label>

        <label class="field">
          <span>GitHub Token (salvo só neste navegador)</span>
          <input type="password" id="ghToken" placeholder="ghp_... ou github_pat_..." />
        </label>

        <div id="gistFields">
          <label class="field">
            <span>Gist ID (deixe vazio na 1ª vez no PC)</span>
            <div class="inline-field">
              <input type="text" id="ghGistId" placeholder="Gerado ao Soltar pela 1ª vez" />
              <button class="btn ghost" id="btnCopyGistId" type="button">Copiar</button>
            </div>
          </label>
        </div>

        <div id="repoFields" class="hidden">
          <label class="field">
            <span>Dono / Repositório</span>
            <input type="text" id="ghRepo" placeholder="usuario/pet-doca" />
          </label>
          <label class="field">
            <span>Caminho do Pacote</span>
            <input type="text" id="ghPath" value="doca/pacote_alma.json" />
          </label>
        </div>

        <div class="btn-row">
          <button class="btn danger" id="btnDropDock">1. Soltar na Doca</button>
          <button class="btn primary" id="btnPullDock">2. Puxar da Doca</button>
        </div>

        <div class="mini-out" id="jumpStatus">Doca pronta.</div>
      </div>
    </section>
  </main>

  <nav class="mobile-nav">
    <button class="nav-btn active" data-target="pet">Pet</button>
    <button class="nav-btn" data-target="rules">Regras/IA</button>
    <button class="nav-btn" data-target="esp32">ESP32</button>
    <button class="nav-btn" data-target="jump">Pulo</button>
  </nav>

  <script src="./js/heatshrink.js"></script>
  <script src="./js/storage.js"></script>
  <script src="./js/dsl_compiler.js"></script>
  <script src="./js/motor_executor.js"></script>
  <script src="./js/esp32_visualizer.js"></script>
  <script src="./js/github_jump.js"></script>
  <script src="./js/app.js"></script>
</body>
</html>
'''


STYLE_CSS = r'''* { box-sizing: border-box; margin: 0; padding: 0; }
:root {
  --bg: #080b12;
  --card: #111827;
  --border: #1f2937;
  --text: #e5e7eb;
  --muted: #9ca3af;
  --accent: #38bdf8;
  --ok: #22c55e;
  --warn: #f59e0b;
  --danger: #ef4444;
}
body {
  background: var(--bg);
  color: var(--text);
  font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}
.topbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 16px;
  border-bottom: 1px solid var(--border);
  background: #0d1320;
}
.brand { display: flex; align-items: center; gap: 8px; }
.dot { width: 10px; height: 10px; border-radius: 50%; background: var(--warn); }
.dot.alive { background: var(--ok); }
.dot.empty { background: var(--danger); }
.badge {
  font-size: 11px; padding: 2px 8px; border-radius: 999px;
  background: #1e293b; color: var(--accent); font-weight: 600;
}
.top-meta { display: flex; gap: 12px; font-size: 12px; color: var(--muted); }

/* Desktop FullHD 16:9: 3 colunas */
.dashboard {
  flex: 1;
  display: grid;
  grid-template-columns: 390px 1fr 390px;
  gap: 14px;
  padding: 14px;
  max-width: 1920px;
  width: 100%;
  margin: 0 auto;
}
.panel { display: flex; flex-direction: column; gap: 14px; }
.panel[data-tab="esp32"], .panel[data-tab="jump"] { grid-column: 3; }

.card {
  background: var(--card);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.card-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
h3 { font-size: 15px; font-weight: 600; }
.muted { font-size: 12px; color: var(--muted); line-height: 1.45; }
code { background: #070a10; padding: 1px 5px; border-radius: 4px; color: var(--accent); font-size: 11px; }

/* Relógio 6 Botões */
.watch-bezel {
  background: #05070c;
  border: 2px solid #273244;
  border-radius: 20px;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.watch-screen {
  background: #0b1612;
  border: 1px solid #1e3a2f;
  border-radius: 10px;
  padding: 12px;
  min-height: 185px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  transition: background 0.2s ease, opacity 0.2s ease;
}
.watch-screen.screen-off {
  background: #030506;
  border-color: #111827;
}
.watch-screen.screen-off .pet-face { color: #334155; font-size: 16px; }
.watch-screen.screen-off .pet-speech,
.watch-screen.screen-off .watch-menu-bar,
.watch-screen.screen-off .watch-header { opacity: 0.25; }

.watch-header {
  display: flex; justify-content: space-between; align-items: center;
  font-size: 11px; color: #6ee7b7; font-family: monospace; gap: 6px;
}
.watch-tela {
  color: #34d399;
  background: rgba(16, 185, 129, 0.14);
  padding: 1px 6px;
  border-radius: 4px;
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pet-face {
  font-family: monospace;
  font-size: 24px;
  text-align: center;
  color: #a7f3d0;
  margin: 8px 0;
  white-space: pre-wrap;
}
.pet-speech {
  font-size: 13px; color: #d1fae5; text-align: center; min-height: 38px;
  display: flex; align-items: center; justify-content: center; line-height: 1.35;
}
.watch-menu-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: rgba(16, 185, 129, 0.12);
  border: 1px solid #1f4d3d;
  border-radius: 6px;
  padding: 5px 10px;
  font-size: 12px;
  color: #6ee7b7;
  font-family: monospace;
  gap: 8px;
}
.watch-menu-bar strong {
  text-align: center;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.watch-buttons-6 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}
.hw-btn {
  background: #1f2937;
  color: var(--text);
  border: 1px solid #374151;
  border-radius: 10px;
  padding: 10px 6px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  min-height: 44px;
}
.hw-btn:active { transform: scale(0.96); }
.hw-ok { background: #0f2e24; border-color: #10b981; color: #6ee7b7; }
.hw-star { background: #1e1b4b; border-color: #6366f1; color: #c7d2fe; }
.hw-power { background: #29151a; border-color: #ef4444; color: #fca5a5; }

/* Atalhos rápidos das opções vindas da DSL */
.quick-options-wrap {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.quick-options-head {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: var(--muted);
}
.quick-options {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  max-height: 118px;
  overflow-y: auto;
}
.opt-chip {
  background: #0b1322;
  color: var(--text);
  border: 1px solid #263244;
  border-radius: 999px;
  padding: 6px 10px;
  font-size: 12px;
  cursor: pointer;
}
.opt-chip.selected {
  border-color: #10b981;
  background: #0f2e24;
  color: #6ee7b7;
}

/* Fala livre */
.free-talk-row {
  display: flex;
  gap: 6px;
}
.free-talk-row input {
  flex: 1;
  background: #070a10;
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px;
  font-size: 13px;
  min-height: 42px;
}

/* Editor & Log */
textarea#dslEditor {
  width: 100%;
  min-height: 330px;
  background: #070a10;
  color: #93c5fd;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12.5px;
  line-height: 1.45;
  resize: vertical;
}
textarea#quickPkgBox {
  width: 100%;
  background: #070a10;
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 8px;
  font-family: monospace;
  font-size: 11px;
}
.compile-status { font-size: 12px; color: var(--ok); }
.compile-status.err { color: var(--danger); }
.log-box {
  background: #070a10;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px;
  height: 180px;
  overflow-y: auto;
  font-family: monospace;
  font-size: 12px;
  line-height: 1.45;
}

/* Botões e Inputs */
.btn-row { display: flex; gap: 8px; flex-wrap: wrap; }
.btn {
  border: none; border-radius: 8px; padding: 10px 12px; font-size: 13px;
  font-weight: 600; cursor: pointer; min-height: 42px;
  display: inline-flex; align-items: center; justify-content: center;
}
.btn.primary { background: var(--accent); color: #041019; }
.btn.secondary { background: #1e293b; color: var(--text); border: 1px solid #334155; }
.btn.danger { background: var(--danger); color: #fff; }
.btn.ghost { background: transparent; color: var(--muted); border: 1px solid var(--border); }
.btn:disabled { opacity: 0.45; cursor: not-allowed; }
.mini-out {
  background: #070a10; border: 1px solid var(--border); border-radius: 8px;
  padding: 8px 10px; font-size: 12px; font-family: monospace; color: var(--muted);
  word-break: break-word;
}

.field { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--muted); }
.field input, .field select {
  background: #070a10; color: var(--text); border: 1px solid var(--border);
  border-radius: 8px; padding: 10px; font-size: 13px; min-height: 42px; width: 100%;
}
.inline-field { display: flex; gap: 6px; }
.hidden { display: none; }
.steps-list { padding-left: 18px; font-size: 12px; color: var(--muted); display: flex; flex-direction: column; gap: 6px; }
.help-details summary { font-size: 12px; color: var(--accent); cursor: pointer; font-weight: 600; }
.help-details p { margin-top: 6px; }

/* Medidor ESP32 */
.metric-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.metric {
  background: #070a10; border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px;
  display: flex; flex-direction: column; gap: 2px;
}
.metric span { font-size: 11px; color: var(--muted); }
.metric strong { font-size: 15px; color: var(--accent); }
.bar-group { display: flex; flex-direction: column; gap: 4px; }
.bar-label { display: flex; justify-content: space-between; font-size: 12px; color: var(--muted); }
.bar-track { height: 10px; background: #070a10; border-radius: 999px; overflow: hidden; border: 1px solid var(--border); }
.bar-fill { height: 100%; width: 0%; background: var(--ok); transition: width 0.2s ease; }
.esp-verdict { font-size: 12px; font-weight: 600; color: var(--ok); }

/* Mobile (Galaxy A36) */
.mobile-nav { display: none; }

@media (max-width: 1024px) {
  .dashboard {
    display: block;
    padding: 10px 10px calc(76px + env(safe-area-inset-bottom));
  }
  .panel { display: none; }
  .panel.active { display: flex; }
  .mobile-nav {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    position: fixed;
    bottom: 0; left: 0; right: 0;
    background: #0d1320;
    border-top: 1px solid var(--border);
    padding-bottom: env(safe-area-inset-bottom);
    z-index: 50;
  }
  .nav-btn {
    background: transparent; border: none; color: var(--muted);
    padding: 14px 4px; font-size: 13px; font-weight: 600; min-height: 50px;
  }
  .nav-btn.active { color: var(--accent); border-top: 2px solid var(--accent); }
}
'''


HEATSHRINK_JS = r'''/*
 * heatshrink.js - Compressor/Descompressor LZSS compativel com ESP32 Heatshrink
 * Parametros: window_sz2 = 8 (256B janela), lookahead_sz2 = 4 (16B lookahead)
 */
(function (global) {
  const WINDOW_SIZE = 256;
  const MIN_MATCH = 2;
  const MAX_MATCH = 17;

  class BitWriter {
    constructor() { this.bytes = []; this.cur = 0; this.bits = 0; }
    writeBits(val, count) {
      for (let i = count - 1; i >= 0; i--) {
        this.cur = (this.cur << 1) | ((val >>> i) & 1);
        this.bits++;
        if (this.bits === 8) { this.bytes.push(this.cur); this.cur = 0; this.bits = 0; }
      }
    }
    finish() {
      if (this.bits > 0) { this.cur <<= (8 - this.bits); this.bytes.push(this.cur); }
      return new Uint8Array(this.bytes);
    }
  }

  class BitReader {
    constructor(u8) { this.u8 = u8; this.byteIdx = 0; this.bitIdx = 0; }
    readBits(count) {
      let val = 0;
      for (let i = 0; i < count; i++) {
        if (this.byteIdx >= this.u8.length) return -1;
        const b = (this.u8[this.byteIdx] >>> (7 - this.bitIdx)) & 1;
        val = (val << 1) | b;
        this.bitIdx++;
        if (this.bitIdx === 8) { this.bitIdx = 0; this.byteIdx++; }
      }
      return val;
    }
  }

  function compress(input) {
    const data = input instanceof Uint8Array ? input : new TextEncoder().encode(String(input));
    const bw = new BitWriter();
    bw.writeBits(data.length & 0xff, 8);
    bw.writeBits((data.length >>> 8) & 0xff, 8);

    let i = 0;
    while (i < data.length) {
      let bestLen = 0, bestDist = 0;
      const start = Math.max(0, i - WINDOW_SIZE);
      for (let j = start; j < i; j++) {
        let len = 0;
        while (len < MAX_MATCH && i + len < data.length && data[j + len] === data[i + len]) len++;
        if (len >= MIN_MATCH && len > bestLen) { bestLen = len; bestDist = i - j; }
      }
      if (bestLen >= MIN_MATCH) {
        bw.writeBits(0, 1);
        bw.writeBits(bestDist - 1, 8);
        bw.writeBits(bestLen - MIN_MATCH, 4);
        i += bestLen;
      } else {
        bw.writeBits(1, 1);
        bw.writeBits(data[i], 8);
        i += 1;
      }
    }
    return bw.finish();
  }

  function decompress(u8) {
    if (!u8 || u8.length < 2) return new Uint8Array(0);
    const br = new BitReader(u8);
    const lo = br.readBits(8), hi = br.readBits(8);
    const outLen = lo | (hi << 8);
    const out = [];
    while (out.length < outLen) {
      const tag = br.readBits(1);
      if (tag < 0) break;
      if (tag === 1) {
        const lit = br.readBits(8);
        if (lit < 0) break;
        out.push(lit);
      } else {
        const dist = br.readBits(8) + 1;
        const len = br.readBits(4) + MIN_MATCH;
        for (let k = 0; k < len; k++) out.push(out[out.length - dist]);
      }
    }
    return new Uint8Array(out);
  }

  global.Heatshrink = { compress, decompress };
})(window);
'''


STORAGE_JS = r'''/*
 * storage.js - Persistencia Offline-First
 * Chaves da Alma (SOUL_B64 e EMPTY_BODY) preservadas 100% intactas.
 */
(function (global) {
  const KEYS = {
    SOUL_B64: "pet_alma_soul_b64",
    DSL: "pet_regras_dsl",
    LOG_EVENTS: "pet_log_events",
    EMPTY_BODY: "pet_corpo_vazio",
    GH_CFG: "pet_gh_cfg",
    ESTADO_VARS: "pet_estado_vars"
  };

  function toB64(u8) {
    let bin = "";
    for (let i = 0; i < u8.length; i++) bin += String.fromCharCode(u8[i]);
    return btoa(bin);
  }

  function fromB64(b64) {
    const bin = atob(b64);
    const u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    return u8;
  }

  function saveSoulBytes(u8) { localStorage.setItem(KEYS.SOUL_B64, toB64(u8)); }
  function loadSoulBytes() {
    const b64 = localStorage.getItem(KEYS.SOUL_B64);
    return b64 ? fromB64(b64) : null;
  }
  function saveDSL(text) { localStorage.setItem(KEYS.DSL, text); }
  function hasDSL() { return localStorage.getItem(KEYS.DSL) !== null; }
  function loadDSL(fallback) { return localStorage.getItem(KEYS.DSL) || fallback; }
  function saveLogs(arr) { localStorage.setItem(KEYS.LOG_EVENTS, JSON.stringify(arr.slice(-120))); }
  function loadLogs() {
    try { return JSON.parse(localStorage.getItem(KEYS.LOG_EVENTS) || "[]"); } catch { return []; }
  }
  function saveEstadoVars(obj) { localStorage.setItem(KEYS.ESTADO_VARS, JSON.stringify(obj || {})); }
  function loadEstadoVars() {
    try { return JSON.parse(localStorage.getItem(KEYS.ESTADO_VARS) || "{}"); } catch { return {}; }
  }
  function setEmptyBody(flag) { localStorage.setItem(KEYS.EMPTY_BODY, flag ? "1" : "0"); }
  function isEmptyBody() { return localStorage.getItem(KEYS.EMPTY_BODY) === "1"; }
  function wipeLocalPet() {
    localStorage.removeItem(KEYS.SOUL_B64);
    localStorage.removeItem(KEYS.DSL);
    localStorage.removeItem(KEYS.LOG_EVENTS);
    localStorage.removeItem(KEYS.ESTADO_VARS);
    setEmptyBody(true);
  }
  function saveGitHubCfg(cfg) { localStorage.setItem(KEYS.GH_CFG, JSON.stringify(cfg)); }
  function loadGitHubCfg() {
    try { return JSON.parse(localStorage.getItem(KEYS.GH_CFG) || "{}"); } catch { return {}; }
  }

  global.PetStorage = {
    toB64, fromB64,
    saveSoulBytes, loadSoulBytes,
    saveDSL, hasDSL, loadDSL,
    saveLogs, loadLogs,
    saveEstadoVars, loadEstadoVars,
    setEmptyBody, isEmptyBody, wipeLocalPet,
    saveGitHubCfg, loadGitHubCfg
  };
})(window);
'''


DSL_COMPILER_JS = r'''/*
 * dsl_compiler.js - Compilador DSL Dinamico -> Bytecode Micro-VM
 * Suporta: ESTADO, VAR, SE/SENAO SE/SENAO/FIM, REPITA, ENQUANTO,
 * expressoes completas (E, OU, NAO, ==, !=, <, >, <=, >=, + - * / %),
 * opcao(id, rotulo), ir_para(tela), voltar(), respirar(), contem(), sorteio().
 */
(function (global) {
  const OP = {
    HALT: 0x00,
    PUSH_NUM: 0x01,
    PUSH_STR: 0x02,
    LOAD_VAR: 0x03,
    STORE_VAR: 0x04,
    INIT_ESTADO: 0x05,
    ADD: 0x06,
    SUB: 0x07,
    MUL: 0x08,
    DIV: 0x09,
    MOD: 0x0A,
    EQ: 0x0B,
    NEQ: 0x0C,
    LT: 0x0D,
    GT: 0x0E,
    LTE: 0x0F,
    GTE: 0x10,
    AND: 0x11,
    OR: 0x12,
    NOT: 0x13,
    JMP: 0x14,
    JMP_IF_FALSE: 0x15,
    CALL_FALAR: 0x16,
    CALL_ROSTO: 0x17,
    CALL_LOG: 0x18,
    CALL_SORTEIO: 0x19,
    CALL_OPCAO: 0x1A,
    CALL_IR_PARA: 0x1B,
    CALL_VOLTAR: 0x1C,
    CALL_RESPIRAR: 0x1D,
    CALL_CONTEM: 0x1E
  };

  function tokenize(input) {
    const tokens = [];
    let i = 0;
    while (i < input.length) {
      const ch = input[i];
      if (/\s/.test(ch)) { i++; continue; }

      if (ch === '"') {
        let s = "";
        i++;
        while (i < input.length && input[i] !== '"') {
          if (input[i] === "\\" && i + 1 < input.length) {
            i++;
            s += input[i] === "n" ? "\n" : input[i];
          } else {
            s += input[i];
          }
          i++;
        }
        if (input[i] !== '"') throw new Error("Aspas não fechadas em: " + input);
        i++;
        tokens.push({ type: "STR", val: s });
        continue;
      }

      const two = input.slice(i, i + 2);
      if (["==", "!=", "<=", ">=", "&&", "||"].includes(two)) {
        tokens.push({ type: "OP", val: two });
        i += 2;
        continue;
      }

      if ("<>+-*/%!(),".includes(ch)) {
        tokens.push({ type: "OP", val: ch });
        i++;
        continue;
      }

      if (/[0-9]/.test(ch)) {
        let num = "";
        while (i < input.length && /[0-9]/.test(input[i])) num += input[i++];
        tokens.push({ type: "NUM", val: parseInt(num, 10) });
        continue;
      }

      if (/[a-zA-Z_À-ÿ]/.test(ch)) {
        let id = "";
        while (i < input.length && /[a-zA-Z0-9_À-ÿ]/.test(input[i])) id += input[i++];
        if (id === "E") tokens.push({ type: "OP", val: "&&" });
        else if (id === "OU") tokens.push({ type: "OP", val: "||" });
        else if (id === "NAO" || id === "NÃO") tokens.push({ type: "OP", val: "!" });
        else tokens.push({ type: "ID", val: id });
        continue;
      }

      throw new Error("Caractere inválido na expressão: " + ch);
    }
    return tokens;
  }

  function compile(source) {
    const lines = source.split(/\r?\n/);
    const strings = [];
    const vars = {};
    const persistNames = new Set();
    let nextVarId = 0;
    const code = [];
    const blockStack = [];

    function getVarId(name) {
      if (!(name in vars)) vars[name] = nextVarId++;
      return vars[name];
    }

    function addStr(s) {
      const idx = strings.indexOf(s);
      if (idx >= 0) return idx;
      strings.push(s);
      return strings.length - 1;
    }

    function emit(op) { code.push(op); }
    function emitU16(val) { code.push(val & 0xff, (val >>> 8) & 0xff); }
    function emitI32(val) {
      const n = val | 0;
      code.push(n & 0xff, (n >>> 8) & 0xff, (n >>> 16) & 0xff, (n >>> 24) & 0xff);
    }
    function patchU16(pos, target) {
      code[pos] = target & 0xff;
      code[pos + 1] = (target >>> 8) & 0xff;
    }

    function parseTokens(tokens) {
      let pos = 0;
      const peek = () => tokens[pos];
      const next = () => tokens[pos++];

      function parseOr() {
        let ok = parseAnd();
        while (peek() && peek().type === "OP" && peek().val === "||") {
          next();
          parseAnd();
          emit(OP.OR);
        }
        return ok;
      }

      function parseAnd() {
        let ok = parseNot();
        while (peek() && peek().type === "OP" && peek().val === "&&") {
          next();
          parseNot();
          emit(OP.AND);
        }
        return ok;
      }

      function parseNot() {
        if (peek() && peek().type === "OP" && peek().val === "!") {
          next();
          parseNot();
          emit(OP.NOT);
          return true;
        }
        return parseCmp();
      }

      function parseCmp() {
        let ok = parseAdd();
        while (peek() && peek().type === "OP" && ["==", "!=", "<", ">", "<=", ">="].includes(peek().val)) {
          const op = next().val;
          parseAdd();
          const map = { "==": OP.EQ, "!=": OP.NEQ, "<": OP.LT, ">": OP.GT, "<=": OP.LTE, ">=": OP.GTE };
          emit(map[op]);
        }
        return ok;
      }

      function parseAdd() {
        let ok = parseMul();
        while (peek() && peek().type === "OP" && (peek().val === "+" || peek().val === "-")) {
          const op = next().val;
          parseMul();
          emit(op === "+" ? OP.ADD : OP.SUB);
        }
        return ok;
      }

      function parseMul() {
        let ok = parseUnary();
        while (peek() && peek().type === "OP" && (peek().val === "*" || peek().val === "/" || peek().val === "%")) {
          const op = next().val;
          parseUnary();
          emit(op === "*" ? OP.MUL : op === "/" ? OP.DIV : OP.MOD);
        }
        return ok;
      }

      function parseUnary() {
        if (peek() && peek().type === "OP" && peek().val === "-") {
          next();
          emit(OP.PUSH_NUM); emitI32(0);
          parseUnary();
          emit(OP.SUB);
          return true;
        }
        return parsePrimary();
      }

      function parsePrimary() {
        const t = peek();
        if (!t) throw new Error("Expressão incompleta.");
        if (t.type === "NUM") {
          next();
          emit(OP.PUSH_NUM); emitI32(t.val);
          return true;
        }
        if (t.type === "STR") {
          next();
          emit(OP.PUSH_STR); emitU16(addStr(t.val));
          return true;
        }
        if (t.type === "OP" && t.val === "(") {
          next();
          parseOr();
          if (!peek() || peek().val !== ")") throw new Error("Parêntese ')' faltando.");
          next();
          return true;
        }
        if (t.type === "ID") {
          next();
          if (peek() && peek().type === "OP" && peek().val === "(") {
            next();
            const args = [];
            if (!peek() || peek().val !== ")") {
              while (true) {
                parseOr();
                args.push(1);
                if (peek() && peek().type === "OP" && peek().val === ",") { next(); continue; }
                break;
              }
            }
            if (!peek() || peek().val !== ")") throw new Error("Parêntese ')' faltando em " + t.val);
            next();
            if (t.val === "sorteio") {
              if (args.length !== 2) throw new Error("sorteio(min, max) exige 2 argumentos.");
              emit(OP.CALL_SORTEIO);
            } else if (t.val === "contem") {
              if (args.length !== 2) throw new Error("contem(texto, trecho) exige 2 argumentos.");
              emit(OP.CALL_CONTEM);
            } else {
              throw new Error("Função desconhecida em expressão: " + t.val);
            }
            return true;
          }
          emit(OP.LOAD_VAR); emitU16(getVarId(t.val));
          return true;
        }
        throw new Error("Token inesperado: " + t.val);
      }

      return { parseOr, hasMore: () => pos < tokens.length };
    }

    function compileExpr(expr) {
      const tokens = tokenize(expr);
      if (!tokens.length) throw new Error("Expressão vazia.");
      const p = parseTokens(tokens);
      p.parseOr();
      if (p.hasMore()) throw new Error("Trecho inesperado na expressão: " + expr);
    }

    function compileCallArgs(argsStr, expectedCount, fnName) {
      const tokens = tokenize(argsStr);
      if (expectedCount === 0) {
        if (tokens.length > 0) throw new Error(fnName + "() não aceita argumentos.");
        return;
      }
      const p = parseTokens(tokens);
      let count = 0;
      if (tokens.length > 0) {
        while (true) {
          p.parseOr();
          count++;
          // Verifica virgula restante manualmente via re-consumo
          break;
        }
      }
      // Re-parse completo por virgulas usando parser de lista
      code.length -= 0; // no-op
    }

    function compileArgList(argsStr, expectedCount, fnName) {
      const tokens = tokenize(argsStr);
      if (expectedCount === 0) {
        if (tokens.length > 0) throw new Error(fnName + "() não aceita argumentos.");
        return;
      }
      let pos = 0;
      let count = 0;
      // Divide tokens no nivel de parenteses 0 por virgula
      let depth = 0;
      let start = 0;
      const groups = [];
      for (let i = 0; i < tokens.length; i++) {
        const t = tokens[i];
        if (t.type === "OP" && t.val === "(") depth++;
        else if (t.type === "OP" && t.val === ")") depth--;
        else if (t.type === "OP" && t.val === "," && depth === 0) {
          groups.push(tokens.slice(start, i));
          start = i + 1;
        }
      }
      if (tokens.length > 0) groups.push(tokens.slice(start));
      if (groups.length !== expectedCount) {
        throw new Error(`${fnName} espera ${expectedCount} argumento(s), recebeu ${groups.length}.`);
      }
      for (const g of groups) {
        if (!g.length) throw new Error("Argumento vazio em " + fnName);
        const p = parseTokens(g);
        p.parseOr();
        if (p.hasMore()) throw new Error("Erro de sintaxe nos argumentos de " + fnName);
        count++;
      }
      void pos; void count;
    }

    for (let i = 0; i < lines.length; i++) {
      const raw = lines[i].trim();
      if (!raw || raw.startsWith("#") || raw.startsWith("//")) continue;
      const ln = i + 1;

      try {
        let m;
        if ((m = raw.match(/^SEN[ÃA]O\s+SE\s+(.+?)\s+ENT[ÃA]O$/i))) {
          const top = blockStack[blockStack.length - 1];
          if (!top || top.type !== "IF" || top.patchPos === null) {
            throw new Error("SENÃO SE sem SE correspondente.");
          }
          emit(OP.JMP);
          const endPatch = code.length;
          emitU16(0);
          top.endPatches.push(endPatch);
          patchU16(top.patchPos, code.length);
          compileExpr(m[1]);
          emit(OP.JMP_IF_FALSE);
          top.patchPos = code.length;
          emitU16(0);
        } else if (/^SEN[ÃA]O$/i.test(raw)) {
          const top = blockStack[blockStack.length - 1];
          if (!top || top.type !== "IF" || top.patchPos === null) {
            throw new Error("SENÃO sem SE correspondente.");
          }
          emit(OP.JMP);
          const endPatch = code.length;
          emitU16(0);
          top.endPatches.push(endPatch);
          patchU16(top.patchPos, code.length);
          top.patchPos = null;
        } else if ((m = raw.match(/^SE\s+(.+?)\s+ENT[ÃA]O$/i))) {
          compileExpr(m[1]);
          emit(OP.JMP_IF_FALSE);
          const patchPos = code.length;
          emitU16(0);
          blockStack.push({ type: "IF", patchPos, endPatches: [] });
        } else if ((m = raw.match(/^REPITA\s+(.+)$/i))) {
          compileExpr(m[1]);
          const loopVar = getVarId("__rep_" + ln);
          emit(OP.STORE_VAR); emitU16(loopVar);
          const startIp = code.length;
          emit(OP.LOAD_VAR); emitU16(loopVar);
          emit(OP.PUSH_NUM); emitI32(0);
          emit(OP.GT);
          emit(OP.JMP_IF_FALSE);
          const exitPatch = code.length;
          emitU16(0);
          blockStack.push({ type: "LOOP", startIp, exitPatch, loopVar });
        } else if ((m = raw.match(/^ENQUANTO\s+(.+?)(?:\s+FA[ÇC]A)?$/i))) {
          const startIp = code.length;
          compileExpr(m[1]);
          emit(OP.JMP_IF_FALSE);
          const exitPatch = code.length;
          emitU16(0);
          blockStack.push({ type: "WHILE", startIp, exitPatch });
        } else if (/^FIM$/i.test(raw)) {
          const top = blockStack.pop();
          if (!top) throw new Error("FIM sobrando.");
          if (top.type === "IF") {
            if (top.patchPos !== null) patchU16(top.patchPos, code.length);
            for (const p of top.endPatches) patchU16(p, code.length);
          } else if (top.type === "LOOP") {
            emit(OP.LOAD_VAR); emitU16(top.loopVar);
            emit(OP.PUSH_NUM); emitI32(1);
            emit(OP.SUB);
            emit(OP.STORE_VAR); emitU16(top.loopVar);
            emit(OP.JMP); emitU16(top.startIp);
            patchU16(top.exitPatch, code.length);
          } else if (top.type === "WHILE") {
            emit(OP.JMP); emitU16(top.startIp);
            patchU16(top.exitPatch, code.length);
          }
        } else if ((m = raw.match(/^ESTADO\s+([a-zA-Z_À-ÿ][\wÀ-ÿ]*)\s*=\s*(.+)$/))) {
          persistNames.add(m[1]);
          compileExpr(m[2]);
          emit(OP.INIT_ESTADO); emitU16(getVarId(m[1]));
        } else if ((m = raw.match(/^VAR\s+([a-zA-Z_À-ÿ][\wÀ-ÿ]*)\s*=\s*(.+)$/))) {
          compileExpr(m[2]);
          emit(OP.STORE_VAR); emitU16(getVarId(m[1]));
        } else if ((m = raw.match(/^([a-zA-Z_À-ÿ][\wÀ-ÿ]*)\s*\((.*)\)$/))) {
          const fn = m[1];
          const argsStr = m[2];
          if (fn === "falar") { compileArgList(argsStr, 1, fn); emit(OP.CALL_FALAR); }
          else if (fn === "rosto") { compileArgList(argsStr, 1, fn); emit(OP.CALL_ROSTO); }
          else if (fn === "log") { compileArgList(argsStr, 1, fn); emit(OP.CALL_LOG); }
          else if (fn === "opcao") { compileArgList(argsStr, 2, fn); emit(OP.CALL_OPCAO); }
          else if (fn === "ir_para") { compileArgList(argsStr, 1, fn); emit(OP.CALL_IR_PARA); }
          else if (fn === "voltar") { compileArgList(argsStr, 0, fn); emit(OP.CALL_VOLTAR); }
          else if (fn === "respirar") { compileArgList(argsStr, 0, fn); emit(OP.CALL_RESPIRAR); }
          else throw new Error("Comando desconhecido: " + fn);
        } else if ((m = raw.match(/^([a-zA-Z_À-ÿ][\wÀ-ÿ]*)\s*=\s*(.+)$/))) {
          compileExpr(m[2]);
          emit(OP.STORE_VAR); emitU16(getVarId(m[1]));
        } else {
          throw new Error("Comando desconhecido: " + raw);
        }
      } catch (e) {
        throw new Error(`Linha ${ln}: ${e.message}`);
      }
    }

    if (blockStack.length > 0) throw new Error("Bloco SE/REPITA/ENQUANTO sem FIM.");
    emit(OP.HALT);

    const strBytes = new TextEncoder().encode(strings.join("\0"));
    const header = new Uint8Array(4);
    header[0] = code.length & 0xff;
    header[1] = (code.length >>> 8) & 0xff;
    header[2] = strBytes.length & 0xff;
    header[3] = (strBytes.length >>> 8) & 0xff;

    const full = new Uint8Array(4 + code.length + strBytes.length);
    full.set(header, 0);
    full.set(code, 4);
    full.set(strBytes, 4 + code.length);

    return {
      OP,
      code: new Uint8Array(code),
      strings,
      varMap: vars,
      persistNames: Array.from(persistNames),
      packed: full
    };
  }

  global.DSLCompiler = { OP, compile };
})(window);
'''


MOTOR_EXECUTOR_JS = r'''/*
 * motor_executor.js - Motor Executor Simples (Estagio 0 -> C++ ESP32)
 * Obedece 100% o bytecode das Regras, consulta a Alma para sorteios
 * e mantem variaveis ESTADO persistentes.
 */
(function (global) {
  const MAX_GAS = 2000;

  function normText(s) {
    return String(s || "")
      .toLowerCase()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "");
  }

  function run(compiled, hooks, initialVars = {}, persistState = {}, options = {}) {
    const { OP } = global.DSLCompiler;
    const code = compiled.code;
    const strings = compiled.strings;
    const stack = [];
    const vars = {};
    const menuMode = !!options.menuMode;

    if (compiled.varMap) {
      for (const [k, v] of Object.entries(persistState || {})) {
        if (k in compiled.varMap) vars[compiled.varMap[k]] = v;
      }
      for (const [k, v] of Object.entries(initialVars || {})) {
        if (k in compiled.varMap) vars[compiled.varMap[k]] = v;
      }
    }

    let ip = 0;
    let gas = 0;

    function readU16() {
      const v = code[ip] | (code[ip + 1] << 8);
      ip += 2;
      return v;
    }

    function readI32() {
      const v = code[ip] | (code[ip + 1] << 8) | (code[ip + 2] << 16) | (code[ip + 3] << 24);
      ip += 4;
      return v;
    }

    function commitEstado() {
      if (menuMode || !compiled.persistNames || !compiled.varMap) return;
      for (const name of compiled.persistNames) {
        const id = compiled.varMap[name];
        if (id in vars) persistState[name] = vars[id];
      }
    }

    while (ip < code.length) {
      if (++gas > MAX_GAS) {
        if (!menuMode && hooks.onLog) hooks.onLog("WATCHDOG: limite de " + MAX_GAS + " instruções atingido!");
        break;
      }
      const op = code[ip++];
      switch (op) {
        case OP.HALT:
          commitEstado();
          return { gas };
        case OP.PUSH_NUM: stack.push(readI32()); break;
        case OP.PUSH_STR: stack.push(strings[readU16()] ?? ""); break;
        case OP.LOAD_VAR: stack.push(vars[readU16()] ?? 0); break;
        case OP.STORE_VAR: vars[readU16()] = stack.pop(); break;
        case OP.INIT_ESTADO: {
          const vid = readU16();
          const defVal = stack.pop();
          if (!(vid in vars)) vars[vid] = defVal;
          break;
        }
        case OP.ADD: { const b = stack.pop(), a = stack.pop(); stack.push(a + b); break; }
        case OP.SUB: { const b = stack.pop(), a = stack.pop(); stack.push(a - b); break; }
        case OP.MUL: { const b = stack.pop(), a = stack.pop(); stack.push(a * b); break; }
        case OP.DIV: { const b = stack.pop(), a = stack.pop(); stack.push(b === 0 ? 0 : Math.trunc(a / b)); break; }
        case OP.MOD: { const b = stack.pop(), a = stack.pop(); stack.push(b === 0 ? 0 : a % b); break; }
        case OP.EQ:  { const b = stack.pop(), a = stack.pop(); stack.push(a === b ? 1 : 0); break; }
        case OP.NEQ: { const b = stack.pop(), a = stack.pop(); stack.push(a !== b ? 1 : 0); break; }
        case OP.LT:  { const b = stack.pop(), a = stack.pop(); stack.push(a < b ? 1 : 0); break; }
        case OP.GT:  { const b = stack.pop(), a = stack.pop(); stack.push(a > b ? 1 : 0); break; }
        case OP.LTE: { const b = stack.pop(), a = stack.pop(); stack.push(a <= b ? 1 : 0); break; }
        case OP.GTE: { const b = stack.pop(), a = stack.pop(); stack.push(a >= b ? 1 : 0); break; }
        case OP.AND: { const b = stack.pop(), a = stack.pop(); stack.push((a && b) ? 1 : 0); break; }
        case OP.OR:  { const b = stack.pop(), a = stack.pop(); stack.push((a || b) ? 1 : 0); break; }
        case OP.NOT: { const a = stack.pop(); stack.push(!a ? 1 : 0); break; }
        case OP.JMP: ip = readU16(); break;
        case OP.JMP_IF_FALSE: { const t = readU16(); if (!stack.pop()) ip = t; break; }
        case OP.CALL_FALAR: {
          const msg = String(stack.pop());
          if (!menuMode && hooks.onFalar) hooks.onFalar(msg);
          break;
        }
        case OP.CALL_ROSTO: {
          const face = String(stack.pop());
          if (!menuMode && hooks.onRosto) hooks.onRosto(face);
          break;
        }
        case OP.CALL_LOG: {
          const msg = String(stack.pop());
          if (!menuMode && hooks.onLog) hooks.onLog(msg);
          break;
        }
        case OP.CALL_SORTEIO: {
          const max = Number(stack.pop()), min = Number(stack.pop());
          stack.push(menuMode ? min : hooks.onSorteio(min, max));
          break;
        }
        case OP.CALL_OPCAO: {
          const label = String(stack.pop());
          const id = String(stack.pop());
          if (hooks.onOpcao) hooks.onOpcao(id, label);
          break;
        }
        case OP.CALL_IR_PARA: {
          const targetTela = String(stack.pop());
          if (!menuMode && hooks.onIrPara) {
            hooks.onIrPara(targetTela);
            if (compiled.varMap && "tela" in compiled.varMap) {
              vars[compiled.varMap["tela"]] = targetTela;
            }
          }
          break;
        }
        case OP.CALL_VOLTAR: {
          if (!menuMode && hooks.onVoltar) {
            const newTela = hooks.onVoltar();
            if (compiled.varMap && "tela" in compiled.varMap && newTela !== undefined) {
              vars[compiled.varMap["tela"]] = newTela;
            }
          }
          break;
        }
        case OP.CALL_RESPIRAR: {
          if (!menuMode && hooks.onRespirar) hooks.onRespirar();
          break;
        }
        case OP.CALL_CONTEM: {
          const needle = normText(stack.pop());
          const hay = normText(stack.pop());
          stack.push(needle && hay.includes(needle) ? 1 : 0);
          break;
        }
        default:
          if (hooks.onLog) hooks.onLog("Opcode inválido: " + op);
          return { gas };
      }
    }
    commitEstado();
    return { gas };
  }

  global.MotorExecutor = { run, MAX_GAS };
})(window);
'''


ESP32_VISUALIZER_JS = r'''/*
 * esp32_visualizer.js - Medidor em tempo real de Regras + Log comprimidos vs ESP32
 */
(function (global) {
  const RAM_TARGET_BYTES = 32 * 1024;
  const FLASH_FREE_BYTES = 1500 * 1024;

  function update(dslText, packedBytecode, logArray) {
    const rawBytes = new TextEncoder().encode(dslText).length;
    const bcBytes = packedBytecode ? packedBytecode.length : 0;
    const compRules = packedBytecode ? global.Heatshrink.compress(packedBytecode) : new Uint8Array(0);
    const logBytes = new Uint8Array(logArray.length * 8);
    const compLog = global.Heatshrink.compress(logBytes);

    const totalRamUsed = compRules.length + compLog.length + 2048;
    const totalFlashUsed = compRules.length + compLog.length + 48;

    const ramPct = Math.min(100, (totalRamUsed / RAM_TARGET_BYTES) * 100);
    const flashPct = Math.min(100, (totalFlashUsed / FLASH_FREE_BYTES) * 100);

    document.getElementById("mRawRules").textContent = rawBytes + " B";
    document.getElementById("mBytecode").textContent = bcBytes + " B";
    document.getElementById("mCompRules").textContent = compRules.length + " B";
    document.getElementById("mCompLog").textContent = compLog.length + " B";

    document.getElementById("ramPct").textContent = ramPct.toFixed(1) + "%";
    document.getElementById("flashPct").textContent = flashPct.toFixed(2) + "%";

    const ramBar = document.getElementById("ramBar");
    const flashBar = document.getElementById("flashBar");
    ramBar.style.width = ramPct + "%";
    flashBar.style.width = Math.max(1, flashPct) + "%";
    ramBar.style.background = ramPct > 85 ? "var(--danger)" : ramPct > 60 ? "var(--warn)" : "var(--ok)";

    const verdict = document.getElementById("espVerdict");
    if (ramPct > 90) {
      verdict.textContent = "ATENÇÃO: perto do limite de RAM segura do ESP32!";
      verdict.style.color = "var(--danger)";
    } else {
      verdict.textContent = "Cabe com folga no ESP32 (" + totalFlashUsed + " B comprimidos).";
      verdict.style.color = "var(--ok)";
    }

    return { compRules, compLog };
  }

  global.ESP32Visualizer = { update };
})(window);
'''


GITHUB_JUMP_JS = r'''/*
 * github_jump.js - Pulo Indivisivel (Gist Privado ou Repositorio Privado)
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
      try { const cur = await ghFetch(url, cfg.token); sha = cur.sha; } catch {}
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
'''


APP_JS = r'''/*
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
'''


MANIFEST_JSON = r'''{
  "name": "Pet-Relógio Evolutivo",
  "short_name": "PetRelogio",
  "start_url": "./index.html",
  "display": "standalone",
  "background_color": "#080b12",
  "theme_color": "#0b0f17",
  "icons": []
}
'''


SW_JS = r'''const CACHE = "pet-relogio-e0-v3";
const ASSETS = [
  "./",
  "./index.html",
  "./manifest.json",
  "./css/style.css",
  "./js/heatshrink.js",
  "./js/storage.js",
  "./js/dsl_compiler.js",
  "./js/motor_executor.js",
  "./js/esp32_visualizer.js",
  "./js/github_jump.js",
  "./js/app.js",
  "./wasm/alma_core.wasm"
];

self.addEventListener("install", (e) => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  if (e.request.url.includes("api.github.com")) return;
  // Network-first: atualiza o site sem apagar a Alma do localStorage
  e.respondWith(
    fetch(e.request)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
        return res;
      })
      .catch(() => caches.match(e.request))
  );
});
'''


WORKFLOW_YML = r'''name: Validar Alma WASM (Estagio 0)
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install ziglang wasmtime python-dotenv
      - run: python arquivo.py
'''


TEST_STAGE0_PY = r'''import json
import unittest
from pathlib import Path
import wasmtime

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
WASM_PATH = DOCS / "wasm" / "alma_core.wasm"


class TestStage0(unittest.TestCase):
    def setUp(self):
        self.engine = wasmtime.Engine()
        self.module = wasmtime.Module.from_file(self.engine, str(WASM_PATH))
        self.store = wasmtime.Store(self.engine)
        self.instance = wasmtime.Instance(self.store, self.module, [])
        self.exp = self.instance.exports(self.store)

    def test_no_get_seed_exported(self):
        names = [e.name for e in self.module.exports]
        self.assertNotIn("get_seed", names)
        self.assertNotIn("alma_get_seed", names)

    def test_birth_and_irreversible_rolls(self):
        self.assertEqual(self.exp["alma_is_born"](self.store), 0)
        ok = self.exp["alma_init_birth"](self.store, 11, 22, 33, 44, 55, 66, 77, 88, 1700000000)
        self.assertEqual(ok, 1)
        self.assertEqual(self.exp["alma_is_born"](self.store), 1)
        self.assertEqual(self.exp["alma_init_birth"](self.store, 1, 2, 3, 4, 5, 6, 7, 8, 1700000001), 0)

        rolls = [self.exp["alma_roll_u32"](self.store) for _ in range(10)]
        self.assertEqual(len(set(rolls)), 10)

        for _ in range(20):
            r = self.exp["alma_roll_range"](self.store, 1, 6)
            self.assertGreaterEqual(r, 1)
            self.assertLessEqual(r, 6)

    def test_soul_export_import_and_crc32(self):
        self.exp["alma_init_birth"](self.store, 9, 8, 7, 6, 5, 4, 3, 2, 1700000000)
        ptr = self.exp["alma_get_scratch_ptr"](self.store)
        size = self.exp["alma_export_soul"](self.store, ptr)
        self.assertEqual(size, 48)

        mem = self.exp["memory"]
        soul_bytes = bytes(mem.read(self.store, ptr, ptr + 48))
        self.assertEqual(soul_bytes[:4], b"ALMA")
        self.assertEqual(self.exp["alma_import_soul"](self.store, ptr), 1)

        corrupted = bytearray(soul_bytes)
        corrupted[20] ^= 0xFF
        mem.write(self.store, bytes(corrupted), ptr)
        self.assertEqual(self.exp["alma_import_soul"](self.store, ptr), 0)

    def test_six_buttons_dynamic_rules_and_assets_exist(self):
        html = (DOCS / "index.html").read_text(encoding="utf-8")
        for el_id in ["btnLeft", "btnOk", "btnRight", "btnBack", "btnStar", "btnPower", "freeTextInput", "quickOptions"]:
            self.assertIn(el_id, html)

        dsl_js = (DOCS / "js" / "dsl_compiler.js").read_text(encoding="utf-8")
        for feat in ["CALL_OPCAO", "CALL_IR_PARA", "CALL_VOLTAR", "CALL_CONTEM", "INIT_ESTADO"]:
            self.assertIn(feat, dsl_js)

        app_js = (DOCS / "js" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("MENU_ITEMS", app_js)

        required = [
            DOCS / "index.html",
            DOCS / "manifest.json",
            DOCS / "sw.js",
            DOCS / "css" / "style.css",
            DOCS / "js" / "heatshrink.js",
            DOCS / "js" / "storage.js",
            DOCS / "js" / "dsl_compiler.js",
            DOCS / "js" / "motor_executor.js",
            DOCS / "js" / "esp32_visualizer.js",
            DOCS / "js" / "github_jump.js",
            DOCS / "js" / "app.js",
            WASM_PATH,
        ]
        for p in required:
            self.assertTrue(p.exists(), f"Faltando: {p}")
        manifest = json.loads((DOCS / "manifest.json").read_text(encoding="utf-8"))
        self.assertIn("name", manifest)


if __name__ == "__main__":
    unittest.main()
'''


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.lstrip("\n"), encoding="utf-8")


def compile_wasm() -> None:
    WASM_DIR.mkdir(parents=True, exist_ok=True)
    c_file = SRC_DIR / "alma_core.c"
    wasm_file = WASM_DIR / "alma_core.wasm"
    cmd = [
        sys.executable, "-m", "ziglang", "cc",
        "--target=wasm32-freestanding",
        "-nostdlib", "-Oz",
        "-Wl,--no-entry",
        "-Wl,--export=alma_init_birth",
        "-Wl,--export=alma_is_born",
        "-Wl,--export=alma_get_gen_id",
        "-Wl,--export=alma_set_gen_id",
        "-Wl,--export=alma_roll_u32",
        "-Wl,--export=alma_roll_range",
        "-Wl,--export=alma_crc32",
        "-Wl,--export=alma_export_soul",
        "-Wl,--export=alma_import_soul",
        "-Wl,--export=alma_get_scratch_ptr",
        "-o", str(wasm_file),
        str(c_file),
    ]
    subprocess.run(cmd, check=True)
    print(f"[OK] Compilado: {wasm_file} ({wasm_file.stat().st_size} bytes)")


def main() -> int:
    print("=== Atualizando Estágio 0 v3 (Escolhas Infinitas nas Regras) ===")

    # PROTEÇÃO ABSOLUTA DA ALMA: nunca sobrescreve alma_core.c nem recompila alma_core.wasm se já existirem
    c_path = SRC_DIR / "alma_core.c"
    wasm_path = WASM_DIR / "alma_core.wasm"
    if c_path.exists():
        print(f"[PROTEGIDO] Alma em C mantida 100% intacta: {c_path}")
    else:
        write_file(c_path, ALMA_CORE_C)

    if wasm_path.exists():
        print(f"[PROTEGIDO] Alma WASM mantida 100% intacta: {wasm_path}")
    else:
        compile_wasm()

    # Atualiza todo o resto (Interface, Compilador DSL, Motor, Storage, Testes)
    write_file(DOCS_DIR / "index.html", INDEX_HTML)
    write_file(CSS_DIR / "style.css", STYLE_CSS)
    write_file(JS_DIR / "heatshrink.js", HEATSHRINK_JS)
    write_file(JS_DIR / "storage.js", STORAGE_JS)
    write_file(JS_DIR / "dsl_compiler.js", DSL_COMPILER_JS)
    write_file(JS_DIR / "motor_executor.js", MOTOR_EXECUTOR_JS)
    write_file(JS_DIR / "esp32_visualizer.js", ESP32_VISUALIZER_JS)
    write_file(JS_DIR / "github_jump.js", GITHUB_JUMP_JS)
    write_file(JS_DIR / "app.js", APP_JS)
    write_file(DOCS_DIR / "manifest.json", MANIFEST_JSON)
    write_file(DOCS_DIR / "sw.js", SW_JS)
    write_file(WORKFLOWS_DIR / "sonho_leve.yml", WORKFLOW_YML)
    write_file(TESTS_DIR / "test_stage0.py", TEST_STAGE0_PY)

    print("\n=== Rodando Testes Automatizados ===")
    loader = unittest.TestLoader()
    suite = loader.discover(str(TESTS_DIR), pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        return 1

    print("\n=== Atualizado com sucesso! Alma do bichinho 100% preservada! ===")
    print('Suba pro GitHub Pages: git add . && git commit -m "Estagio 0 v3 - escolhas infinitas" && git push')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())