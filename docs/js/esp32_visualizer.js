/*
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
