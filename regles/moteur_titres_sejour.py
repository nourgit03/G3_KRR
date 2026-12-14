"""
KRR — Groupe G3 — Prototype de règles
Aide à l'instruction explicable des demandes de renouvellement
de titre de séjour « étudiant » en préfecture.

Contenu :
  1. un moteur de chaînage avant (règles de type Datalog, sans négation) ;
  2. la base de 20 règles du projet ;
  3. un prétraitement Python qui fait les comparaisons de montants et de dates
     et les transforme en faits positifs ;
  4. huit dossiers fictifs, la trace des déductions et l'explication de chaque
     recommandation (« pourquoi ? »).

Lancer : python3 regles/moteur_titres_sejour.py
"""

from datetime import date

# ---------------------------------------------------------------------------
# 1. Moteur de chaînage avant
# ---------------------------------------------------------------------------
# Un fait est un tuple : ("eligible", "amina").
# Une règle a un nom, une tête (conclusion unique) et un corps (conditions
# reliées par ET). Une variable est une chaîne qui commence par une majuscule.


def est_variable(terme):
    return isinstance(terme, str) and terme[:1].isupper()


def unifier(motif, fait, substitution):
    """Essaie de rendre `motif` identique à `fait` ; renvoie la substitution
    étendue, ou None si c'est impossible."""
    if len(motif) != len(fait) or motif[0] != fait[0]:
        return None
    s = dict(substitution)
    for m, f in zip(motif[1:], fait[1:]):
        if est_variable(m):
            if m in s and s[m] != f:
                return None
            s[m] = f
        elif m != f:
            return None
    return s


def substituer(motif, s):
    return tuple(s.get(t, t) if est_variable(t) else t for t in motif)


def satisfaire(corps, faits, s=None):
    """Énumère toutes les substitutions qui rendent vraies toutes les
    conditions du corps (conjonction)."""
    s = s or {}
    if not corps:
        yield s
        return
    premier, reste = corps[0], corps[1:]
    for fait in faits:
        s2 = unifier(premier, fait, s)
        if s2 is not None:
            yield from satisfaire(reste, faits, s2)


def chainage_avant(faits_initiaux, regles):
    """Applique les règles jusqu'à saturation (point fixe).
    Renvoie l'ensemble des faits et, pour chaque fait déduit,
    la règle utilisée et les faits qui l'ont déclenchée."""
    faits = set(faits_initiaux)
    justification = {}          # fait déduit -> (nom de la règle, prémisses)
    ordre = []                  # ordre des déductions, pour la trace
    nouveau = True
    while nouveau:
        nouveau = False
        for nom, tete, corps in regles:
            for s in list(satisfaire(corps, sorted(faits))):
                conclusion = substituer(tete, s)
                if conclusion not in faits:
                    faits.add(conclusion)
                    premisses = [substituer(c, s) for c in corps]
                    justification[conclusion] = (nom, premisses)
                    ordre.append(conclusion)
                    nouveau = True
    return faits, justification, ordre


def fmt(fait):
    return f"{fait[0]}({', '.join(fait[1:])})"


def expliquer(fait, justification, niveau=0):
    """Remonte la chaîne de règles qui a produit un fait (question 5)."""
    marge = "    " * niveau
    if fait not in justification:
        print(f"{marge}{fmt(fait)}   [fait de base]")
        return
    regle, premisses = justification[fait]
    print(f"{marge}{fmt(fait)}   [{regle}]")
    for p in premisses:
        expliquer(p, justification, niveau + 1)


# ---------------------------------------------------------------------------
# 2. Base de règles (23 règles) (notation Datalog en commentaire)
# ---------------------------------------------------------------------------
X, P, N = "X", "P", "N"

REGLES = [
    # R1  statut_etudiant(X) :- fournie(X, attestation_inscription).
    ("R1", ("statut_etudiant", X), [("fournie", X, "attestation_inscription")]),
    # R2  ressources_remplie(X) :- fournie(X, justif_ressources), montant_suffisant(X).
    ("R2", ("ressources_remplie", X),
     [("fournie", X, "justif_ressources"), ("montant_suffisant", X)]),
    # R3  ressources_non_remplie(X) :- fournie(X, justif_ressources), montant_insuffisant(X).
    ("R3", ("ressources_non_remplie", X),
     [("fournie", X, "justif_ressources"), ("montant_insuffisant", X)]),
    # R4  ressources_non_verifiable(X) :- manquante(X, justif_ressources).
    ("R4", ("ressources_non_verifiable", X), [("manquante", X, "justif_ressources")]),
    # R5  eligible(X) :- statut_etudiant(X), ressources_remplie(X).
    ("R5", ("eligible", X), [("statut_etudiant", X), ("ressources_remplie", X)]),
    # R6  invalide(X, justif_domicile) :- fournie(X, justif_domicile), domicile_perime(X).
    ("R6", ("invalide", X, "justif_domicile"),
     [("fournie", X, "justif_domicile"), ("domicile_perime", X)]),
    # R7  incomplet(X) :- piece_requise(P), manquante(X, P).
    ("R7", ("incomplet", X), [("piece_requise", P), ("manquante", X, P)]),
    # R8  incomplet(X) :- piece_requise(P), invalide(X, P).
    ("R8", ("incomplet", X), [("piece_requise", P), ("invalide", X, P)]),
    # R9  recommande_pieces(X) :- incomplet(X).
    ("R9", ("recommande_pieces", X), [("incomplet", X)]),
    # R10 complet(X) :- fournie(X, titre_en_cours), fournie(X, attestation_inscription),
    #                   fournie(X, justif_ressources), fournie(X, justif_domicile),
    #                   domicile_recent(X).
    ("R10", ("complet", X),
     [("fournie", X, "titre_en_cours"), ("fournie", X, "attestation_inscription"),
      ("fournie", X, "justif_ressources"), ("fournie", X, "justif_domicile"),
      ("domicile_recent", X)]),
    # R11 dans_les_delais(X) :- renouvellement(X), depot_entre_4_et_2_mois(X).
    ("R11", ("dans_les_delais", X),
     [("renouvellement", X), ("depot_entre_4_et_2_mois", X)]),
    # R12 hors_delai(X) :- renouvellement(X), depot_moins_de_2_mois(X).
    ("R12", ("hors_delai", X), [("renouvellement", X), ("depot_moins_de_2_mois", X)]),
    # R13 regime_general(X) :- nationalite(X, N), droit_commun(N).
    ("R13", ("regime_general", X), [("nationalite", X, N), ("droit_commun", N)]),
    # R14 regime_particulier(X) :- nationalite(X, N), accord_bilateral(N).
    ("R14", ("regime_particulier", X), [("nationalite", X, N), ("accord_bilateral", N)]),
    # R15 recevable(X) :- eligible(X), complet(X), dans_les_delais(X), regime_general(X).
    ("R15", ("recevable", X),
     [("eligible", X), ("complet", X), ("dans_les_delais", X), ("regime_general", X)]),
    # R16 propose_accord(X) :- recevable(X).
    ("R16", ("propose_accord", X), [("recevable", X)]),
    # R17 examen_agent(X) :- regime_particulier(X).
    ("R17", ("examen_agent", X), [("regime_particulier", X)]),
    # R18 examen_agent(X) :- ressources_non_verifiable(X).
    ("R18", ("examen_agent", X), [("ressources_non_verifiable", X)]),
    # R19 examen_agent(X) :- hors_delai(X).
    ("R19", ("examen_agent", X), [("hors_delai", X)]),
    # R20 examen_agent(X) :- ressources_non_remplie(X).
    ("R20", ("examen_agent", X), [("ressources_non_remplie", X)]),
    # R21 depot_anticipe(X) :- renouvellement(X), depot_plus_de_4_mois(X).
    ("R21", ("depot_anticipe", X), [("renouvellement", X), ("depot_plus_de_4_mois", X)]),
    # R22 examen_agent(X) :- depot_anticipe(X).
    ("R22", ("examen_agent", X), [("depot_anticipe", X)]),
    # R23 examen_agent(X) :- nationalite(X, N), nationalite_non_repertoriee(N).
    ("R23", ("examen_agent", X), [("nationalite", X, N), ("nationalite_non_repertoriee", N)]),
]

# ---------------------------------------------------------------------------
# 3. Prétraitement Python : montants et dates -> faits positifs
# ---------------------------------------------------------------------------
PIECES_REQUISES = ["titre_en_cours", "attestation_inscription",
                   "justif_ressources", "justif_domicile"]
SEUIL_RESSOURCES = 615          # euros par mois (service-public.fr)

DROIT_COMMUN = ["senegalaise", "marocaine", "tunisienne", "libanaise"]
ACCORD_BILATERAL = ["algerienne"]
NATIONALITES_CONNUES = set(DROIT_COMMUN + ACCORD_BILATERAL)

FAITS_GENERAUX = (
    [("piece_requise", p) for p in PIECES_REQUISES]
    + [("droit_commun", n) for n in DROIT_COMMUN]
    + [("accord_bilateral", n) for n in ACCORD_BILATERAL]
)


def mois_entre(d1, d2):
    return (d2.year - d1.year) * 12 + (d2.month - d1.month) - (d2.day < d1.day)


def faits_du_dossier(dossier):
    x = dossier["id"]
    faits = [("demandeur", x), ("renouvellement", x),
             ("nationalite", x, dossier["nationalite"])]
    for p in PIECES_REQUISES:
        statut = "fournie" if p in dossier["pieces"] else "manquante"
        faits.append((statut, x, p))
    # comparaison de montant (règles R2, R3)
    if dossier.get("ressources") is not None:
        faits.append(("montant_suffisant", x) if dossier["ressources"] >= SEUIL_RESSOURCES
                     else ("montant_insuffisant", x))
    # comparaison de dates : justificatif de domicile (règles R6, R10)
    if dossier.get("date_domicile"):
        recent = mois_entre(dossier["date_domicile"], dossier["date_depot"]) < 6
        faits.append(("domicile_recent", x) if recent else ("domicile_perime", x))
    # comparaison de dates : délai de dépôt (règles R11, R12)
    avant = mois_entre(dossier["date_depot"], dossier["expiration_titre"])
    if 2 <= avant <= 4:
        faits.append(("depot_entre_4_et_2_mois", x))
    elif avant < 2:
        faits.append(("depot_moins_de_2_mois", x))
    else:
        faits.append(("depot_plus_de_4_mois", x))
    # nationalité absente des listes connues -> fait positif (règle R23)
    if dossier["nationalite"] not in NATIONALITES_CONNUES:
        faits.append(("nationalite_non_repertoriee", dossier["nationalite"]))
    return faits


# ---------------------------------------------------------------------------
# 4. Dossiers fictifs (cas de test de la fiche de cadrage)
# ---------------------------------------------------------------------------
TOUTES = set(PIECES_REQUISES)
DOSSIERS = [
    {"id": "amina", "nationalite": "senegalaise", "pieces": TOUTES, "ressources": 700,
     "date_domicile": date(2026, 10, 1), "date_depot": date(2026, 11, 20),
     "expiration_titre": date(2027, 2, 20)},             # cas nominal -> accord
    {"id": "bilal", "nationalite": "marocaine", "pieces": TOUTES, "ressources": 650,
     "date_domicile": date(2026, 3, 1), "date_depot": date(2026, 11, 20),
     "expiration_titre": date(2027, 2, 20)},             # domicile périmé -> pièces
    {"id": "chloe", "nationalite": "libanaise",
     "pieces": TOUTES - {"justif_ressources"}, "ressources": None,
     "date_domicile": date(2026, 10, 1), "date_depot": date(2026, 11, 20),
     "expiration_titre": date(2027, 2, 20)},             # ressources non justifiées
    {"id": "david", "nationalite": "tunisienne", "pieces": TOUTES, "ressources": 800,
     "date_domicile": date(2026, 10, 1), "date_depot": date(2026, 11, 20),
     "expiration_titre": date(2026, 12, 15)},            # dépôt hors délai
    {"id": "karim", "nationalite": "algerienne", "pieces": TOUTES, "ressources": 700,
     "date_domicile": date(2026, 10, 1), "date_depot": date(2026, 11, 20),
     "expiration_titre": date(2027, 2, 20)},             # régime particulier
    {"id": "emma", "nationalite": "senegalaise", "pieces": TOUTES, "ressources": 450,
     "date_domicile": date(2026, 10, 1), "date_depot": date(2026, 11, 20),
     "expiration_titre": date(2027, 2, 20)},             # ressources insuffisantes
    {"id": "farid", "nationalite": "marocaine", "pieces": TOUTES, "ressources": 700,
     "date_domicile": date(2026, 10, 1), "date_depot": date(2026, 11, 20),
     "expiration_titre": date(2027, 9, 30)},             # dépôt plus de 4 mois avant
    {"id": "giulia", "nationalite": "italienne", "pieces": TOUTES, "ressources": 700,
     "date_domicile": date(2026, 10, 1), "date_depot": date(2026, 11, 20),
     "expiration_titre": date(2027, 2, 20)},             # nationalité non répertoriée
]

RECOMMANDATIONS = ["propose_accord", "recommande_pieces", "examen_agent"]


def main():
    base = list(FAITS_GENERAUX)
    for d in DOSSIERS:
        base += faits_du_dossier(d)

    faits, justification, ordre = chainage_avant(base, REGLES)

    print("=" * 70)
    print("TRACE DU CHAÎNAGE AVANT — chaque fait déduit et la règle utilisée")
    print("=" * 70)
    for f in ordre:
        regle, premisses = justification[f]
        print(f"{fmt(f):42s} <- {regle} : {', '.join(fmt(p) for p in premisses)}")

    print()
    print("=" * 70)
    print("RECOMMANDATIONS PAR DOSSIER")
    print("=" * 70)
    for d in DOSSIERS:
        x = d["id"]
        recos = [r for r in RECOMMANDATIONS if (r, x) in faits]
        if recos:
            print(f"{x:8s} -> {', '.join(recos)}")
        else:
            # filet de sécurité : aucun dossier ne doit rester sans suite
            print(f"{x:8s} -> AUCUNE RECOMMANDATION : à examiner par un agent")

    print()
    print("=" * 70)
    print("POURQUOI ? (question 5) — explication des recommandations")
    print("=" * 70)
    for d in DOSSIERS:
        for r in RECOMMANDATIONS:
            if (r, d["id"]) in faits:
                print()
                expliquer((r, d["id"]), justification)


if __name__ == "__main__":
    main()
