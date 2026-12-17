/*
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
