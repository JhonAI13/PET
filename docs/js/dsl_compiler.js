/*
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
