"""Réécrit exemples/exporter-conversations.txt, la cellule à coller pour exporter les conversations sans le kit."""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))

from marimo_agent_kit.conversations import cellule  # noqa: E402

(RACINE / "exemples" / "exporter-conversations.txt").write_text(cellule(), encoding="utf-8", newline="\n")
