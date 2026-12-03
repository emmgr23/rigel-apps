"""Raccourcis macOS envoyés par le clavier USB du boîtier (A3).

Noms de touches KeyboardEvent.code, ceux du MCP de Sipeed (press_keys).
Sur un clavier Mac, Commande est la touche « Meta ».
"""

RACCOURCIS = (
    ("Spotlight", ("MetaLeft", "Space")),
    ("Switch app", ("MetaLeft", "Tab")),
    ("Mission Ctl", ("ControlLeft", "ArrowUp")),
    ("Screenshot", ("MetaLeft", "ShiftLeft", "Digit4")),
    ("Lock", ("ControlLeft", "MetaLeft", "KeyQ")),
    ("Force quit", ("MetaLeft", "AltLeft", "Escape")),
)
