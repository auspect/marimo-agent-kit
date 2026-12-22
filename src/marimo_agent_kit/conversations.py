"""Exporter les conversations du panneau IA de marimo.

marimo les garde dans le `localStorage` du navigateur, jamais sur le disque ni dans le noyau. La cellule
affiche donc une petite page, de même origine que l'éditeur, qui les lit et les télécharge sur place :
rien ne passe par Python ni par le notebook enregistré.

`exemples/exporter-conversations.txt` est la même page en une cellule à coller, sans le kit. Après une
modification ici, `python outils/generer_cellule_conversations.py` la réécrit.
"""

from __future__ import annotations

# Conversion en Markdown, sans accès à la page : les tests l'exécutent avec node.
CONVERSION_JS = r"""
function bloc(texte, langue) {
  const series = texte.match(/`+/g) || [];
  const cloture = "`".repeat(Math.max(3, ...series.map((s) => s.length + 1)));
  return cloture + langue + "\n" + texte + "\n" + cloture;
}
function repli(titre, corps) {
  return "<details><summary>" + titre + "</summary>\n\n" + corps + "\n\n</details>";
}
function partie(p) {
  if (p.type === "text") return p.text;
  if (p.type === "reasoning") return p.text || p.reasoning ? repli("Raisonnement", p.text || p.reasoning) : "";
  if (p.type === "file") return "*Pièce jointe : " + (p.filename || p.mediaType || "fichier") + "*";
  if (p.type === "source-url") return "Source : <" + p.url + ">";
  if (p.type === "tool-invocation") {
    const appel = p.toolInvocation;
    return partie({ type: "dynamic-tool", toolName: appel.toolName, input: appel.args, output: appel.result });
  }
  if (p.type === "dynamic-tool" || p.type.startsWith("tool-")) {
    const nom = p.toolName || p.type.slice("tool-".length);
    const morceaux = [];
    for (const [cle, titre] of [["input", "Entrée"], ["output", "Sortie"], ["errorText", "Erreur"]]) {
      if (p[cle] === undefined) continue;
      const estTexte = typeof p[cle] === "string";
      morceaux.push(titre + " :\n\n" + bloc(estTexte ? p[cle] : JSON.stringify(p[cle], null, 2), estTexte ? "text" : "json"));
    }
    return repli("Outil " + nom, morceaux.join("\n\n"));
  }
  return "";
}
function enMarkdown(chat) {
  const roles = { user: "Utilisateur", assistant: "Assistant", system: "Système" };
  const lignes = ["# " + chat.title, "*" + new Date(chat.createdAt).toLocaleString("fr-FR") + "*"];
  for (const m of chat.messages) {
    // Dans marimo 0.14, un message peut avoir `content` sans `parts`.
    const parties = m.parts && m.parts.length ? m.parts : [{ type: "text", text: m.content || "" }];
    lignes.push("## " + (roles[m.role] || m.role), ...parties.map(partie).filter(Boolean));
  }
  return lignes.join("\n\n") + "\n";
}
"""

PAGE = (
    r"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><style>
body { margin: 0; font: 14px/1.5 system-ui, sans-serif; }
button { font: inherit; color: inherit; background: transparent; border: 1px solid #8888; border-radius: 4px;
  padding: 2px 10px; cursor: pointer; }
button:hover { background: #8882; }
ul { list-style: none; margin: 10px 0 0; padding: 0; }
li { display: flex; gap: 12px; align-items: center; padding: 6px 0; border-top: 1px solid #8884; }
li span { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style></head><body><div id="tout"></div><ul id="liste"></ul><script>"""
    + CONVERSION_JS
    + r"""
// Les clés v2 et v3, de marimo 0.14 et 0.15.0, contiennent une liste de conversations.
// La clé v5, de marimo 0.15.5 et des versions suivantes, contient des paires [id, conversation].
// Une mise à jour de marimo peut laisser les anciennes clés, donc cette fonction les lit toutes.
function lire() {
  const cles = Object.keys(localStorage).filter((c) => /^marimo:ai:chatState:v\d+$/.test(c)).sort();
  const chats = new Map();
  for (const cle of cles) {
    for (const c of JSON.parse(localStorage.getItem(cle)).chats) {
      const chat = Array.isArray(c) ? c[1] : c;
      if (chat.messages.length) chats.set(chat.id, chat);
    }
  }
  return [...chats.values()].sort((a, b) => b.updatedAt - a.updatedAt);
}
function telecharger(nom, texte, type) {
  const lien = document.createElement("a");
  lien.href = URL.createObjectURL(new Blob([texte], { type }));
  lien.download = nom;
  lien.click();
  setTimeout(() => URL.revokeObjectURL(lien.href), 1000);
}
function bouton(texte, action) {
  const b = document.createElement("button");
  b.textContent = texte;
  b.onclick = action;
  return b;
}
function nomDeFichier(chat) {
  const titre = chat.title.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
    .replace(/[^a-z0-9]+/g, "-").slice(0, 40).replace(/^-|-$/g, "");
  return "marimo-" + new Date(chat.createdAt).toISOString().slice(0, 10) + "-" + (titre || "conversation") + ".md";
}
function afficher() {
  const tout = document.getElementById("tout"), liste = document.getElementById("liste");
  tout.replaceChildren();
  liste.replaceChildren();
  let chats;
  try {
    chats = lire();
  } catch (e) {
    tout.textContent = "La lecture des conversations a échoué. Erreur : " + e.message;
    return;
  }
  if (!chats.length) {
    tout.textContent = "Ce navigateur n'a aucune conversation pour l'adresse " + location.origin
      + ". Rouvre marimo dans le navigateur et à l'adresse où tu as eu ces conversations, avec le même port.";
    return;
  }
  tout.append(
    bouton("Tout en Markdown", () => telecharger("marimo-conversations.md", lire().map(enMarkdown).join("\n---\n\n"), "text/markdown")), " ",
    bouton("Tout en JSON", () => telecharger("marimo-conversations.json", JSON.stringify(lire(), null, 2), "application/json")));
  for (const chat of chats) {
    const li = document.createElement("li"), titre = document.createElement("span");
    titre.textContent = new Date(chat.updatedAt).toLocaleDateString("fr-FR") + " · " + chat.title;
    li.append(titre, bouton("Markdown", () => telecharger(nomDeFichier(chat), enMarkdown(chat), "text/markdown")));
    liste.append(li);
  }
}
// Le navigateur peint le cadre en blanc si son `color-scheme` diffère de celui de marimo.
if (window.frameElement) document.documentElement.style.colorScheme = getComputedStyle(window.frameElement).colorScheme;
window.addEventListener("storage", afficher);
afficher();
</script></body></html>"""
)


def cellule() -> str:
    """La cellule autonome : `_mo` est privé à la cellule, donc sans conflit avec le `mo` du notebook."""
    return (
        "# Cette cellule exporte les conversations du panneau IA de marimo.\n"
        "# Colle tout ce texte dans une cellule vide et lance-la. Les boutons s'affichent sous le code.\n"
        f'import marimo as _mo\n\n_mo.iframe(r"""{PAGE}""", height="280px")\n'
    )


def conversations():
    """Liste les conversations du panneau IA gardées par ce navigateur, avec leurs boutons de téléchargement."""
    import marimo as mo

    return mo.iframe(PAGE, height="280px")
