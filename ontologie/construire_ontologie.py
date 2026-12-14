"""Construit l'ontologie G3 (titres de séjour) et la vérifie avec HermiT."""
from owlready2 import *

IRI = "http://ece.fr/krr/g3/titres-sejour.owl#"
onto = get_ontology(IRI)

def doc(entite, label, commentaire):
    entite.label = [locstr(label, "fr")]
    entite.comment = [locstr(commentaire, "fr")]

with onto:
    # ---------------- Concepts primitifs (hiérarchie) ----------------
    class Personne(Thing): pass
    class Demandeur(Personne): pass
    class Dossier(Thing): pass
    class PieceJustificative(Thing): pass
    class TitreDeSejourEnCours(PieceJustificative): pass
    class AttestationInscription(PieceJustificative): pass
    class JustificatifRessources(PieceJustificative): pass
    class JustificatifDomicile(PieceJustificative): pass
    class PieceValide(PieceJustificative): pass
    class PieceInvalide(PieceJustificative): pass
    class Nationalite(Thing): pass
    class NationaliteDroitCommun(Nationalite): pass
    class NationaliteAccordBilateral(Nationalite): pass
    class NationaliteAlgerienne(NationaliteAccordBilateral): pass
    class EtablissementEnseignementSuperieur(Thing): pass

    AllDisjoint([Personne, Dossier, PieceJustificative, Nationalite,
                 EtablissementEnseignementSuperieur])
    AllDisjoint([PieceValide, PieceInvalide])
    AllDisjoint([NationaliteDroitCommun, NationaliteAccordBilateral])
    AllDisjoint([TitreDeSejourEnCours, AttestationInscription,
                 JustificatifRessources, JustificatifDomicile])

    # ---------------- Rôles (propriétés d'objet) ----------------
    class deposePar(Dossier >> Demandeur, FunctionalProperty): pass
    class contientPiece(Dossier >> PieceJustificative): pass
    class aNationalite(Demandeur >> Nationalite): pass
    class estInscritDans(Demandeur >> EtablissementEnseignementSuperieur): pass

    # ---------------- Attribut (propriété de données) ----------------
    class ressourcesMensuelles(Demandeur >> float, FunctionalProperty): pass

    # ---------------- Contraintes (⊑ avec un rôle) ----------------
    Dossier.is_a.append(deposePar.some(Demandeur))           # tout dossier est déposé par au moins un demandeur
    Demandeur.is_a.append(aNationalite.some(Nationalite))    # tout demandeur a au moins une nationalité
    Dossier.is_a.append(contientPiece.some(PieceJustificative))    # tout dossier contient au moins une pièce (ne rend aucune condition de DossierComplet triviale)

    # ---------------- Concepts définis (≡) ----------------
    class DemandeurRegimeGeneral(Demandeur):
        equivalent_to = [Demandeur & aNationalite.some(NationaliteDroitCommun)]
    class DemandeurRegimeParticulier(Demandeur):
        equivalent_to = [Demandeur & aNationalite.some(NationaliteAccordBilateral)]
    class DemandeurEligible(Demandeur):
        equivalent_to = [Demandeur
                         & estInscritDans.some(EtablissementEnseignementSuperieur)
                         & ressourcesMensuelles.some(ConstrainedDatatype(float, min_inclusive=615.0))]
    class DossierComplet(Dossier):
        equivalent_to = [Dossier
                         & contientPiece.some(TitreDeSejourEnCours)
                         & contientPiece.some(AttestationInscription)
                         & contientPiece.some(JustificatifRessources)
                         & contientPiece.some(JustificatifDomicile & PieceValide)]
    class DossierIncomplet(Dossier):
        equivalent_to = [Dossier & contientPiece.some(PieceInvalide)]
    class DossierAExaminer(Dossier):
        equivalent_to = [Dossier & deposePar.some(DemandeurRegimeParticulier)]
    class DossierProposeAccord(Dossier):
        equivalent_to = [DossierComplet
                         & deposePar.some(DemandeurEligible & DemandeurRegimeGeneral)]
    # Concept défini SANS être placé sous DossierAExaminer :
    # le raisonneur doit déduire l'inclusion DossierDemandeurAlgerien ⊑ DossierAExaminer.
    class DossierDemandeurAlgerien(Dossier):
        equivalent_to = [Dossier & deposePar.some(aNationalite.some(NationaliteAlgerienne))]

    # ---------------- Individus : un cas réaliste (5 dossiers) ----------------
    senegalaise = NationaliteDroitCommun("senegalaise")
    marocaine = NationaliteDroitCommun("marocaine")
    libanaise = NationaliteDroitCommun("libanaise")
    algerienne = NationaliteAlgerienne("algerienne")
    italienne = Nationalite("italienne")          # nationalité non répertoriée (ni droit commun, ni accord)
    univ_evry = EtablissementEnseignementSuperieur("universite_evry")

    def demandeur(nom, nat, ressources=None):
        d = Demandeur(nom, aNationalite=[nat], estInscritDans=[univ_evry])
        if ressources is not None:
            d.ressourcesMensuelles = float(ressources)
        return d

    def dossier(nom, dem, domicile_valide=True, sans=()):
        d = Dossier("dossier_" + nom, deposePar=dem)
        types = [("titre", TitreDeSejourEnCours), ("inscription", AttestationInscription),
                 ("ressources", JustificatifRessources), ("domicile", JustificatifDomicile)]
        for suffixe, classe in types:
            if suffixe in sans:
                continue
            piece = classe(f"{suffixe}_{nom}")
            if suffixe == "domicile":
                piece.is_a.append(PieceValide if domicile_valide else PieceInvalide)
            d.contientPiece.append(piece)
        return d

    amina = demandeur("amina", senegalaise, 700)
    karim = demandeur("karim", algerienne, 700)
    bilal = demandeur("bilal", marocaine, 650)
    chloe = demandeur("chloe", libanaise)                  # ressources non justifiées
    giulia = demandeur("giulia", italienne, 700)

    dossier_amina = dossier("amina", amina)                         # cas nominal
    dossier_karim = dossier("karim", karim)                         # régime particulier
    dossier_bilal = dossier("bilal", bilal, domicile_valide=False)  # justificatif périmé
    dossier_chloe = dossier("chloe", chloe, sans=("ressources",))   # pièce manquante
    dossier_giulia = dossier("giulia", giulia)                      # nationalité non répertoriée

    # ---------------- Libellés et commentaires ----------------
    textes = {
        Personne: ("Personne", "Toute personne physique."),
        Demandeur: ("Demandeur", "Étudiant étranger qui demande le renouvellement de son titre de séjour. Contrainte : Demandeur ⊑ ∃aNationalite.Nationalite."),
        Dossier: ("Dossier", "Demande de renouvellement déposée en préfecture. Contraintes : Dossier ⊑ ∃deposePar.Demandeur ; Dossier ⊑ ∃contientPiece.PieceJustificative."),
        PieceJustificative: ("Pièce justificative", "Document joint au dossier."),
        TitreDeSejourEnCours: ("Titre de séjour en cours", "Copie du titre à renouveler."),
        AttestationInscription: ("Attestation d'inscription", "Inscription dans un établissement d'enseignement supérieur."),
        JustificatifRessources: ("Justificatif de ressources", "Preuve des ressources mensuelles."),
        JustificatifDomicile: ("Justificatif de domicile", "Preuve d'adresse ; valide si elle date de moins de 6 mois."),
        PieceValide: ("Pièce valide", "Pièce conforme (date et contenu)."),
        PieceInvalide: ("Pièce invalide", "Pièce non conforme, par exemple périmée."),
        Nationalite: ("Nationalité", "Nationalité du demandeur."),
        NationaliteDroitCommun: ("Nationalité de droit commun", "Relève du régime général (CESEDA)."),
        NationaliteAccordBilateral: ("Nationalité sous accord bilatéral", "Relève d'un accord bilatéral avec la France."),
        NationaliteAlgerienne: ("Nationalité algérienne", "Accord franco-algérien du 27 décembre 1968."),
        EtablissementEnseignementSuperieur: ("Établissement d'enseignement supérieur", "Université ou école."),
        DemandeurRegimeGeneral: ("Demandeur au régime général", "≡ Demandeur ⊓ ∃aNationalite.NationaliteDroitCommun"),
        DemandeurRegimeParticulier: ("Demandeur au régime particulier", "≡ Demandeur ⊓ ∃aNationalite.NationaliteAccordBilateral"),
        DemandeurEligible: ("Demandeur éligible", "≡ Demandeur ⊓ ∃estInscritDans.Etablissement ⊓ ∃ressourcesMensuelles.[≥ 615]"),
        DossierComplet: ("Dossier complet", "≡ Dossier contenant les 4 pièces requises, dont un justificatif de domicile valide."),
        DossierIncomplet: ("Dossier incomplet", "≡ Dossier ⊓ ∃contientPiece.PieceInvalide"),
        DossierAExaminer: ("Dossier à examiner par un agent", "≡ Dossier ⊓ ∃deposePar.DemandeurRegimeParticulier"),
        DossierProposeAccord: ("Dossier proposé à l'accord", "≡ DossierComplet ⊓ ∃deposePar.(DemandeurEligible ⊓ DemandeurRegimeGeneral)"),
        DossierDemandeurAlgerien: ("Dossier d'un demandeur algérien", "≡ Dossier ⊓ ∃deposePar.∃aNationalite.NationaliteAlgerienne. Placé sous Dossier seulement : le raisonneur déduit qu'il est inclus dans DossierAExaminer."),
        deposePar: ("déposé par", "Relie un dossier à son demandeur (fonctionnelle)."),
        contientPiece: ("contient la pièce", "Relie un dossier à une pièce justificative."),
        aNationalite: ("a pour nationalité", "Relie un demandeur à sa nationalité."),
        estInscritDans: ("est inscrit dans", "Relie un demandeur à son établissement."),
        ressourcesMensuelles: ("ressources mensuelles", "Montant en euros par mois."),
    }
    for e, (l, c) in textes.items():
        doc(e, l, c)
    onto.metadata.comment = [locstr(
        "KRR — Groupe G3 (ATTAL Nour, FILALI Ahmed, MANIE Ayoub, ZOUAGHI Montassar). "
        "Ontologie de l'instruction des renouvellements de titre de séjour « étudiant ».", "fr")]

onto.save(file="G3_ontologie_titres_sejour.owl", format="rdfxml")

# ---------------- Vérification avec HermiT ----------------
with onto:
    sync_reasoner(infer_property_values=False, debug=0)

print("\nCLASSEMENT DES DOSSIERS ET DEMANDEURS")
for i in [amina, karim, bilal, chloe, giulia, dossier_amina, dossier_karim, dossier_bilal, dossier_chloe, dossier_giulia]:
    print(f"  {i.name}: {sorted(c.name for c in i.is_a if isinstance(c, ThingClass))}")
print("DossierDemandeurAlgerien ⊑", [c.name for c in DossierDemandeurAlgerien.is_a if isinstance(c, ThingClass)])
print("Incohérences :", list(default_world.inconsistent_classes()))
