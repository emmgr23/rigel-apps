import comparaison
import rigel_pont


def comparer(name):
    r = comparaison.comparer(name)
    r.pop("changed_cells", None)
    return r


rigel_pont.repondre_outil({
    "save_reference": comparaison.enregistrer,
    "compare": comparer,
    "list_references": lambda: {"references": comparaison.lister()},
})
