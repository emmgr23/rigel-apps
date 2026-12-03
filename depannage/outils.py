import depannage
import rigel_pont

rigel_pont.repondre_outil({
    "sante": depannage.sante,
    "processus": lambda sort="cpu", count=8: depannage.processus(sort, count),
    "erreurs": lambda minutes=10, filter="": depannage.erreurs_recentes(minutes, filter),
    "rapports": lambda count=10: depannage.rapports(count),
})
