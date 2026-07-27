# DECISION_FLOW.md
## Excel Anomaly Detector — Data Trust Platform
### La constitution décisionnelle de la plateforme

> Ce document ne décrit ni code, ni classes, ni langage de programmation. Il décrit **le raisonnement** de la plateforme : comment une donnée brute devient une décision métier fiable. `ARCHITECTURE.md` documente *qui fait quoi* dans le code ; ce document documente *pourquoi* et *dans quel ordre* l'information doit circuler pour produire de la confiance. Les deux documents sont complémentaires et doivent être lus ensemble.

---

# 1. Vision

## 1.1 Ce que nous construisons

"Excel Anomaly Detector" n'est pas un outil qui repère des cellules suspectes dans un tableur. C'est une **plateforme de confiance des données** (*Data Trust Platform*) dont la mission est de transformer des données brutes, hétérogènes et non vérifiées, en **décisions métier fiables**.

Détecter une anomalie n'est jamais une fin en soi. Une anomalie n'a de valeur que si elle change une décision : accepter ou rejeter un dossier KYC, escalader un cas à la conformité, bloquer un compte, prioriser un audit. La plateforme existe pour servir ce dernier maillon — la décision — et tout ce qui est construit en amont n'a de sens que s'il y contribue.

## 1.2 La chaîne de valeur

```
    DATA            →      INFORMATION       →      KNOWLEDGE        →      ASSESSMENT        →      DECISION
(donnée brute)          (donnée organisée         (donnée mise en          (donnée jugée          (donnée transformée
                          et décrite)                perspective              par rapport à           en action)
                                                      et mise en relation)     une norme métier)
```

- **Data** : ce qui existe dans le fichier source, tel quel, sans interprétation.
- **Information** : la donnée une fois observée, décrite, structurée — on sait *ce qu'elle contient*, pas encore si elle est correcte.
- **Knowledge** : l'information une fois mise en relation — cohérence entre colonnes, entre feuilles, entre entités — on comprend *comment elle se comporte*.
- **Assessment** : la connaissance confrontée à une norme métier — on sait *si elle est acceptable*.
- **Decision** : l'évaluation traduite en action ou en recommandation pour un humain ou un système aval.

Chaque flèche de ce schéma représente un **enrichissement**, jamais une perte. On ne revient jamais en arrière, et on ne saute jamais une étape : une décision qui s'appuierait directement sur la donnée brute, sans être passée par l'observation, l'analyse et la validation, ne serait pas une décision fiable — ce serait un pari.

---

# 2. Decision Flow

La chaîne de valeur se traduit en six niveaux opérationnels. Chaque niveau a une seule mission, répond à une seule question, et ne doit jamais empiéter sur la mission d'un autre niveau.

## Level 1 — Data Acquisition

| | |
|---|---|
| **Mission** | Obtenir la donnée source telle qu'elle existe, sans l'altérer ni l'interpréter. |
| **Question métier résolue** | *"Quelle donnée avons-nous reçue ?"* |
| **Entrées** | Un fichier ou une source externe (Excel, CSV, base de données, API...). |
| **Traitements** | Lecture, ouverture, chargement en mémoire sous une forme exploitable. |
| **Sorties** | Une donnée brute, structurée uniquement au sens technique (tableau, lignes, colonnes). |
| **Valeur ajoutée** | Rend la donnée accessible et exploitable par les couches suivantes, indépendamment de son format ou de son origine d'origine. |
| **Ne doit jamais faire** | Interpréter la donnée, la juger, la transformer, la corriger, produire une statistique, détecter une anomalie. |

## Level 2 — Observation

| | |
|---|---|
| **Mission** | Décrire objectivement ce que contient la donnée, sans porter de jugement. |
| **Question métier résolue** | *"Que contient cette donnée ?"* |
| **Entrées** | La donnée brute produite par Level 1. |
| **Traitements** | Description structurelle (dimensions, colonnes présentes, types) et statistique descriptive (volumétrie, valeurs manquantes, valeurs distinctes, valeurs fréquentes, plages de valeurs). |
| **Sorties** | Un profil factuel de la donnée — un ensemble de faits mesurés, pas d'opinions. |
| **Valeur ajoutée** | Donne une visibilité complète et immédiate sur le contenu réel des données, avant toute analyse métier. C'est le socle sur lequel toute décision ultérieure pourra s'appuyer et se justifier. |
| **Ne doit jamais faire** | Dire si une valeur est correcte ou incorrecte, appliquer une règle métier, comparer à une norme, détecter une anomalie, calculer un score. |

## Level 3 — Analysis

| | |
|---|---|
| **Mission** | Mettre les faits observés en relation pour révéler des comportements, des tendances et des dépendances. |
| **Question métier résolue** | *"Comment cette donnée se comporte-t-elle, et comment ses différentes parties se relient-elles entre elles ?"* |
| **Entrées** | Le profil factuel produit par Level 2. |
| **Traitements** | Analyse d'unicité, de complétude, de cardinalité entre identifiants, de cohérence temporelle, de répartition des valeurs de domaine. |
| **Sorties** | Une connaissance structurée : des indicateurs qui révèlent la qualité intrinsèque et les relations internes des données. |
| **Valeur ajoutée** | Transforme des faits isolés en une compréhension d'ensemble : on ne regarde plus une colonne, on regarde un système de données cohérent (ou non). |
| **Ne doit jamais faire** | Décider qu'une donnée est valide ou invalide au regard d'une politique métier, produire une alerte, produire une recommandation. |

## Level 4 — Validation

| | |
|---|---|
| **Mission** | Confronter la donnée à des règles explicites — techniques et métier — pour identifier les écarts. |
| **Question métier résolue** | *"Cette donnée respecte-t-elle les règles que nous nous sommes fixées ?"* |
| **Entrées** | La donnée et la connaissance produites par les niveaux précédents. |
| **Traitements** | Application de règles de qualité de données (formats, valeurs manquantes) et de règles de cohérence métier (KYC, cohérence temporelle, cohérence référentielle). |
| **Sorties** | Une liste d'écarts identifiés, chacun rattaché à une règle précise, une sévérité, et une justification. |
| **Valeur ajoutée** | Rend les écarts explicites, traçables et reproductibles. Une règle documentée peut être auditée, contestée, améliorée — contrairement à un jugement implicite. |
| **Ne doit jamais faire** | Inventer une règle non documentée, corriger silencieusement la donnée, prioriser les écarts entre eux, décider d'une action. |

## Level 5 — Assessment

| | |
|---|---|
| **Mission** | Agréger et pondérer les écarts identifiés pour produire une évaluation globale de la fiabilité des données. |
| **Question métier résolue** | *"Dans quelle mesure pouvons-nous faire confiance à ce jeu de données, ou à cette entité ?"* |
| **Entrées** | L'ensemble des écarts produits par Level 4, replacés dans le contexte de la connaissance produite par Level 3. |
| **Traitements** | Pondération par sévérité, agrégation par entité / feuille / domaine, calcul d'indicateurs de confiance et de risque. |
| **Sorties** | Une évaluation synthétique — un niveau de risque, un score de confiance, une catégorisation de criticité. |
| **Valeur ajoutée** | Passe d'une liste d'anomalies technique à une lecture managériale : on sait où concentrer l'attention et l'effort. |
| **Ne doit jamais faire** | Détecter de nouvelles anomalies, appliquer de nouvelles règles, décider unilatéralement d'une action opérationnelle sans validation humaine lorsque celle-ci est requise. |

## Level 6 — Decision

| | |
|---|---|
| **Mission** | Traduire l'évaluation en une communication claire et actionnable pour un décideur humain ou un système aval. |
| **Question métier résolue** | *"Que devons-nous faire, et pouvons-nous le justifier ?"* |
| **Entrées** | L'évaluation synthétique produite par Level 5, et l'ensemble des preuves accumulées par les niveaux précédents. |
| **Traitements** | Mise en forme, priorisation, structuration en rapport ou en recommandation, préparation de la traçabilité d'audit. |
| **Sorties** | Un livrable destiné à la décision : rapport d'audit, tableau de bord, alerte, recommandation. |
| **Valeur ajoutée** | C'est le seul niveau qui produit une valeur directement consommable par un humain non technique. C'est la raison d'être de tout ce qui précède. |
| **Ne doit jamais faire** | Introduire une information ou un calcul qui n'a pas été produit par un niveau antérieur. Un rapport ne calcule rien : il communique ce qui a déjà été établi. |

---

# 3. Architecture des Engines

## 3.1 Les familles

| Famille | Rôle dans la chaîne de valeur |
|---|---|
| **Acquisition** | Level 1 — obtenir la donnée source. |
| **Workbook** | Level 2 — décrire la structure et le contenu de la donnée. |
| **Audit** | Level 3 — analyser les relations et comportements internes de la donnée. |
| **Quality** | Level 4 (volet technique) — valider la conformité formelle des données. |
| **Validation** | Level 4 (volet métier) — valider la cohérence fonctionnelle des données. |
| **Assessment** | Level 5 — agréger et pondérer pour produire une évaluation globale. |
| **Reporting** | Level 6 — communiquer la décision. |

## 3.2 Les rôles archétypaux

Quatre rôles reviennent à travers toutes les familles. Un composant donné joue toujours un seul de ces rôles — jamais deux à la fois.

| Rôle | Ce qu'il fait | Ce qu'il ne fait jamais |
|---|---|---|
| **Engine** | Orchestre. Il assemble des composants spécialisés, transmet la donnée d'une étape à l'autre, agrège leurs résultats. | Il ne calcule jamais lui-même une statistique, une règle ou un score : il délègue. |
| **Profiler** | Calcule. Il produit des faits mesurés, des statistiques descriptives ou relationnelles, sur une donnée qu'on lui fournit. | Il ne juge jamais si un fait est acceptable : il le mesure et le rapporte tel quel. |
| **Rule** | Valide. Elle confronte la donnée à un critère métier ou technique précis et documenté, et signale les écarts. | Elle ne calcule jamais de statistique générale, et ne décide jamais d'une action : elle constate un écart. |
| **Generator** | Communique. Il transforme un résultat déjà établi en un livrable lisible et exploitable par un humain. | Il ne calcule, ne valide et ne réinterprète jamais l'information qu'il reçoit. |

Cette distinction est la colonne vertébrale de toute la plateforme : **un Engine ne pense pas, un Profiler ne juge pas, une Rule ne résume pas, un Generator ne calcule pas.**

---

# 4. Les règles fondamentales

Ces principes s'appliquent pendant toute la vie du projet, quelle que soit la technologie utilisée pour les implémenter.

1. **Une couche répond à une seule question.**
   Dès qu'une couche commence à répondre à deux questions différentes (ex. "que contient la donnée" *et* "est-elle acceptable"), elle doit être scindée. Une couche ambiguë produit une plateforme impossible à faire évoluer sans tout casser.

2. **Une information ne doit être calculée qu'une seule fois.**
   Si un comptage, une statistique ou une classification existe déjà quelque part dans le flux, aucune couche en aval n'a le droit de la recalculer à sa manière. Elle la réutilise. Le recalcul silencieux est la première cause de divergence entre deux rapports censés dire la même chose.

3. **Un Engine orchestre.**
   Sa valeur est dans l'assemblage et la séquence, pas dans le contenu du calcul.

4. **Un Profiler calcule.**
   Sa valeur est dans la mesure factuelle, jamais dans le jugement.

5. **Une Rule valide.**
   Sa valeur est dans la clarté et la traçabilité du critère appliqué, jamais dans l'exhaustivité statistique.

6. **Un Report communique.**
   Sa valeur est dans la lisibilité et la fidélité à ce qui a été établi en amont, jamais dans le calcul.

7. **Une couche ne dépend jamais d'une couche située après elle.**
   L'information circule dans un seul sens, de la donnée vers la décision. Si Level 2 avait besoin d'un résultat de Level 4 pour fonctionner, le flux ne serait plus une chaîne de confiance mais un cycle impossible à auditer.

8. **Une couche ne doit jamais produire une information appartenant à une autre couche.**
   Un composant d'Observation qui commence à juger, ou un composant de Reporting qui commence à recalculer une statistique, viole la frontière entre les niveaux. Cette violation n'est jamais anodine : c'est elle qui, avec le temps, transforme une architecture claire en un système où plus personne ne sait où chercher la source d'une information.

---

# 5. Flux complet de la plateforme

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  SOURCES                                                                      │
│  Excel  ·  CSV  ·  Parquet  ·  SQL Server  ·  Oracle  ·  PostgreSQL  ·  API   │
│  ·  SAP  ·  Salesforce                                                        │
└───────────────────────────────────┬────────────────────────────────────────--┘
                                     │
                                     ▼
                        ┌─────────────────────────┐
                        │ LEVEL 1 · ACQUISITION    │   DATA
                        │ Obtenir la donnee source │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌─────────────────────────┐
                        │ LEVEL 2 · OBSERVATION    │   INFORMATION
                        │ Decrire ce qu'elle       │
                        │ contient                 │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌─────────────────────────┐
                        │ LEVEL 3 · ANALYSIS       │   KNOWLEDGE
                        │ Relier, comparer,        │
                        │ comprendre le            │
                        │ comportement             │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌─────────────────────────┐
                        │ LEVEL 4 · VALIDATION     │
                        │ Confronter aux regles    │
                        │ techniques et metier     │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌─────────────────────────┐
                        │ LEVEL 5 · ASSESSMENT     │   ASSESSMENT
                        │ Agreger, ponderer,       │
                        │ evaluer la confiance     │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌─────────────────────────┐
                        │ LEVEL 6 · DECISION       │   DECISION
                        │ Communiquer, prioriser,  │
                        │ recommander              │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌─────────────────────────┐
                        │   EXECUTIVE REPORT        │
                        │   Rapport d'audit ·        │
                        │   Tableau de bord ·        │
                        │   Alerte · Recommandation  │
                        └─────────────────────────┘
```

À chaque flèche, l'information s'enrichit ; elle ne se substitue jamais à ce qui a été produit avant elle. Le rapport final ne contient rien qui n'ait été établi, tracé et justifié par un niveau antérieur.

---

# 6. Vision long terme

L'architecture décrite dans ce document est **indépendante de la source de données**. Le Level 1 (Acquisition) est la seule couche qui connaît le format d'origine de la donnée. Tous les niveaux suivants — Observation, Analysis, Validation, Assessment, Decision — raisonnent sur une représentation logique uniforme, quelle que soit l'origine réelle de la donnée.

Concrètement, cela signifie que la plateforme pourra demain ingérer :

| Source | Statut |
|---|---|
| Excel | Supporté aujourd'hui |
| CSV | Extension naturelle de Level 1 |
| Parquet | Extension naturelle de Level 1 |
| SQL Server | Extension naturelle de Level 1 |
| Oracle | Extension naturelle de Level 1 |
| PostgreSQL | Extension naturelle de Level 1 |
| API | Extension naturelle de Level 1 |
| SAP | Extension naturelle de Level 1 |
| Salesforce | Extension naturelle de Level 1 |

...**sans qu'aucune ligne de raisonnement des Levels 2 à 6 n'ait besoin d'être repensée.** C'est la preuve ultime que l'architecture est saine : le jour où l'on branchera une nouvelle source, la question ne sera jamais *"comment adapter l'analyse ?"* mais uniquement *"comment lire cette source ?"*.

C'est ce découplage qui transforme un outil d'audit Excel en une véritable plateforme de confiance des données, applicable à n'importe quel système d'information d'entreprise.

---

# 7. Intelligence de constat et restitution

Les résultats de validation peuvent être exposés comme des `Finding` immuables. Un constat porte une priorité, une confiance, un impact métier, une recommandation et les références nécessaires à sa traçabilité. Cette représentation enrichit un résultat de règle déjà établi; elle ne relance ni la règle ni un calcul de détection.

La corrélation regroupe uniquement des constats compatibles sur la base de clés, tags ou liens explicitement présents dans leurs métadonnées. Elle ne crée pas de nouvelle anomalie. L'évaluation exécutive agrège ensuite les constats fournis afin de présenter un score, un statut, des priorités, des risques et des actions.

```text
RuleResult -> Finding -> CorrelationEngine -> ExecutiveAssessment -> Reporting
```

La restitution demeure un consommateur: elle affiche les findings et une éventuelle `ExecutiveAssessment` fournis par l'appelant, sans recalculer de score ou de corrélation.

# 8. Cadre de règles et catalogue

`RuleMetadata` rend la gouvernance des règles explicite: identifiant, version, catégorie, sévérité, description, recommandation, tags, propriétaire et statut d'activation. Le registre reste la source des règles actives; `RuleCatalog` en fournit une lecture triée, filtrable et exportable.

Le catalogue est descriptif et read-only. Il ne modifie pas les algorithmes de règle, l'ordre d'exécution ou les données. De même, l'indicateur de visibilité de rapport ne désactive pas une règle: une règle peut être exécutée tout en restant absente de l'export.

# 7. Principes de conception

| Principe | Ce qu'il signifie ici |
|---|---|
| **Single Responsibility Principle** | Chaque couche, chaque famille, chaque rôle répond à une seule question. Voir Section 4, règle 1. |
| **Separation of Concerns** | La lecture de la donnée, sa description, son analyse, sa validation, son évaluation et sa communication sont six préoccupations distinctes qui ne se mélangent jamais dans un même composant. |
| **No duplicated computation** | Un fait mesuré une fois est un fait acquis. Toute couche en aval le consulte, aucune ne le recalcule. Voir Section 4, règle 2. |
| **Progressive enrichment of information** | L'information ne fait que s'enrichir en descendant le flux (Data → Information → Knowledge → Assessment → Decision) ; elle n'est jamais appauvrie, jamais recalculée depuis zéro. |
| **Decision driven architecture** | Chaque couche existe parce qu'elle contribue, directement ou indirectement, à la fiabilité de la décision finale. Une couche qui ne contribue à rien de décisionnel n'a pas sa place dans la plateforme. |
| **Data before business** | On ne peut pas juger une donnée qu'on n'a pas d'abord observée objectivement. L'Observation précède toujours la Validation. |
| **Information before decision** | On ne peut pas décider sans avoir traversé l'intégralité de la chaîne de valeur. Aucun raccourci n'est toléré entre la donnée brute et la décision. |

---

# 8. Conclusion

Une plateforme d'audit ne vaut pas par le nombre d'anomalies qu'elle détecte, mais par le niveau de confiance qu'elle permet de placer dans une décision. Détecter sans structurer produit du bruit ; structurer sans décider produit de la paperasse. La valeur n'existe qu'au bout de la chaîne complète — quand une donnée brute, longtemps opaque, devient une décision qu'un humain peut prendre, justifier et défendre.

Ce document est la constitution de cette chaîne. Chaque nouveau composant, chaque nouvelle règle, chaque nouvelle source de données devra pouvoir se situer sans ambiguïté sur l'un des six niveaux décrits ici, et respecter les frontières qui les séparent. C'est cette discipline — plus que n'importe quelle technologie — qui fera de cette plateforme un outil dans lequel une entreprise peut, année après année, placer sa confiance.
