/*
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
