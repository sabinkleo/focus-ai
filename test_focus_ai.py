import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from focus_ai import Store, suggestions

SCRIPT = Path(__file__).resolve().with_name("focus_ai.py")


class FocusTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "data" / "tasks.json"
        self.store = Store(self.path)

    def cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), "--store", str(self.path), *args],
                              capture_output=True, text=True, check=False)

    def test_suggestions_are_local_and_do_not_save(self):
        steps = suggestions("Estudar estatística")
        self.assertEqual(len(steps), 3)
        self.assertIn("material", steps[0])
        self.assertEqual(self.cli("suggest", "Estudar estatística").returncode, 0)
        self.assertFalse(self.path.exists())

    def test_cycle_edit_close_reopen_and_delete(self):
        task = self.store.add("Enviar relatório", "Abrir rascunho", "Prazo sexta")
        self.assertEqual(task["id"], 1)
        self.store.update(1, step="Revisar rascunho", context="")
        self.assertEqual(self.store.read()["tasks"][0]["context"], "")
        self.assertIsNotNone(self.store.set_closed(1, True)["closed_at"])
        self.assertIsNone(self.store.set_closed(1, False)["closed_at"])
        self.store.delete(1)
        self.assertEqual(self.store.read()["tasks"], [])
        self.assertEqual(self.store.add("Ler", "Abrir livro")["id"], 2)

    def test_cli_next_and_confirmation(self):
        self.assertEqual(self.cli("add", "Ler", "--step", "Abrir livro").returncode, 0)
        self.assertEqual(self.cli("add", "Escrever", "--step", "Abrir arquivo").returncode, 0)
        self.assertIn("Abrir livro", self.cli("next").stdout)
        self.assertEqual(self.cli("done", "1").returncode, 0)
        self.assertIn("Abrir arquivo", self.cli("next").stdout)
        self.assertEqual(self.cli("delete", "2").returncode, 2)
        self.assertEqual(self.cli("delete", "2", "--yes").returncode, 0)
        self.assertIn("fechado", self.cli("list", "--all").stdout)

    def test_invalid_data_never_overwritten(self):
        self.path.parent.mkdir()
        self.path.write_text('{"version":1,"version":2}', encoding="utf-8")
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.store.add("Ler", "Abrir livro")
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.path.with_name("tasks.json.lock").exists())

    def test_failed_replace_preserves_original(self):
        self.store.add("Ler", "Abrir livro")
        before = self.path.read_bytes()
        with patch("focus_ai.os.replace", side_effect=OSError("falha")):
            with self.assertRaises(OSError):
                self.store.add("Escrever", "Abrir arquivo")
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.path.parent.iterdir()), ["tasks.json"])

    def test_lock_rejects_concurrent_write(self):
        self.path.parent.mkdir()
        lock = self.path.with_name("tasks.json.lock")
        lock.write_text("", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Arquivo em uso"):
            self.store.add("Ler", "Abrir livro")
        self.assertTrue(lock.exists())
        self.assertFalse(self.path.exists())

    def test_invalid_text_and_missing_id(self):
        for intention, step in (("", "Abrir"), ("Ler", ""), ("Ler", "a\x1bb"), ("x" * 501, "Abrir")):
            with self.subTest(intention=intention, step=step):
                with self.assertRaises(ValueError):
                    self.store.add(intention, step)
        self.store.add("Ler", "Abrir livro")
        with self.assertRaises(ValueError):
            self.store.update(99, step="Abrir")
        self.assertEqual(len(self.store.read()["tasks"]), 1)

    @unittest.skipUnless(os.name == "posix", "permissões POSIX")
    def test_private_file_permissions(self):
        self.store.add("Ler", "Abrir livro")
        self.assertEqual(self.path.stat().st_mode & 0o077, 0)

    def test_corrupt_schema_rejected(self):
        self.path.parent.mkdir()
        self.path.write_text(json.dumps({"version": 1, "next_id": 1, "tasks": [{}]}), encoding="utf-8")
        self.assertEqual(self.cli("list").returncode, 2)
