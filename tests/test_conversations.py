import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from marimo_agent_kit.conversations import CONVERSION_JS, cellule  # noqa: E402

NODE = shutil.which("node")


class Cellule(unittest.TestCase):
    def test_exemple_a_jour(self):
        exemple = Path(__file__).resolve().parent.parent / "exemples" / "exporter-conversations.txt"
        self.assertEqual(exemple.read_text(encoding="utf-8"), cellule(), "relance python outils/generer_cellule_conversations.py")
        compile(cellule(), "cellule", "exec")


@unittest.skipUnless(NODE, "node absent")
class Markdown(unittest.TestCase):
    def convertir(self, *messages: dict) -> str:
        chat = {"title": "Essai", "createdAt": 0, "updatedAt": 0, "messages": list(messages)}
        script = f"{CONVERSION_JS}\nprocess.stdout.write(enMarkdown({json.dumps(chat)}));"
        return subprocess.run([NODE, "-"], input=script, capture_output=True, encoding="utf-8", check=True).stdout

    def test_roles_et_textes(self):
        texte = self.convertir(
            {"role": "user", "parts": [{"type": "text", "text": "Été ?"}, {"type": "file", "filename": "a.csv", "url": "data:x"}]},
            {"role": "assistant", "parts": [{"type": "step-start"}, {"type": "text", "text": "Oui."}]},
        )
        self.assertTrue(texte.startswith("# Essai\n\n"))
        self.assertIn("## Utilisateur\n\nÉté ?\n\n*Pièce jointe : a.csv*\n\n## Assistant\n\nOui.\n", texte)

    def test_outil_et_cloture(self):
        texte = self.convertir({"role": "assistant", "parts": [
            {"type": "tool-lire", "state": "output-available", "input": {"n": 1}, "output": "```py\nx\n```"},
            {"type": "dynamic-tool", "toolName": "ecrire", "state": "output-error", "input": {}, "errorText": "refusé"},
        ]})
        self.assertIn("Outil lire", texte)
        self.assertIn('```json\n{\n  "n": 1\n}\n```', texte)
        self.assertIn("````text\n```py\nx\n```\n````", texte)
        self.assertIn("Outil ecrire", texte)
        self.assertIn("refusé", texte)

    def test_format_marimo_0_14(self):
        texte = self.convertir(
            {"role": "user", "content": "Salut"},
            {"role": "assistant", "content": "Fini.", "parts": [
                {"type": "reasoning", "reasoning": "Je réfléchis."},
                {"type": "tool-invocation", "toolInvocation": {"toolName": "lire", "args": {}, "state": "result", "result": "ok"}},
                {"type": "text", "text": "Fini."},
            ]},
        )
        self.assertIn("## Utilisateur\n\nSalut\n", texte)
        self.assertIn("Je réfléchis.", texte)
        self.assertIn("Outil lire", texte)
        self.assertIn("```text\nok\n```", texte)
        self.assertEqual(texte.count("Fini."), 1)


if __name__ == "__main__":
    unittest.main()
