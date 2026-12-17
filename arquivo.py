#!/usr/bin/env python3
"""
Fábrica e Validador do Estágio 0 - Projeto Pet-Relógio Evolutivo
Gera:
  - src/alma_core.c (Alma em C puro, freestanding, portável para ESP32)
  - docs/ (Site estático + PWA para GitHub Pages: FullHD 16:9 e Galaxy A36)
  - docs/wasm/alma_core.wasm (compilado via ziglang)
  - tests/test_stage0.py (testes automatizados via wasmtime)
  - .github/workflows/sonho_leve.yml (CI opcional)
"""

from __future__ import annotations

import os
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

/* Mistura unidirecional irreversivel da seed interna */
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

/* Nascimento Unico: so aceita se ainda nao nasceu */
uint32_t alma_init_birth(
    uint32_t s0, uint32_t s1, uint32_t s2, uint32_t s3,
    uint32_t s4, uint32_t s5, uint32_t s6, uint32_t s7,
    uint32_t timestamp_s
) {
    if (g_born) {
        return 0; /* Protecao contra reset/clone */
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

/*
 * Exporta alma.soul (48 bytes) para o buffer indicado:
 * [0..3]   Magic "ALMA"
 * [4..7]   gen_id
 * [8..11]  counter
 * [12..43] 8x uint32_t estado
 * [44..47] CRC32 dos bytes 0..43
 */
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
      <span id="offlineBadge">Offline Ready</span>
    </div>
  </header>

  <main class="dashboard">
    <!-- ABA 1: PET / RELÓGIO -->
    <section class="panel active" data-tab="pet">
      <div class="card watch-card">
        <div class="watch-bezel">
          <div class="watch-screen" id="watchScreen">
            <div class="watch-header">
              <span id="watchClock">00:00</span>
              <span id="watchState">OK</span>
            </div>
            <pre class="pet-face" id="petFace">( • ‿ • )</pre>
            <div class="pet-speech" id="petSpeech">Modo Dummy ativo. Teste tudo antes do Nascimento Único!</div>
          </div>
          <div class="watch-buttons">
            <button class="hw-btn" id="btnA" title="Botão A (Interagir)">A · Interagir</button>
            <button class="hw-btn" id="btnB" title="Botão B (Ciclo)">B · Ciclo</button>
            <button class="hw-btn" id="btnC" title="Botão C (Descansar)">C · Descanso</button>
          </div>
        </div>
      </div>

      <div class="card soul-card">
        <h3>Identidade &amp; Alma (C / WASM)</h3>
        <p class="muted" id="soulInfo">Rodando no modo Boneco Dummy (sem alma fixa).</p>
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
          <h3>Regras (DSL → Bytecode)</h3>
          <div class="btn-row">
            <button class="btn secondary" id="btnCompileRun">Compilar &amp; Rodar</button>
            <button class="btn primary" id="btnCopyPrompt">Copiar p/ IA</button>
          </div>
        </div>
        <textarea id="dslEditor" spellcheck="false"></textarea>
        <div class="compile-status" id="compileStatus">Pronto.</div>
      </div>

      <div class="card">
        <div class="card-head">
          <h3>Console do Motor &amp; Log</h3>
          <button class="btn ghost" id="btnClearLog">Limpar Log</button>
        </div>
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

    <!-- ABA 4: PULO GITHUB -->
    <section class="panel" data-tab="jump">
      <div class="card">
        <h3>Pulo Indivisível via GitHub</h3>
        <p class="muted">O token fica salvo apenas localmente no navegador deste aparelho.</p>

        <label class="field">
          <span>Modo da Doca</span>
          <select id="dockMode">
            <option value="gist">GitHub Gist Privado (Mais simples)</option>
            <option value="repo">Repositório Privado (Dispara Actions)</option>
          </select>
        </label>

        <label class="field">
          <span>GitHub Token (PAT)</span>
          <input type="password" id="ghToken" placeholder="ghp_... ou github_pat_..." />
        </label>

        <div id="gistFields">
          <label class="field">
            <span>Gist ID (vazio = cria novo ao Soltar)</span>
            <input type="text" id="ghGistId" placeholder="ex: a1b2c3d4e5f6..." />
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
          <button class="btn danger" id="btnDropDock">1. Soltar na Doca (Esvaziar Aqui)</button>
          <button class="btn primary" id="btnPullDock">2. Puxar da Doca</button>
        </div>

        <div class="mini-out" id="jumpStatus">Doca pronta.</div>
      </div>
    </section>
  </main>

  <!-- Navegação inferior para Galaxy A36 / Mobile -->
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
  grid-template-columns: 360px 1fr 380px;
  gap: 14px;
  padding: 14px;
  max-width: 1920px;
  width: 100%;
  margin: 0 auto;
}
.panel { display: flex; flex-direction: column; gap: 14px; }
.panel[data-tab="esp32"] { grid-column: 3; }
.panel[data-tab="jump"] { grid-column: 3; }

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
.muted { font-size: 12px; color: var(--muted); line-height: 1.4; }

/* Relógio */
.watch-bezel {
  background: #05070c;
  border: 2px solid #273244;
  border-radius: 18px;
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
  min-height: 150px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.watch-header { display: flex; justify-content: space-between; font-size: 12px; color: #6ee7b7; font-family: monospace; }
.pet-face {
  font-family: monospace;
  font-size: 28px;
  text-align: center;
  color: #a7f3d0;
  margin: 10px 0;
}
.pet-speech { font-size: 13px; color: #d1fae5; text-align: center; min-height: 36px; }
.watch-buttons { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.hw-btn {
  background: #1f2937; color: var(--text); border: 1px solid #374151;
  border-radius: 8px; padding: 10px 6px; font-size: 12px; cursor: pointer;
  min-height: 44px;
}
.hw-btn:active { transform: scale(0.97); }

/* Editor & Log */
textarea#dslEditor {
  width: 100%;
  min-height: 260px;
  background: #070a10;
  color: #93c5fd;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 13px;
  line-height: 1.45;
  resize: vertical;
}
.compile-status { font-size: 12px; color: var(--ok); }
.compile-status.err { color: var(--danger); }
.log-box {
  background: #070a10;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px;
  height: 190px;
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
}
.btn.primary { background: var(--accent); color: #041019; }
.btn.secondary { background: #1e293b; color: var(--text); border: 1px solid #334155; }
.btn.danger { background: var(--danger); color: #fff; }
.btn.ghost { background: transparent; color: var(--muted); border: 1px solid var(--border); }
.mini-out {
  background: #070a10; border: 1px solid var(--border); border-radius: 8px;
  padding: 8px 10px; font-size: 12px; font-family: monospace; color: var(--muted);
}

.field { display: flex; flex-direction: column; gap: 4px; font-size: 12px; color: var(--muted); }
.field input, .field select {
  background: #070a10; color: var(--text); border: 1px solid var(--border);
  border-radius: 8px; padding: 10px; font-size: 13px; min-height: 42px;
}
.hidden { display: none; }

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
    constructor() {
      this.bytes = [];
      this.cur = 0;
      this.bits = 0;
    }
    writeBits(val, count) {
      for (let i = count - 1; i >= 0; i--) {
        this.cur = (this.cur << 1) | ((val >>> i) & 1);
        this.bits++;
        if (this.bits === 8) {
          this.bytes.push(this.cur);
          this.cur = 0;
          this.bits = 0;
        }
      }
    }
    finish() {
      if (this.bits > 0) {
        this.cur <<= (8 - this.bits);
        this.bytes.push(this.cur);
      }
      return new Uint8Array(this.bytes);
    }
  }

  class BitReader {
    constructor(u8) {
      this.u8 = u8;
      this.byteIdx = 0;
      this.bitIdx = 0;
    }
    readBits(count) {
      let val = 0;
      for (let i = 0; i < count; i++) {
        if (this.byteIdx >= this.u8.length) return -1;
        const b = (this.u8[this.byteIdx] >>> (7 - this.bitIdx)) & 1;
        val = (val << 1) | b;
        this.bitIdx++;
        if (this.bitIdx === 8) {
          this.bitIdx = 0;
          this.byteIdx++;
        }
      }
      return val;
    }
  }

  function compress(input) {
    const data = input instanceof Uint8Array ? input : new TextEncoder().encode(String(input));
    const bw = new BitWriter();
    // Cabecalho de tamanho original (2 bytes LE)
    bw.writeBits(data.length & 0xff, 8);
    bw.writeBits((data.length >>> 8) & 0xff, 8);

    let i = 0;
    while (i < data.length) {
      let bestLen = 0;
      let bestDist = 0;
      const start = Math.max(0, i - WINDOW_SIZE);
      for (let j = start; j < i; j++) {
        let len = 0;
        while (len < MAX_MATCH && i + len < data.length && data[j + len] === data[i + len]) {
          len++;
        }
        if (len >= MIN_MATCH && len > bestLen) {
          bestLen = len;
          bestDist = i - j;
        }
      }
      if (bestLen >= MIN_MATCH) {
        bw.writeBits(0, 1); // backreference
        bw.writeBits(bestDist - 1, 8);
        bw.writeBits(bestLen - MIN_MATCH, 4);
        i += bestLen;
      } else {
        bw.writeBits(1, 1); // literal
        bw.writeBits(data[i], 8);
        i += 1;
      }
    }
    return bw.finish();
  }

  function decompress(u8) {
    if (!u8 || u8.length < 2) return new Uint8Array(0);
    const br = new BitReader(u8);
    const lo = br.readBits(8);
    const hi = br.readBits(8);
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
        for (let k = 0; k < len; k++) {
          out.push(out[out.length - dist]);
        }
      }
    }
    return new Uint8Array(out);
  }

  global.Heatshrink = { compress, decompress };
})(window);
'''


STORAGE_JS = r'''/*
 * storage.js - Persistencia Offline-First (localStorage + IndexedDB)
 */
(function (global) {
  const KEYS = {
    SOUL_B64: "pet_alma_soul_b64",
    DSL: "pet_regras_dsl",
    LOG_EVENTS: "pet_log_events",
    EMPTY_BODY: "pet_corpo_vazio",
    GH_CFG: "pet_gh_cfg"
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

  function saveSoulBytes(u8) {
    localStorage.setItem(KEYS.SOUL_B64, toB64(u8));
  }

  function loadSoulBytes() {
    const b64 = localStorage.getItem(KEYS.SOUL_B64);
    return b64 ? fromB64(b64) : null;
  }

  function saveDSL(text) {
    localStorage.setItem(KEYS.DSL, text);
  }

  function loadDSL(fallback) {
    return localStorage.getItem(KEYS.DSL) || fallback;
  }

  function saveLogs(arr) {
    localStorage.setItem(KEYS.LOG_EVENTS, JSON.stringify(arr.slice(-120)));
  }

  function loadLogs() {
    try {
      return JSON.parse(localStorage.getItem(KEYS.LOG_EVENTS) || "[]");
    } catch {
      return [];
    }
  }

  function setEmptyBody(flag) {
    localStorage.setItem(KEYS.EMPTY_BODY, flag ? "1" : "0");
  }

  function isEmptyBody() {
    return localStorage.getItem(KEYS.EMPTY_BODY) === "1";
  }

  function wipeLocalPet() {
    localStorage.removeItem(KEYS.SOUL_B64);
    localStorage.removeItem(KEYS.DSL);
    localStorage.removeItem(KEYS.LOG_EVENTS);
    setEmptyBody(true);
  }

  function saveGitHubCfg(cfg) {
    localStorage.setItem(KEYS.GH_CFG, JSON.stringify(cfg));
  }

  function loadGitHubCfg() {
    try {
      return JSON.parse(localStorage.getItem(KEYS.GH_CFG) || "{}");
    } catch {
      return {};
    }
  }

  global.PetStorage = {
    toB64, fromB64,
    saveSoulBytes, loadSoulBytes,
    saveDSL, loadDSL,
    saveLogs, loadLogs,
    setEmptyBody, isEmptyBody, wipeLocalPet,
    saveGitHubCfg, loadGitHubCfg
  };
})(window);
'''


DSL_COMPILER_JS = r'''/*
 * dsl_compiler.js - Compilador da Linguagem de Regras -> Bytecode Micro-VM
 * Suporta: VAR, SE ... ENTAO / SENAO / FIM, REPITA N / FIM, falar(), rosto(), log(), sorteio()
 */
(function (global) {
  const OP = {
    HALT: 0x00,
    PUSH_NUM: 0x01,
    PUSH_STR: 0x02,
    LOAD_VAR: 0x03,
    STORE_VAR: 0x04,
    ADD: 0x05,
    SUB: 0x06,
    EQ: 0x07,
    LT: 0x08,
    GT: 0x09,
    JMP: 0x0A,
    JMP_IF_FALSE: 0x0B,
    CALL_FALAR: 0x0C,
    CALL_ROSTO: 0x0D,
    CALL_LOG: 0x0E,
    CALL_SORTEIO: 0x0F
  };

  function compile(source) {
    const lines = source.split(/\r?\n/);
    const strings = [];
    const vars = {};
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
    function emit(op, ...args) {
      code.push(op, ...args);
    }
    function emitU16(val) {
      code.push(val & 0xff, (val >>> 8) & 0xff);
    }

    function compileExpr(expr) {
      expr = expr.trim();
      if (/^".*"$/.test(expr)) {
        emit(OP.PUSH_STR, addStr(expr.slice(1, -1)));
        return;
      }
      const sortMatch = expr.match(/^sorteio\(\s*(\d+)\s*,\s*(\d+)\s*\)$/);
      if (sortMatch) {
        emit(OP.PUSH_NUM); emitU16(parseInt(sortMatch[1], 10));
        emit(OP.PUSH_NUM); emitU16(parseInt(sortMatch[2], 10));
        emit(OP.CALL_SORTEIO);
        return;
      }
      const binMatch = expr.match(/^(.+?)\s*(==|<|>|\+|-)\s*(.+)$/);
      if (binMatch) {
        compileExpr(binMatch[1]);
        compileExpr(binMatch[3]);
        const opMap = { "==": OP.EQ, "<": OP.LT, ">": OP.GT, "+": OP.ADD, "-": OP.SUB };
        emit(opMap[binMatch[2]]);
        return;
      }
      if (/^\d+$/.test(expr)) {
        emit(OP.PUSH_NUM); emitU16(parseInt(expr, 10));
        return;
      }
      if (/^[a-zA-Z_]\w*$/.test(expr)) {
        emit(OP.LOAD_VAR, getVarId(expr));
        return;
      }
      throw new Error("Expressão inválida: " + expr);
    }

    for (let i = 0; i < lines.length; i++) {
      const raw = lines[i].trim();
      if (!raw || raw.startsWith("#") || raw.startsWith("//")) continue;

      let m;
      if ((m = raw.match(/^VAR\s+([a-zA-Z_]\w*)\s*=\s*(.+)$/))) {
        compileExpr(m[2]);
        emit(OP.STORE_VAR, getVarId(m[1]));
      } else if ((m = raw.match(/^([a-zA-Z_]\w*)\s*=\s*(.+)$/))) {
        compileExpr(m[2]);
        emit(OP.STORE_VAR, getVarId(m[1]));
      } else if ((m = raw.match(/^SE\s+(.+?)\s+ENT[ÃA]O$/i))) {
        compileExpr(m[1]);
        emit(OP.JMP_IF_FALSE);
        const patchPos = code.length;
        emitU16(0);
        blockStack.push({ type: "IF", patchPos });
      } else if (/^SEN[ÃA]O$/i.test(raw)) {
        const top = blockStack[blockStack.length - 1];
        if (!top || top.type !== "IF") throw new Error("SENÃO sem SE na linha " + (i + 1));
        emit(OP.JMP);
        const elseEndPatch = code.length;
        emitU16(0);
        const target = code.length;
        code[top.patchPos] = target & 0xff;
        code[top.patchPos + 1] = (target >>> 8) & 0xff;
        top.patchPos = elseEndPatch;
      } else if ((m = raw.match(/^REPITA\s+(\d+)$/i))) {
        const count = parseInt(m[1], 10);
        const loopVar = getVarId("__rep_" + i);
        emit(OP.PUSH_NUM); emitU16(count);
        emit(OP.STORE_VAR, loopVar);
        const startIp = code.length;
        emit(OP.LOAD_VAR, loopVar);
        emit(OP.PUSH_NUM); emitU16(0);
        emit(OP.GT);
        emit(OP.JMP_IF_FALSE);
        const exitPatch = code.length;
        emitU16(0);
        blockStack.push({ type: "LOOP", startIp, exitPatch, loopVar });
      } else if (/^FIM$/i.test(raw)) {
        const top = blockStack.pop();
        if (!top) throw new Error("FIM sobrando na linha " + (i + 1));
        if (top.type === "IF") {
          const target = code.length;
          code[top.patchPos] = target & 0xff;
          code[top.patchPos + 1] = (target >>> 8) & 0xff;
        } else if (top.type === "LOOP") {
          emit(OP.LOAD_VAR, top.loopVar);
          emit(OP.PUSH_NUM); emitU16(1);
          emit(OP.SUB);
          emit(OP.STORE_VAR, top.loopVar);
          emit(OP.JMP); emitU16(top.startIp);
          const target = code.length;
          code[top.exitPatch] = target & 0xff;
          code[top.exitPatch + 1] = (target >>> 8) & 0xff;
        }
      } else if ((m = raw.match(/^falar\((.+)\)$/))) {
        compileExpr(m[1]);
        emit(OP.CALL_FALAR);
      } else if ((m = raw.match(/^rosto\((.+)\)$/))) {
        compileExpr(m[1]);
        emit(OP.CALL_ROSTO);
      } else if ((m = raw.match(/^log\((.+)\)$/))) {
        compileExpr(m[1]);
        emit(OP.CALL_LOG);
      } else {
        throw new Error("Comando desconhecido na linha " + (i + 1) + ": " + raw);
      }
    }
    if (blockStack.length > 0) throw new Error("Bloco SE/REPITA sem FIM.");
    emit(OP.HALT);

    // Empacota bytecode + tabela de strings em Uint8Array unico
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
    return { OP, code: new Uint8Array(code), strings, packed: full };
  }

  global.DSLCompiler = { OP, compile };
})(window);
'''


MOTOR_EXECUTOR_JS = r'''/*
 * motor_executor.js - Motor Executor Simples (Estagio 0 -> C++ ESP32)
 * Zero inteligencia propria: apenas obedece o bytecode e consulta a Alma.
 */
(function (global) {
  const MAX_GAS = 500; // Trava anti-loop (Watchdog)

  function run(compiled, hooks) {
    const { OP } = global.DSLCompiler;
    const code = compiled.code;
    const strings = compiled.strings;
    const stack = [];
    const vars = {};
    let ip = 0;
    let gas = 0;

    function readU16() {
      const v = code[ip] | (code[ip + 1] << 8);
      ip += 2;
      return v;
    }

    while (ip < code.length) {
      if (++gas > MAX_GAS) {
        hooks.onLog("WATCHDOG: limite de 500 instruções atingido!");
        break;
      }
      const op = code[ip++];
      switch (op) {
        case OP.HALT:
          return { gas };
        case OP.PUSH_NUM:
          stack.push(readU16());
          break;
        case OP.PUSH_STR:
          stack.push(strings[code[ip++]] || "");
          break;
        case OP.LOAD_VAR:
          stack.push(vars[code[ip++]] ?? 0);
          break;
        case OP.STORE_VAR:
          vars[code[ip++]] = stack.pop();
          break;
        case OP.ADD: {
          const b = stack.pop(), a = stack.pop();
          stack.push(a + b);
          break;
        }
        case OP.SUB: {
          const b = stack.pop(), a = stack.pop();
          stack.push(a - b);
          break;
        }
        case OP.EQ: {
          const b = stack.pop(), a = stack.pop();
          stack.push(a === b ? 1 : 0);
          break;
        }
        case OP.LT: {
          const b = stack.pop(), a = stack.pop();
          stack.push(a < b ? 1 : 0);
          break;
        }
        case OP.GT: {
          const b = stack.pop(), a = stack.pop();
          stack.push(a > b ? 1 : 0);
          break;
        }
        case OP.JMP:
          ip = readU16();
          break;
        case OP.JMP_IF_FALSE: {
          const target = readU16();
          if (!stack.pop()) ip = target;
          break;
        }
        case OP.CALL_FALAR:
          hooks.onFalar(String(stack.pop()));
          break;
        case OP.CALL_ROSTO:
          hooks.onRosto(String(stack.pop()));
          break;
        case OP.CALL_LOG:
          hooks.onLog(String(stack.pop()));
          break;
        case OP.CALL_SORTEIO: {
          const max = stack.pop(), min = stack.pop();
          stack.push(hooks.onSorteio(min, max));
          break;
        }
        default:
          hooks.onLog("Opcode inválido: " + op);
          return { gas };
      }
    }
    return { gas };
  }

  global.MotorExecutor = { run, MAX_GAS };
})(window);
'''


ESP32_VISUALIZER_JS = r'''/*
 * esp32_visualizer.js - Medidor em tempo real de Regras + Log comprimidos vs ESP32
 */
(function (global) {
  const RAM_TARGET_BYTES = 32 * 1024;       // 32 KB alvo seguro para Micro-VM + buffers
  const FLASH_FREE_BYTES = 1500 * 1024;     // 1.5 MB livre tipico no ESP32 4MB

  function update(dslText, packedBytecode, logArray) {
    const rawBytes = new TextEncoder().encode(dslText).length;
    const bcBytes = packedBytecode ? packedBytecode.length : 0;
    const compRules = packedBytecode ? global.Heatshrink.compress(packedBytecode) : new Uint8Array(0);
    const logBytes = new Uint8Array(logArray.length * 8); // 8 bytes por evento compacto
    const compLog = global.Heatshrink.compress(logBytes);

    const totalRamUsed = compRules.length + compLog.length + 2048; // +2KB overhead Micro-VM
    const totalFlashUsed = compRules.length + compLog.length + 48; // +48B alma.soul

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
'''


APP_JS = r'''/*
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


SW_JS = r'''const CACHE = "pet-relogio-e0-v1";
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
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)));
});

self.addEventListener("fetch", (e) => {
  if (e.request.url.includes("api.github.com")) return;
  e.respondWith(caches.match(e.request).then((r) => r || fetch(e.request)));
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
        # Nao permite segundo nascimento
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

        # Importa valido
        self.assertEqual(self.exp["alma_import_soul"](self.store, ptr), 1)

        # Corrompe 1 byte -> deve falhar no CRC32
        corrupted = bytearray(soul_bytes)
        corrupted[20] ^= 0xFF
        mem.write(self.store, bytes(corrupted), ptr)
        self.assertEqual(self.exp["alma_import_soul"](self.store, ptr), 0)

    def test_docs_assets_exist(self):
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
    print("=== Gerando Estágio 0 (docs/ para GitHub Pages) ===")
    write_file(SRC_DIR / "alma_core.c", ALMA_CORE_C)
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

    compile_wasm()

    print("\n=== Rodando Testes Automatizados ===")
    loader = unittest.TestLoader()
    suite = loader.discover(str(TESTS_DIR), pattern="test_*.py")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        return 1

    print("\n=== Tudo pronto e validado! ===")
    print("1. Para testar localmente agora: python -m http.server 8000 -d docs")
    print("2. Para publicar no GitHub Pages: git add . && git commit -m \"Estagio 0\" && git push")
    print("3. No GitHub: Settings -> Pages -> Branch: main | Folder: /docs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
    