/*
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
