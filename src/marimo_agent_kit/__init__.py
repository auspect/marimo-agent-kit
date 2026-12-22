"""marimo-agent-kit : ce qu'il faut à un agent pour écrire des notebooks marimo justes et lisibles.

- `verifier(chemin)` lance marimo check, les règles d'agent et l'exécution ;
- `verifier_cellules(codes, notebook)` : des cellules jugées avant d'être insérées ;
- `audit()` : le rapport, rendu dans une cellule du notebook ;
- `conversations()` : les conversations du panneau IA de marimo, à télécharger depuis une cellule.
"""

__version__ = "0.7.0"

from .audit import audit  # noqa: E402
from .conversations import conversations  # noqa: E402
from .verifier import verifier  # noqa: E402
from .verifier_cellules import verifier_cellules  # noqa: E402

__all__ = ["__version__", "audit", "conversations", "verifier", "verifier_cellules"]
