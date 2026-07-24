# DEVELOPMENT_GUIDELINES.md
## Excel Anomaly Detector — Data Trust Platform
### Guide officiel de développement

> Ce document ne décrit ni les composants existants (voir `ARCHITECTURE.md`), ni la logique décisionnelle de la plateforme (voir `DECISION_FLOW.md`). Il décrit **comment** un composant doit être pensé, construit, revu et intégré, quel que soit le langage de programmation utilisé. Il s'adresse à toute personne — humaine ou automatisée — qui écrit du code pour cette plateforme.

---

# 1. Vision

**Le code est temporaire. L'architecture est durable.**

Une ligne de code sera réécrite, optimisée, remplacée — souvent en quelques mois. Une architecture bien conçue, elle, survit aux réécritures, aux changements d'équipe et aux changements de technologie. C'est elle qui détermine si, dans cinq ans, ajouter une fonctionnalité prendra une heure ou un mois.

Ce document part d'un principe simple : **chaque nouveau développement doit renforcer l'architecture, jamais la contourner.** Un raccourci qui fait gagner une heure aujourd'hui et qui introduit une ambiguïté de responsabilité coûtera toujours plus cher demain — en bugs, en incompréhension, en perte de confiance dans les résultats produits par la plateforme.

Le but de ce projet n'est pas de livrer des fonctionnalités le plus vite possible. Le but est de préserver, développement après développement, la qualité, la lisibilité et la fiabilité du système. Une plateforme de confiance des données ne peut pas elle-même être bâtie sur une architecture en laquelle on n'a plus confiance.

---

# 2. Philosophie de développement

| Principe | Signification dans ce projet |
|---|---|
| **Architecture First** | Aucune ligne de code n'est écrite avant que la responsabilité du composant ne soit définie et validée. L'architecture précède toujours l'implémentation, jamais l'inverse. |
| **Design Before Code** | Le "comment coder" ne se discute qu'après que le "quoi" et le "pourquoi" sont clairs et écrits noir sur blanc. Un design mal posé produit un code impossible à revoir sérieusement. |
| **Single Responsibility** | Un composant a une seule raison de changer. S'il en a deux, ce sont deux composants. |
| **Loose Coupling** | Un composant connaît le moins possible des détails internes des autres. Il dépend de ce qu'un composant produit, jamais de comment il le produit. |
| **High Cohesion** | Tout ce qui est à l'intérieur d'un composant sert la même responsabilité. Un composant cohérent se résume en une phrase, sans "et". |
| **Separation of Concerns** | Lire, décrire, analyser, valider, évaluer et communiquer sont des préoccupations distinctes ; aucune n'est mélangée à une autre dans un même composant (voir `DECISION_FLOW.md`, Section 3). |
| **Progressive Enrichment** | Un composant reçoit une information déjà établie et l'enrichit ; il ne repart jamais de zéro pour recalculer ce qu'un autre a déjà produit. |
| **Decision Driven Architecture** | Tout composant doit pouvoir justifier sa contribution à la fiabilité d'une décision finale. Un composant qui ne sert aucune décision, directement ou indirectement, ne devrait pas exister. |
| **Data before Business** | On observe et on décrit objectivement une donnée avant de la juger. On ne construit jamais une règle métier sur une donnée qu'on n'a pas d'abord correctement observée. |
| **Business before Decision** | On valide la cohérence métier avant de synthétiser une évaluation. Aucune décision ne s'appuie directement sur une donnée non validée. |

Ces principes ne sont pas des slogans : ils sont les critères sur lesquels chaque design et chaque revue de code doivent être évalués (voir Sections 6 et 9).

---

# 3. Workflow officiel de développement

Aucune implémentation ne commence sans avoir traversé les six premières étapes. Sauter une étape — même pour "gagner du temps" — est la cause la plus fréquente de dérive architecturale.

| Étape | Nom | Pourquoi elle existe |
|---|---|---|
| **1** | Identifier le problème | Un composant qui répond à un problème mal formulé résout le mauvais problème, même s'il est bien codé. |
| **2** | Définir la responsabilité unique | C'est la question la plus importante du processus : *à quelle question, et une seule, ce composant répond-il ?* Si la réponse contient "et", il faut la scinder avant de continuer. |
| **3** | Définir ce que le composant ne fera jamais | Une responsabilité n'est réellement fixée que lorsque ses limites sont explicites. C'est cette liste, plus que la liste des fonctionnalités, qui empêche la dérive future. |
| **4** | Définir les entrées | Un composant dont les entrées ne sont pas figées ne peut pas être testé de façon fiable ni réutilisé ailleurs. |
| **5** | Définir les sorties | La sortie est le contrat que les autres composants vont consommer. Elle doit être stable, prévisible et documentée avant d'être implémentée. |
| **6** | Valider l'architecture | Avant d'écrire du code, vérifier la cohérence avec `ARCHITECTURE.md` et `DECISION_FLOW.md` : à quel niveau appartient ce composant, ne duplique-t-il pas une responsabilité existante, ne crée-t-il pas de dépendance interdite. |
| **7** | Rédiger le prompt d'implémentation | Une spécification écrite, explicite et sans ambiguïté, force la clarté acquise aux étapes 2 à 6. Si le prompt est ambigu, c'est que le design ne l'était pas assez. |
| **8** | Implémenter | L'implémentation devient une simple traduction d'un design déjà validé — pas un lieu de décision d'architecture. |
| **9** | Faire la revue de code | Vérifier que l'implémentation respecte fidèlement ce qui a été défini aux étapes 2 à 7 (voir Section 9). |
| **10** | Stabiliser le composant | Une fois validé, le composant devient un contrat sur lequel d'autres vont s'appuyer. Il n'est plus modifié sans repasser par ce même processus, en commençant par l'étape 1. |

```
 1.Problème → 2.Responsabilité → 3.Limites → 4.Entrées → 5.Sorties
      → 6.Validation archi → 7.Prompt → 8.Implémentation
      → 9.Revue → 10.Stabilisation
```

**Aucune étape n'est optionnelle pour un nouveau composant.** Pour une correction locale sur un composant déjà stabilisé, seules les étapes 8 et 9 s'appliquent — à condition que la correction ne change ni la responsabilité, ni les entrées, ni les sorties définies aux étapes 2, 4 et 5.

---

# 4. Les responsabilités

Chaque composant du projet appartient à exactement l'un des types suivants. Le type détermine ce qu'un composant a le droit de faire — indépendamment de la couche métier qu'il sert.

| Type | Rôle | Analogie |
|---|---|---|
| **Loader** | Charge une donnée depuis une source externe ou déjà chargée, et la met à disposition sous une forme exploitable. Il ne transforme pas le contenu, il le rend accessible. | La porte d'entrée. |
| **Engine** | Orchestre. Il assemble des composants spécialisés dans un ordre précis, leur transmet la donnée, agrège leurs résultats. Il ne calcule jamais lui-même une statistique, une règle ou une décision. | Le chef d'orchestre. |
| **Profiler** | Calcule. Il produit des faits mesurés — des statistiques descriptives ou relationnelles — sur une donnée qu'on lui fournit, sans jamais juger si ces faits sont acceptables. | L'instrument de mesure. |
| **Rule** | Valide. Elle confronte une donnée à un critère précis, documenté et unique, et signale les écarts avec leur justification. Elle ne calcule jamais de statistique générale. | L'inspecteur. |
| **Assessment** | Synthétise. Il agrège et pondère des écarts déjà identifiés pour produire une évaluation globale de confiance ou de risque. Il ne détecte jamais de nouvel écart lui-même. | Le rapporteur d'audit. |
| **Generator** | Produit un livrable technique (fichier, export) à partir d'un résultat déjà établi. Il ne calcule, ne valide, ni ne réinterprète ce qu'il reçoit. | L'imprimante. |
| **Report** | Communique. Il met en forme un résultat déjà établi pour un lecteur humain. Il ne calcule rien : il rend lisible ce qui a déjà été décidé. | Le messager. |

**Un composant qui ne correspond clairement à aucun de ces types n'est pas prêt à être implémenté** — c'est un signal qu'il mélange probablement plusieurs responsabilités (retour à l'étape 2 du workflow).

---

# 5. Les interdictions

Ces interdictions sont absolues. Une justification métier "temporaire" ou "pour aller plus vite" ne les suspend jamais.

| Interdiction | Pourquoi |
|---|---|
| **Ne jamais mélanger plusieurs responsabilités dans un même composant** | Un composant à deux responsabilités change pour deux raisons différentes — ce qui rend chaque changement plus risqué et chaque revue plus longue, et finit toujours par se scinder de force, souvent dans l'urgence. |
| **Ne jamais recalculer une information déjà calculée** | Deux calculs indépendants du même fait finissent, tôt ou tard, par diverger. Le jour où ils divergent, plus personne ne sait lequel des deux résultats faire confiance — ce qui détruit l'objectif même de la plateforme. |
| **Ne jamais créer de dépendance circulaire** | Une dépendance circulaire rend impossible de comprendre, tester ou remplacer un composant isolément. Elle transforme l'architecture en un seul bloc indivisible. |
| **Ne jamais ajouter de logique métier dans un Profiler** | Un Profiler doit rester réutilisable par n'importe quelle règle future. Dès qu'il contient une règle métier, il devient couplé à un cas d'usage précis et perd sa généricité. |
| **Ne jamais produire des statistiques dans une Rule** | Une Rule existe pour signaler un écart précis, pas pour décrire l'ensemble des données. Mélanger les deux rend la règle plus lente à comprendre et plus difficile à faire évoluer isolément. |
| **Ne jamais produire des décisions dans un Profiler** | Le rôle d'un Profiler s'arrête à la mesure. Une décision implique un jugement de valeur qui appartient exclusivement aux couches Validation et Assessment. |
| **Ne jamais contourner les Engines** | Appeler directement un Profiler ou une Rule en sautant l'Engine qui les orchestre casse la séquence garantie par l'architecture et rend le comportement du système imprévisible d'un appel à l'autre. |
| **Ne jamais ajouter de dépendance vers une couche supérieure** | L'information circule dans un seul sens (voir `DECISION_FLOW.md`, règle fondamentale n°7). Une couche inférieure qui dépend d'une couche supérieure transforme la chaîne en cycle, et rend impossible tout audit fiable du flux d'information. |

---

# 6. Les critères de qualité

Avant qu'un composant ne soit considéré comme prêt à être fusionné dans le projet, il doit satisfaire chacun des critères suivants.

**Checklist de qualité :**

- [ ] **Responsabilité unique** — le composant se résume en une phrase, sans "et".
- [ ] **Lisibilité** — un développeur qui découvre le composant comprend son rôle sans avoir besoin d'explication orale.
- [ ] **Extensibilité** — une évolution prévisible de sa responsabilité ne nécessite pas de le réécrire entièrement.
- [ ] **Faible couplage** — il ne dépend que de ce qui lui est strictement nécessaire, jamais de détails internes d'un autre composant.
- [ ] **Respect de l'architecture** — il est positionné sans ambiguïté sur un seul niveau de `DECISION_FLOW.md` et correspond à un seul type défini en Section 4.
- [ ] **Tests possibles** — son comportement peut être vérifié à partir de ses seules entrées et sorties définies, sans dépendance cachée.
- [ ] **Réutilisabilité** — il ne contient aucune hypothèse propre à un seul cas d'usage qui l'empêcherait d'être réutilisé ailleurs dans la plateforme.
- [ ] **Documentation** — sa responsabilité, ses entrées, ses sorties et ses limites explicites sont documentées, pas seulement implicites dans le code.

**Un composant qui échoue sur un seul de ces critères n'est pas prêt.** Ce n'est jamais une question de "détail à corriger plus tard".

---

# 7. Les conventions de nommage

Le nom d'un composant doit annoncer son type (voir Section 4) sans ambiguïté. Un nom mal choisi trompe tous les développeurs qui viendront après.

| Suffixe | Signification | Exemple d'usage attendu |
|---|---|---|
| **`...Loader`** | Charge une donnée depuis une source. | Charger un classeur, une table, un flux. |
| **`...Engine`** | Orchestre un ensemble de composants spécialisés. | Coordonner l'exécution de plusieurs Profilers ou Rules. |
| **`...Profiler`** | Calcule des faits mesurés sur une donnée. | Produire des statistiques descriptives ou relationnelles. |
| **`...Rule`** | Valide un critère précis et signale les écarts. | Vérifier une condition métier ou technique unique. |
| **`...Assessment`** | Synthétise une évaluation globale à partir d'écarts déjà identifiés. | Agréger un niveau de risque ou de confiance. |
| **`...Generator`** | Produit un livrable technique à partir d'un résultat déjà établi. | Écrire un fichier de sortie. |
| **`...Report`** | Met en forme un résultat pour un lecteur humain. | Présenter une synthèse lisible. |
| **`...Manager`** | Gère le cycle de vie d'une ressource technique (création, accès concurrent, nettoyage). | Gérer un fichier temporaire, une connexion, une session. |
| **`...Registry`** | Centralise et expose la liste des composants disponibles d'un même type. | Lister les règles actives à exécuter. |
| **`...Factory`** | Construit une instance d'un composant selon un contexte donné, sans porter elle-même la logique métier de ce composant. | Choisir et instancier la bonne implémentation selon un paramètre. |
| **`...Util` / `...Utils`** | Regroupe des fonctions techniques indépendantes de tout état, sans responsabilité métier propre. | Conversion de format, calcul générique, aide technique partagée. |

**Un nom qui ne correspond à aucune de ces conventions doit être remis en question avant toute implémentation** : soit la convention doit être étendue explicitement dans ce document, soit le composant est mal conçu.

---

# 8. Gestion des évolutions

Avant d'ajouter le moindre composant, se poser les questions suivantes, **dans cet ordre** :

```
1. Existe-t-il deja un composant responsable de cette question ?
        │
        ├── OUI ──→ Reutiliser ce composant. Ne pas en creer un nouveau.
        │
        └── NON
              │
              ▼
2. Peut-on enrichir un composant existant sans casser sa responsabilite unique ?
        │
        ├── OUI ──→ Enrichir le composant existant (retour aux etapes 2 a 6
        │            du workflow officiel, Section 3, pour valider
        │            que la responsabilite reste unique apres enrichissement).
        │
        └── NON
              │
              ▼
3. La nouvelle fonctionnalite appartient-elle a une couche deja definie
   dans DECISION_FLOW.md ?
        │
        ├── OUI ──→ Creer un nouveau composant a ce niveau, en suivant
        │            le workflow officiel depuis l'etape 1.
        │
        └── NON ──→ Arret. Ceci est une decision d'architecture
                     (nouvelle couche, nouveau niveau). Elle doit
                     etre validee explicitement avant toute
                     implementation, et documentee dans
                     DECISION_FLOW.md et ARCHITECTURE.md.
```

Ce processus a un objectif unique : **s'assurer qu'un nouveau composant n'est jamais créé par réflexe**, mais uniquement lorsque aucune alternative ne préserve la responsabilité unique des composants existants.

---

# 9. Revue d'architecture

Avant toute Pull Request, l'auteur — et le relecteur — doivent pouvoir répondre positivement à chacune des questions suivantes.

**Checklist de revue d'architecture :**

- [ ] **Pourquoi ce composant existe-t-il ?** — la réponse est une phrase claire, pas une justification a posteriori.
- [ ] **Sa responsabilité est-elle unique ?** — elle se formule sans "et" (Section 2, Section 6).
- [ ] **Produit-il une information déjà calculée ailleurs ?** — si oui, la Pull Request doit être rejetée (Section 5).
- [ ] **Ajoute-t-il un nouveau couplage ?** — si oui, ce couplage est-il strictement nécessaire, et va-t-il dans le sens autorisé du flux d'information (Section 5) ?
- [ ] **Respecte-t-il `DECISION_FLOW.md` ?** — le composant est positionné sans ambiguïté sur un seul niveau, et ne produit aucune information appartenant à un autre niveau.
- [ ] **Respecte-t-il `ARCHITECTURE.md` ?** — le composant ne duplique ni ne contredit une responsabilité déjà figée dans ce document.
- [ ] **Explique-t-il clairement sa valeur ajoutée ?** — sa contribution à la fiabilité de la décision finale est identifiable, même indirectement.

**Une Pull Request qui ne peut pas répondre positivement à chacune de ces questions n'est pas prête à être fusionnée**, quelle que soit la qualité technique du code qu'elle contient.

---

# 10. Architecture Review Board

Toute évolution importante — celle qui touche à une responsabilité, à un niveau du flux décisionnel, ou à une dépendance entre couches — ne se décide pas au moment de coder. Elle passe d'abord par un point de validation explicite : l'**Architecture Review Board**.

Une évolution est "importante" dès qu'elle ne se limite pas à une correction locale sur un composant déjà stabilisé (voir Section 3, étape 10). Dans le doute, elle doit être traitée comme importante.

**Questions obligatoires avant toute évolution importante :**

- [ ] **Est-ce une nouvelle responsabilité ?** — une question à laquelle aucun composant existant ne répond aujourd'hui.
- [ ] **Est-ce une évolution d'une responsabilité existante ?** — un enrichissement d'un composant déjà en place, sans en changer la nature.
- [ ] **Cette évolution casse-t-elle `DECISION_FLOW.md` ?** — vérifier qu'elle ne fait pas remonter une information en amont de sa couche d'origine, et qu'elle ne fait pas produire à une couche une information appartenant à une autre.
- [ ] **Cette évolution casse-t-elle `ARCHITECTURE.md` ?** — vérifier qu'elle ne contredit ni ne duplique une responsabilité déjà figée pour un composant existant.
- [ ] **Cette évolution ajoute-t-elle un nouveau niveau ?** — un niveau absent des six niveaux définis dans `DECISION_FLOW.md`. Si oui, ce n'est plus une évolution de composant : c'est une évolution d'architecture, qui doit être documentée avant tout code.
- [ ] **Cette évolution change-t-elle le sens du flux ?** — vérifier qu'aucune dépendance nouvelle ne fait remonter de l'information d'une couche vers une couche qui la précède (voir Section 5, interdiction sur les dépendances vers une couche supérieure).

Si la réponse à l'une des quatre dernières questions est "oui", l'évolution n'est pas une simple implémentation : c'est une décision d'architecture. Elle doit être explicitement discutée et validée avant de poursuivre.

## Règle fondamentale

> **Aucune modification d'architecture n'est réalisée directement dans le code.**
> **Elle est d'abord validée dans la documentation. Puis implémentée.**

Cette règle est absolue et prioritaire sur toute pression de délai. Elle signifie concrètement que toute modification touchant une responsabilité, un niveau, ou une direction de flux doit d'abord être reflétée dans `ARCHITECTURE.md` et/ou `DECISION_FLOW.md` — **avant** que la moindre ligne de code correspondante ne soit écrite.

```
  Evolution importante identifiee
              │
              ▼
  Questions obligatoires (ci-dessus) repondues
              │
              ▼
  Documentation mise a jour
  (ARCHITECTURE.md / DECISION_FLOW.md)
              │
              ▼
  Implementation autorisee
```

Un code qui anticipe ou contourne cette validation crée une architecture "de fait", jamais documentée, jamais discutée — et c'est précisément ce mécanisme, répété au fil des mois, qui transforme une architecture claire en une dérive impossible à corriger sans tout réécrire. Cette règle unique est ce qui protège le projet de cette dérive.

---

# 11. Vision long terme

Le coût principal d'un projet logiciel n'est presque jamais son développement initial. C'est sa **maintenance** — les années pendant lesquelles il faudra le comprendre, le corriger, l'étendre, parfois par des personnes qui n'ont jamais participé à sa conception d'origine.

Toutes les règles de ce document poursuivent un seul objectif : faire en sorte que, dans plusieurs années, un nouvel ingénieur puisse :

- comprendre la responsabilité d'un composant sans avoir à lire tout son code ;
- ajouter une fonctionnalité sans craindre de casser une autre partie du système ;
- faire confiance à un résultat produit par la plateforme, parce que le chemin qui y mène est traçable, documenté, et exempt de calculs dupliqués ou contradictoires.

Un projet simple à maintenir n'est pas un projet où l'on a fait "moins" — c'est un projet où chaque décision de conception a été prise consciemment, documentée, et respectée dans la durée.

---

# 12. Conclusion

**Chaque nouvelle ligne de code doit rendre le système plus clair qu'avant.**

Ce n'est pas une contrainte qui ralentit le développement — c'est la condition qui permet à ce développement de continuer, année après année, sans que la plateforme ne s'effondre sous son propre poids. Une plateforme de confiance des données ne peut être digne de confiance que si l'architecture qui la porte l'est elle-même. C'est la responsabilité de chaque développeur, à chaque Pull Request, de préserver cette confiance.
