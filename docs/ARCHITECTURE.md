# ARCHITECTURE.md
## Excel Anomaly Detector — Référence officielle des responsabilités

Ce document fige les responsabilités de chaque composant du projet. Il fait autorité pour toute évolution future. Toute tâche confiée à l'Implementation Engineer doit être cohérente avec ce document ; en cas de contradiction entre une demande et ce document, l'Implementation Engineer doit s'arrêter et signaler l'écart plutôt que de trancher lui-même.

---

## 1. Vue d'ensemble du pipeline

```
ExcelLoader (lecture du fichier .xlsx)
    ↓
WorkbookLoader (construction du Dict[str, pl.DataFrame])
    ↓
    ├──→ WorkbookEngine     (métadonnées structurelles du Workbook)
    ├──→ WorkbookProfiler   (profil statistique générique du Workbook)
    └──→ AuditEngine        (profil d'audit métier du Workbook)
              ├── IdentifierProfiler
              ├── DateProfiler
              ├── DomainProfiler
              └── RelationshipProfiler

RuleEngine (exécution des Single Sheet Rules / Business Rules, par feuille)
    ↓
ReportGenerator (génération du rapport d'audit .xlsx)
```

`WorkbookEngine`, `WorkbookProfiler` et `AuditEngine` sont trois consommateurs **indépendants** du même `Dict[str, pl.DataFrame]` produit par `WorkbookLoader`. Ils ne dépendent pas les uns des autres et ne s'appellent pas entre eux.

`RuleEngine` (Single Sheet Rules et Business Rules) fonctionne sur une feuille à la fois (`DataFrame` unique + `_row_id`) et est déclenché indépendamment de la logique Workbook, depuis `main.py`.

---

## 2. Composants gelés (frozen)

Ces composants sont définitifs. Ils ne doivent **jamais** être modifiés sans autorisation explicite du Lead Developer / Software Architect.

| Composant | Rôle |
|---|---|
| `Rule` | Classe de base des règles (Single Sheet + Business Rules). Définit le contrat `_analyze(df) -> pl.DataFrame` et expose `_exclude_fully_empty_rows()`. |
| `RuleEngine` | Exécute un ensemble de `Rule` sur un `DataFrame` (une feuille), produit un `RuleEngineReport`. |
| `RuleResult` | Résultat d'exécution d'une règle unique (nom, sévérité, lignes détectées, durée). |
| `RuleEngineReport` | Agrégat des `RuleResult` + erreurs pour une exécution de `RuleEngine`. |
| `ReportGenerator` | Génère le fichier `Audit_Report.xlsx` à partir d'un `RuleEngineReport`. |
| `Registry` | Registre des règles actives (`get_active_rules()`). |
| `ExcelLoader` | Lecture d'un fichier Excel : ouverture, `get_sheet_names()`, `get_info(sheet)`, `close()`. Unique responsable de la lecture physique du fichier. |
| `ExcelDataSource` | Wrapper autour d'`ExcelLoader` : `get_dataframe(sheet_name)` retourne le `DataFrame` d'une feuille donnée. |
| `TempFileManager` | Gestion du fichier temporaire uploadé côté Streamlit (écriture disque, détection de nouveau fichier, nettoyage). |

**Aucun de ces composants ne doit lire directement un fichier Excel en dehors d'`ExcelLoader`, ni construire d'index/profil/rapport en dehors de leur rôle défini ci-dessus.**

---

## 3. Composants Workbook (infrastructure)

### 3.1 `WorkbookLoader` (`workbook/workbook_loader.py`)
- **Responsabilité unique** : construire le Workbook logique — `Dict[str, pl.DataFrame]` — à partir d'un `ExcelLoader` déjà ouvert, en orchestrant `get_sheet_names()` et `ExcelDataSource(loader).get_dataframe(sheet)`.
- **Ne fait jamais** : lecture directe de fichier, transformation des données, logique métier, détection d'anomalie.
- **API** : `WorkbookLoader.load(loader: ExcelLoader) -> Dict[str, pl.DataFrame]` (méthode statique).

### 3.2 `WorkbookEngine` (`workbook/workbook_engine.py`)
- **Répond à la question** : *"Comment ce Workbook est-il structuré ?"*
- **Responsabilité unique** : construire les métadonnées structurelles du Workbook — nombre de feuilles, nombre de lignes par feuille, nombre total de lignes, colonnes par feuille, colonnes communes, colonnes spécifiques.
- **Ne fait jamais** : statistiques sur le contenu des colonnes (valeurs, nulls, distincts...), détection d'anomalie, audit métier.
- **API** : `WorkbookEngine(sheets).build_metadata() -> Dict[str, Any]`.

### 3.3 `WorkbookProfiler` (`profiler/workbook_profiler.py`)
- **Répond à la question** : *"Que contient ce Workbook ?"* (profil générique, colonne par colonne)
- **Responsabilité unique** : construire le profil statistique générique du Workbook, feuille par feuille puis colonne par colonne : `dtype`, `null_count`, `empty_string_count`, `distinct_count`, `top_5_values`, et pour les colonnes numériques `min`/`max`/`mean`, pour les colonnes temporelles `min_date`/`max_date`.
- **Ne fait jamais** : audit des colonnes identifiantes (unicité, complétude), audit des relations entre colonnes, détection d'anomalie, calcul de score, décision métier. **Ce périmètre appartient exclusivement à `AuditEngine` et à ses profilers spécialisés (section 4).**
- **Ne doit jamais dupliquer ou remplacer le rôle d'`AuditEngine`.**
- **API** : `WorkbookProfiler(sheets).build_profile() -> Dict[str, Any]`.

> **Clarification actée (2024, décision Software Architect)** : une demande antérieure a proposé de transformer `WorkbookProfiler` en orchestrateur de `IdentifierProfiler` / `DateProfiler` / `DomainProfiler` / `RelationshipProfiler`. Cette responsabilité est **incorrecte** pour `WorkbookProfiler` — elle appartient à `AuditEngine`, qui remplit déjà ce rôle. `WorkbookProfiler` conserve son périmètre de profil générique. Aucun doublon d'orchestration ne doit être introduit entre `WorkbookProfiler` et `AuditEngine`.

---

## 4. Composants Audit (métier, mais non-détection)

Ces composants **profilent** les données sous l'angle qualité/audit KYC, mais ne **détectent aucune anomalie** et ne portent **aucun jugement** ("bon"/"mauvais"). Ils répondent à des questions factuelles quantifiées, pas à des questions de conformité.

### 4.1 `IdentifierProfiler` (`audit/identifier_profiler.py`)
- Profile les colonnes identifiantes (`MSISDN`, `USER_CODE`, `EXTERNAL_CODE`, `ID_NO`, `REFERENCE_ID`) : `null_count`, `empty_count`, `distinct_count`, `duplicate_count`, `uniqueness_percent`, `completeness_percent`.

### 4.2 `DateProfiler` (`audit/date_profiler.py`)
- Profile les colonnes de dates (`CREATED_ON`, `MODIFIED_ON`, `ID_ISSUE_DATE`, `ID_EXPIRY_DATE`) : `null_count`, `completeness_percent`, `min_date`, `max_date`.

### 4.3 `DomainProfiler` (`audit/domain_profiler.py`)
- Profile les colonnes de domaine métier (`STATUS`, `SUB_STATUS`, `ID_TYPE`, `ACCOUNT_TYPE`, `CHANNEL`) : `distinct_count`, `observed_values`.

### 4.4 `RelationshipProfiler` (`audit/relationship_profiler.py`)
- Profile la cardinalité des relations entre colonnes identifiantes (ex. `MSISDN` ↔ `USER_CODE`) : `distinct_pairs`, `one_to_one_count`, `one_to_many_count`, `many_to_one_count`, `many_to_many_count`.

### 4.5 `AuditEngine` (`audit/audit_engine.py`)
- **Répond à la question** : *"Quel est le profil d'audit métier de ce Workbook ?"*
- **Responsabilité unique** : orchestrer les quatre profilers ci-dessus et agréger leurs résultats dans un dictionnaire unique :
  ```python
  {
      "identifier": ...,
      "date": ...,
      "domain": ...,
      "relationship": ...,
  }
  ```
- **Ne fait aucun calcul propre** au-delà de l'appel aux profilers existants.
- **C'est le seul orchestrateur autorisé de `IdentifierProfiler` / `DateProfiler` / `DomainProfiler` / `RelationshipProfiler`.**
- **API** : `AuditEngine(sheets).run() -> Dict[str, Any]`.

---

## 5. Composants de règles (détection d'anomalies)

Ces composants sont les seuls autorisés à **détecter des anomalies** et à produire des `_missing_columns` / `_invalid_reason` / `_business_reason`.

| Fichier | Règles | Portée |
|---|---|---|
| `rules/null_rules.py` | `MissingValues` | Data Quality — valeurs manquantes sur colonnes critiques (config YAML) |
| `rules/msisdn_rules.py` | `InvalidMSISDN` | Data Quality — format des colonnes MSISDN |
| `rules/id_rules.py` | `InvalidID` | Data Quality — format de `ID_NO` |
| `rules/business_rules.py` | `ActiveUserMissingKYC`, `InvalidIdentityDates`, `ModifiedBeforeCreated`, `IDTypeWithoutID`, `IDWithoutIDType` | Business Rules — cohérence métier KYC (voir Catalogue Officiel des Business Rules) |

Ces règles s'exécutent via `RuleEngine`, sur une feuille à la fois, indépendamment du pipeline Workbook/Audit décrit aux sections 3 et 4.

---

## 6. Composant historique — `CrossSheetEngine` (`cross_sheet/cross_sheet_engine.py`)

- Composant construit avant l'introduction de `WorkbookLoader`/`WorkbookEngine`. Prépare des index `{valeur: {numéros de lignes}}` par colonne clé, séparément pour deux feuilles (`sheet0_df`, `sheet1_df`).
- **Statut** : non intégré au pipeline actuel de `main.py`. Ni déprécié ni supprimé — son avenir (fusion dans l'architecture Workbook, ou remplacement) est une décision d'architecture non tranchée à ce jour.
- **Ne pas réutiliser dans de nouveaux développements sans clarification explicite du Software Architect.**

---

## 7. Couche présentation — `main.py`

- Orchestration Streamlit uniquement : upload, `TempFileManager`, `ExcelLoader`, `WorkbookLoader`, `WorkbookEngine` (affichage du résumé Workbook), `WorkbookProfiler` (calculé et stocké en session, non affiché à ce jour), sélection de feuille (exploration), déclenchement de `RuleEngine` par feuille, génération et téléchargement du rapport via `ReportGenerator`.
- `AuditEngine` n'est pas encore appelé depuis `main.py` à ce jour (intégration future).
- `main.py` ne contient et ne doit jamais contenir de logique métier ou de calcul : il ne fait qu'assembler et afficher les résultats produits par les composants ci-dessus.

---

## 8. Règle de résolution des conflits

Si une future demande de développement contredit ce document (ex. attribue à un composant une responsabilité qui appartient à un autre), l'Implementation Engineer doit :
1. Ne pas exécuter la demande telle quelle.
2. Citer la section de ce document en conflit.
3. Demander confirmation ou mise à jour explicite de ce document avant toute implémentation.

Ce document est mis à jour uniquement sur décision du Software Architect / Lead Developer, jamais unilatéralement par l'Implementation Engineer.
