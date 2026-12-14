# KRR — Groupe G3 — Instruction explicable des titres de séjour

**Aide à l'instruction explicable des demandes de renouvellement de titre de séjour « étudiant » en préfecture.**
Projet du module *Knowledge Representation and Reasoning*, MSc 2 Intelligence Artificielle, ECE Paris (2026-2027).

Membres : ATTAL Nour, FILALI Ahmed, MANIE Ayoub, ZOUAGHI Montassar.

Le système aide un agent de préfecture à instruire une demande de renouvellement : il détecte les pièces manquantes ou invalides, évalue les conditions (statut d'étudiant, ressources ≥ 615 €/mois, délais, régime) et recommande une suite — demande de pièces, proposition d'accord ou examen par un agent — en expliquant chaque recommandation. **Le système propose, l'agent décide : aucun refus n'est automatique.**

## Contenu du dépôt

| Dossier | Fichier | Rôle |
|---|---|---|
| `regles/` | `moteur_titres_sejour.py` | 23 règles Datalog, moteur de chaînage avant, 8 dossiers de test, trace et explication (« pourquoi ? ») |
| `regles/` | `trace_execution.txt` | Sortie complète du programme |
| `ontologie/` | `G3_ontologie_titres_sejour.owl` | Ontologie OWL 2 (RDF/XML), à ouvrir dans Protégé |
| `ontologie/` | `G3_ontologie_titres_sejour.ttl` | Même ontologie, exportée depuis Protégé en Turtle (391 triplets, dont 78 triplets d'instances) |
| `ontologie/` | `construire_ontologie.py` | Script qui génère l'ontologie et la vérifie avec HermiT (owlready2) |
| `notebook/` | `G3_SPARQL_inference.ipynb` | Colab : 3 requêtes SPARQL, démonstration de l'inférence (RDFS, OWL RL), filet de sécurité |
| `docs/` | `G3_Rapport_KRR.pdf`, `G3_KRR_diapositives.pdf` | Rapport (12 pages) et diapositives de la soutenance |
| `captures/` | `*.png` | Captures de Protégé après raisonnement (HermiT), dont une pièce individuelle (`domicile_bilal`) |

## Lancer

**Moteur de règles** (Python 3, aucune bibliothèque externe) :

```bash
python3 regles/moteur_titres_sejour.py
```

**Ontologie** : ouvrir `ontologie/G3_ontologie_titres_sejour.owl` dans Protégé 5.6, puis *Reasoner > HermiT > Start reasoner*. Vue *Inferred* : `DossierDemandeurAlgerien` est classé sous `DossierAExaminer` ; `dossier_amina` est classé `DossierProposeAccord`.

**Requêtes SPARQL** : ouvrir `notebook/G3_SPARQL_inference.ipynb` dans Google Colab, *Exécution > Tout exécuter*, et téléverser `G3_ontologie_titres_sejour.ttl` quand le bouton apparaît. En local :

```bash
pip install rdflib owlrl jupyter
cd notebook && jupyter notebook G3_SPARQL_inference.ipynb
```

## Résultats attendus

| Dossier | Cas | Règles (Python) | Ontologie (HermiT) | SPARQL + OWL RL |
|---|---|---|---|---|
| amina | cas nominal | proposition d'accord | DossierProposeAccord | sans suite (limite OWL RL) → agent |
| bilal | justificatif de domicile périmé | pièces complémentaires | DossierIncomplet | pièces complémentaires |
| chloe | ressources non justifiées | pièces + examen par un agent | non classé (monde ouvert) | pièce manquante détectée ; → agent |
| karim | nationalité algérienne | examen par un agent | DossierAExaminer (déduit) | examen par un agent |
| giulia | nationalité non répertoriée | examen par un agent (R23) | non classé | → agent (filet de sécurité) |

La démonstration de l'inférence : `SELECT ?n WHERE { ?n rdf:type ts:NationaliteAccordBilateral }` (toutes les nationalités sous accord bilatéral) renvoie **0 ligne sans inférence, `algerienne` avec RDFS** ; `?x rdf:type ts:Personne` renvoie 0 ligne, puis les 5 demandeurs ; `?d rdf:type ts:DossierAExaminer` renvoie **0 ligne sans inférence et avec RDFS, `dossier_karim` avec OWL RL**.

## Sources

Règles simplifiées à partir de [service-public.fr — renouvellement du titre de séjour étudiant](https://www.service-public.fr/particuliers/vosdroits/F17279) et des notices de préfecture. Données fictives. Le système n'est pas un conseil juridique.
