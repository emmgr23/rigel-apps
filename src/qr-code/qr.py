"""Encodeur de QR code, bibliothèque standard seulement (le boîtier n'a pas
pip). Mode octet, correction d'erreur M (15 % des modules réparables),
versions 1 à 10 : jusqu'à 213 octets UTF-8, assez pour une adresse, un mot de
passe Wi-Fi ou un lien. Norme ISO/IEC 18004.

    matrice = qr.encoder("https://example.com")   # liste de listes de booléens
"""

# Correction M, par version : (octets de correction par bloc,
# [(nombre de blocs, octets de données par bloc), ...]) ; tableau 9 de la norme.
BLOCS_M = {
    1: (10, [(1, 16)]), 2: (16, [(1, 28)]), 3: (26, [(1, 44)]), 4: (18, [(2, 32)]),
    5: (24, [(2, 43)]), 6: (16, [(4, 27)]), 7: (18, [(4, 31)]), 8: (22, [(2, 38), (2, 39)]),
    9: (22, [(3, 36), (2, 37)]), 10: (26, [(4, 43), (1, 44)]),
}
# Centres des motifs d'alignement (annexe E).
ALIGNEMENT = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34],
              7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}
# Bits restants après les données (tableau 1) : 7 pour les versions 2 à 6.
RESTE = {v: (7 if 2 <= v <= 6 else 0) for v in range(1, 11)}
NIVEAU_M = 0b00  # indicateur du niveau M dans l'information de format

# ---- Corps de Galois GF(256), polynôme 0x11D ----
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _mul(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _generateur(n):
    g = [1]
    for i in range(n):
        g2 = [0] * (len(g) + 1)
        for j, c in enumerate(g):
            g2[j] ^= c
            g2[j + 1] ^= _mul(c, _EXP[i])
        g = g2
    return g


def correction(donnees, n):
    """Octets de Reed-Solomon pour un bloc."""
    g = _generateur(n)
    reste = list(donnees) + [0] * n
    for i in range(len(donnees)):
        c = reste[i]
        if c:
            for j in range(1, len(g)):
                reste[i + j] ^= _mul(g[j], c)
    return reste[len(donnees):]


# En-tête ECI 26 (UTF-8) devant un texte non ASCII : sans lui, des lecteurs
# (zbar) devinent un autre jeu de caractères et « é » devient « 矇 ».
# 4 bits de mode et 8 bits de désignateur.
BITS_ECI = 12


def capacite(version, eci=False):
    _, blocs = BLOCS_M[version]
    total = sum(n * k for n, k in blocs)
    bits_longueur = 8 if version <= 9 else 16
    return (total * 8 - 4 - bits_longueur - (BITS_ECI if eci else 0)) // 8


def choisir_version(n, eci=False):
    for v in range(1, 11):
        if n <= capacite(v, eci):
            return v
    raise ValueError("text too long for a QR code (%d bytes, %d at most)" % (n, capacite(10, eci)))


def _flux(octets, version, eci=False):
    ec, blocs = BLOCS_M[version]
    total = sum(n * k for n, k in blocs)
    bits = []

    def ajouter(valeur, longueur):
        bits.extend((valeur >> (longueur - 1 - i)) & 1 for i in range(longueur))

    if eci:
        ajouter(0b0111, 4)  # mode ECI
        ajouter(26, 8)  # UTF-8
    ajouter(0b0100, 4)  # mode octet
    ajouter(len(octets), 8 if version <= 9 else 16)
    for o in octets:
        ajouter(o, 8)
    ajouter(0, min(4, total * 8 - len(bits)))  # terminateur
    while len(bits) % 8:
        bits.append(0)
    donnees = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    bourrage = (0xEC, 0x11)
    i = 0
    while len(donnees) < total:
        donnees.append(bourrage[i % 2])
        i += 1
    # Découpe en blocs, correction, entrelacement.
    blocs_d, blocs_c, k = [], [], 0
    for n, taille in blocs:
        for _ in range(n):
            b = donnees[k:k + taille]
            k += taille
            blocs_d.append(b)
            blocs_c.append(correction(b, ec))
    sortie = []
    for i in range(max(len(b) for b in blocs_d)):
        for b in blocs_d:
            if i < len(b):
                sortie.append(b[i])
    for i in range(ec):
        for b in blocs_c:
            sortie.append(b[i])
    return sortie


def _bch(valeur, generateur, longueur_gen):
    v = valeur << (longueur_gen - 1)
    while v.bit_length() >= longueur_gen:
        v ^= generateur << (v.bit_length() - longueur_gen)
    return v


def _format(masque):
    d = (NIVEAU_M << 3) | masque
    return ((d << 10) | _bch(d, 0x537, 11)) ^ 0x5412


def _info_version(version):
    return (version << 12) | _bch(version, 0x1F25, 13)


_MASQUES = (
    lambda r, c: (r + c) % 2 == 0,
    lambda r, c: r % 2 == 0,
    lambda r, c: c % 3 == 0,
    lambda r, c: (r + c) % 3 == 0,
    lambda r, c: (r // 2 + c // 3) % 2 == 0,
    lambda r, c: (r * c) % 2 + (r * c) % 3 == 0,
    lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0,
    lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0,
)


def _base(version):
    n = 17 + 4 * version
    m = [[None] * n for _ in range(n)]

    def motif_reperage(r0, c0):
        for r in range(-1, 8):
            for c in range(-1, 8):
                rr, cc = r0 + r, c0 + c
                if 0 <= rr < n and 0 <= cc < n:
                    dedans = 0 <= r <= 6 and 0 <= c <= 6
                    m[rr][cc] = dedans and (r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4))

    motif_reperage(0, 0)
    motif_reperage(0, n - 7)
    motif_reperage(n - 7, 0)
    for i in range(8, n - 8):
        m[6][i] = m[i][6] = i % 2 == 0
    pos = ALIGNEMENT[version]
    for r in pos:
        for c in pos:
            # Seuls les trois coins des motifs de repérage sont sautés ; un
            # motif posé sur la ligne de synchronisation reste dessiné.
            if (r == pos[0] and c in (pos[0], pos[-1])) or (r == pos[-1] and c == pos[0]):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    m[r + dr][c + dc] = max(abs(dr), abs(dc)) != 1
    m[n - 8][8] = True  # module sombre
    # Réserve des zones de format et de version (remplies plus tard).
    for i in range(9):
        if m[8][i] is None:
            m[8][i] = False
        if m[i][8] is None:
            m[i][8] = False
    for i in range(8):
        if m[8][n - 1 - i] is None:
            m[8][n - 1 - i] = False
        if m[n - 1 - i][8] is None:
            m[n - 1 - i][8] = False
    if version >= 7:
        for i in range(6):
            for j in range(3):
                m[i][n - 11 + j] = False
                m[n - 11 + j][i] = False
    return m


def _placer(m, flux, version):
    n = len(m)
    libre = [[m[r][c] is None for c in range(n)] for r in range(n)]
    bits = []
    for o in flux:
        bits.extend((o >> (7 - i)) & 1 for i in range(8))
    bits.extend([0] * RESTE[version])
    i = 0
    c = n - 1
    montee = True
    while c > 0:
        if c == 6:
            c -= 1
        for k in range(n):
            r = n - 1 - k if montee else k
            for cc in (c, c - 1):
                if libre[r][cc]:
                    m[r][cc] = bool(bits[i]) if i < len(bits) else False
                    i += 1
        montee = not montee
        c -= 2
    return libre


def _ecrire_format(m, masque, version):
    """Information de format (deux copies) et de version (versions 7 et
    plus), aux positions de la norme (figure 25)."""
    n = len(m)
    f = _format(masque)

    def b(i):
        return bool((f >> i) & 1)

    for i in range(6):
        m[i][8] = b(i)
    m[7][8] = b(6)
    m[8][8] = b(7)
    m[8][7] = b(8)
    for i in range(9, 15):
        m[8][14 - i] = b(i)
    for i in range(8):
        m[8][n - 1 - i] = b(i)
    for i in range(8, 15):
        m[n - 15 + i][8] = b(i)
    m[n - 8][8] = True
    if version >= 7:
        v = _info_version(version)
        for i in range(18):
            bit = bool((v >> i) & 1)
            m[i // 3][n - 11 + i % 3] = bit
            m[n - 11 + i % 3][i // 3] = bit


def _penalite(m):
    n = len(m)
    p = 0
    for lignes in (m, [list(x) for x in zip(*m)]):
        for ligne in lignes:
            suite, prec = 0, None
            for v in ligne:
                if v == prec:
                    suite += 1
                else:
                    if suite >= 5:
                        p += suite - 2
                    suite, prec = 1, v
            if suite >= 5:
                p += suite - 2
            s = "".join("1" if v else "0" for v in ligne)
            p += 40 * (s.count("10111010000") + s.count("00001011101"))
    for r in range(n - 1):
        for c in range(n - 1):
            if m[r][c] == m[r + 1][c] == m[r][c + 1] == m[r + 1][c + 1]:
                p += 3
    sombres = sum(v for ligne in m for v in ligne)
    p += 10 * (abs(sombres * 20 - n * n * 10) // (n * n))
    return p


def encoder(texte):
    """Matrice du QR code (True = module sombre), sans zone de silence."""
    octets = texte.encode("utf-8") if isinstance(texte, str) else bytes(texte)
    eci = any(o >= 0x80 for o in octets)
    version = choisir_version(len(octets), eci)
    flux = _flux(octets, version, eci)
    meilleure, score = None, None
    for masque in range(8):
        m = _base(version)
        libre = _placer(m, flux, version)
        f = _MASQUES[masque]
        for r in range(len(m)):
            for c in range(len(m)):
                if libre[r][c] and f(r, c):
                    m[r][c] = not m[r][c]
        _ecrire_format(m, masque, version)
        s = _penalite(m)
        if score is None or s < score:
            meilleure, score = m, s
    return meilleure
