import json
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
