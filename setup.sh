#!/usr/bin/env bash
set -e

# 1. Usa a pasta atual se ja for um repo Git/projeto, senao cria pet-relogio
if [ -d ".git" ] || [ -f "arquivo.py" ] || [ "$(basename "$PWD")" = "pet-relogio" ]; then
  echo "Usando pasta atual: $PWD"
else
  mkdir -p pet-relogio
  cd pet-relogio
  echo "Pasta criada: $PWD"
fi

# 2. Localiza Python 3.8+ (ignora atalho vazio da Microsoft Store no Windows)
PY_ARGS=()
if command -v python3 >/dev/null 2>&1 && python3 -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >/dev/null 2>&1; then
  PY_ARGS=(python3)
elif command -v python >/dev/null 2>&1 && python -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >/dev/null 2>&1; then
  PY_ARGS=(python)
elif command -v py >/dev/null 2>&1 && py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >/dev/null 2>&1; then
  PY_ARGS=(py -3)
else
  echo "ERRO: Python 3.8+ nao encontrado no PATH."
  exit 1
fi

# 3. Cria .venv e arquivo.py vazio
if [ ! -d ".venv" ]; then
  echo "Criando ambiente virtual .venv..."
  "${PY_ARGS[@]}" -m venv .venv
fi

if [ -f ".venv/bin/python" ]; then
  VENV_PY=".venv/bin/python"
elif [ -f ".venv/Scripts/python.exe" ]; then
  VENV_PY=".venv/Scripts/python.exe"
else
  echo "ERRO: Executavel Python dentro de .venv nao encontrado."
  exit 1
fi

[ -f "arquivo.py" ] || touch arquivo.py

# 4. Instala as bibliotecas necessarias
echo "Instalando ziglang, wasmtime e python-dotenv..."
"$VENV_PY" -m pip install --quiet --upgrade pip
"$VENV_PY" -m pip install ziglang wasmtime python-dotenv

# 5. Coleta dados do ambiente e faz teste real C -> WASM -> Wasmtime
echo ""
echo "================ COPIE E COLE ISSO PARA MIM ================"
"$VENV_PY" - << 'EOF'
import os, platform, subprocess, sys, tempfile
from importlib import metadata

print(f"SO: {platform.system()} {platform.release()} ({platform.machine()})")
print(f"Python: {sys.version.split()[0]}")
print(f"Pasta: {os.getcwd()}")

for pkg in ("ziglang", "wasmtime", "python-dotenv"):
    try:
        print(f"pkg {pkg}: {metadata.version(pkg)}")
    except Exception as e:
        print(f"pkg {pkg}: ERRO ({e})")

try:
    import wasmtime
    with tempfile.TemporaryDirectory() as tmp:
        c_file = os.path.join(tmp, "t.c")
        w_file = os.path.join(tmp, "t.wasm")
        with open(c_file, "w", encoding="utf-8") as f:
            f.write("int ok(void){return 42;}\n")
        env = os.environ.copy()
        env["ZIG_LOCAL_CACHE_DIR"] = os.path.join(tmp, "zig-local")
        res = subprocess.run(
            [
                sys.executable, "-m", "ziglang", "cc",
                "--target=wasm32-freestanding", "-nostdlib",
                "-Wl,--no-entry", "-Wl,--export=ok", "-Oz",
                c_file, "-o", w_file,
            ],
            capture_output=True, text=True, env=env
        )
        if res.returncode != 0:
            print(f"Teste C->WASM: FALHOU -> {res.stderr.strip()}")
        else:
            store = wasmtime.Store()
            mod = wasmtime.Module.from_file(store.engine, w_file)
            inst = wasmtime.Instance(store, mod, [])
            val = inst.exports(store)["ok"](store)
            print(f"Teste C->WASM->Wasmtime: OK (retorno={val}, wasm={os.path.getsize(w_file)}B)")
except Exception as e:
    print(f"Teste C->WASM->Wasmtime: ERRO ({e})")
EOF

if command -v git >/dev/null 2>&1; then
  echo "Git: $(git --version)"
  if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "Git repo: sim (branch=$(git branch --show-current 2>/dev/null || echo '?'))"
  else
    echo "Git repo: nao inicializado"
  fi
else
  echo "Git: nao instalado"
fi
echo "Preferencia pasta Pages (docs ou raiz): [responda aqui ou deixe padrao=docs]"
echo "Preferencia doca GitHub (gist, repo ou ambos): [responda aqui ou deixe padrao=ambos]"
echo "============================================================"
