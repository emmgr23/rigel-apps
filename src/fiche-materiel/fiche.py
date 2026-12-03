"""Fiche matériel du Mac (A17) : system_profiler par le câble USB.

Le numéro de série et l'UUID ne sont jamais rendus : la fiche part vers une
IA ou s'affiche sur un écran posé sur le bureau.
"""

import json

import rigel_pont

# Types de system_profiler lus : matériel, logiciel, stockage.
COMMANDE = "system_profiler -json -detailLevel mini SPHardwareDataType SPSoftwareDataType SPStorageDataType"
# Champs jamais rendus.
PRIVES = {"serial_number", "platform_UUID", "provisioning_UDID", "SMC_version_system"}


def _go(octets):
    """Octets en Go, une décimale (1 Go = 10^9 octets, comme le Finder)."""
    return round(int(octets) / 1e9, 1)


def resumer(donnees):
    """Résumé lisible du JSON de system_profiler."""
    hw = (donnees.get("SPHardwareDataType") or [{}])[0]
    sw = (donnees.get("SPSoftwareDataType") or [{}])[0]
    fiche = {
        "model": hw.get("machine_name", ""),
        "model_id": hw.get("machine_model", ""),
        "chip": hw.get("chip_type") or hw.get("cpu_type", ""),
        "cores": hw.get("number_processors", ""),
        "memory": hw.get("physical_memory", ""),
        "macos": sw.get("os_version", ""),
        "computer_name": sw.get("local_host_name", ""),
        "uptime": sw.get("uptime", ""),
        "volumes": [],
    }
    for v in donnees.get("SPStorageDataType") or []:
        if v.get("mount_point") not in ("/", "/System/Volumes/Data") and not str(v.get("mount_point", "")).startswith("/Volumes/"):
            continue
        try:
            fiche["volumes"].append({
                "name": v.get("_name", ""),
                "mount": v.get("mount_point", ""),
                "size_gb": _go(v.get("size_in_bytes", 0)),
                "free_gb": _go(v.get("free_space_in_bytes", 0)),
            })
        except (TypeError, ValueError):
            continue
    for k in PRIVES:
        fiche.pop(k, None)
    return fiche


def lire():
    r = rigel_pont.mac(COMMANDE, delai=60)
    if r.get("code") != 0:
        raise ValueError("system_profiler failed: %s" % r.get("output", "")[:200])
    return resumer(json.loads(r["output"]))
