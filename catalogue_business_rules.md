# Catalogue Officiel des Business Rules
## Excel Anomaly Detector — Couche Cohérence Métier (Subscribers)
### Contexte : Audit Data Quality / KYC — Orange Money

---

Ce catalogue recense les règles de cohérence fonctionnelle et métier applicables à la feuille **Subscribers**. Il ne couvre ni les doublons, ni les valeurs manquantes, ni les formats invalides, ni les analyses cross-sheet ou multi-workbook — ces catégories sont traitées séparément.

Chaque règle a une responsabilité unique et ne recouvre aucune autre règle du catalogue.

---

## A. Cohérence du Statut

### BR-001 — Statut Actif Sans Identité Vérifiée
- **Gravité :** Critical
- **Objectif métier :** Garantir qu'aucun abonné actif n'échappe au seuil KYC minimal d'identification.
- **Colonnes concernées :** `STATUS`, `ID_NO`
- **Condition métier exacte :** `STATUS = "Active"` ET `ID_NO` vide ou NULL.
- **Pourquoi c'est important :** Un compte actif sans identité vérifiée est une violation directe des exigences KYC/AML. C'est le point de contrôle central d'un audit de conformité Orange Money — risque réglementaire majeur (blanchiment, fraude, sanction du régulateur).
- **Exemple valide :** `STATUS=Active`, `ID_NO=CI0293849`
- **Exemple invalide :** `STATUS=Active`, `ID_NO=""`

### BR-002 — Incohérence Hiérarchique Status / Sub-Status
- **Gravité :** High
- **Objectif métier :** Garantir que le sous-statut est un raffinement logique du statut principal.
- **Colonnes concernées :** `STATUS`, `SUB_STATUS`
- **Condition métier exacte :** `STATUS` indique un état bloqué/inactif (ex. `Blocked`, `Suspended`, `Inactive`) ET `SUB_STATUS` indique un état actif (ex. `Active`, `Enabled`) — ou l'inverse (`STATUS=Active` avec `SUB_STATUS=Closed`/`Terminated`).
- **Pourquoi c'est important :** Une contradiction entre statut et sous-statut révèle une désynchronisation entre systèmes ou une manipulation manuelle non contrôlée du dossier.
- **Exemple valide :** `STATUS=Active`, `SUB_STATUS=Verified`
- **Exemple invalide :** `STATUS=Blocked`, `SUB_STATUS=Active`

### BR-003 — Pièce d'Identité Expirée Sur Compte Actif
- **Gravité :** Critical
- **Objectif métier :** Détecter les comptes actifs reposant sur un justificatif d'identité qui n'est plus légalement valide.
- **Colonnes concernées :** `STATUS`, `ID_EXPIRY_DATE`
- **Condition métier exacte :** `STATUS = "Active"` ET `ID_EXPIRY_DATE` < date du jour.
- **Pourquoi c'est important :** Une obligation réglementaire KYC impose la ré-vérification périodique de l'identité. Maintenir un compte actif sur une pièce expirée expose l'opérateur à un risque de non-conformité direct.
- **Exemple valide :** `STATUS=Active`, `ID_EXPIRY_DATE=2027-05-01`
- **Exemple invalide :** `STATUS=Active`, `ID_EXPIRY_DATE=2023-01-15`

---

## B. Cohérence du Dossier d'Identité

### BR-004 — Type de Pièce Renseigné Sans Numéro
- **Gravité :** High
- **Objectif métier :** Garantir que tout type de document déclaré est rattaché à un numéro de pièce réel.
- **Colonnes concernées :** `ID_TYPE`, `ID_NO`
- **Condition métier exacte :** `ID_TYPE` non vide ET `ID_NO` vide/NULL.
- **Pourquoi c'est important :** Un type déclaré sans numéro signifie qu'aucune pièce n'a réellement été vérifiée malgré une apparence de complétude — dossier KYC potentiellement fictif.
- **Exemple valide :** `ID_TYPE=National_ID`, `ID_NO=CI0293849`
- **Exemple invalide :** `ID_TYPE=Passport`, `ID_NO=""`

### BR-005 — Numéro de Pièce Renseigné Sans Type
- **Gravité :** Medium
- **Objectif métier :** Garantir que tout numéro d'identité est rattaché à un type de document identifiable.
- **Colonnes concernées :** `ID_NO`, `ID_TYPE`
- **Condition métier exacte :** `ID_NO` non vide ET `ID_TYPE` vide/NULL.
- **Pourquoi c'est important :** Sans type de document, le numéro ne peut être validé ni audité selon le format attendu du document correspondant.
- **Exemple valide :** `ID_NO=CI0293849`, `ID_TYPE=National_ID`
- **Exemple invalide :** `ID_NO=CI0293849`, `ID_TYPE=""`

### BR-006 — Dates de Pièce d'Identité Incohérentes
- **Gravité :** Critical
- **Objectif métier :** Détecter des dates de validité de document physiquement impossibles.
- **Colonnes concernées :** `ID_ISSUE_DATE`, `ID_EXPIRY_DATE`
- **Condition métier exacte :** `ID_ISSUE_DATE` > `ID_EXPIRY_DATE` (les deux renseignées).
- **Pourquoi c'est important :** Une pièce ne peut expirer avant d'avoir été émise. Anomalie bloquante indiquant une erreur de saisie ou un document falsifié.
- **Exemple valide :** `ID_ISSUE_DATE=2020-01-10`, `ID_EXPIRY_DATE=2030-01-10`
- **Exemple invalide :** `ID_ISSUE_DATE=2030-01-10`, `ID_EXPIRY_DATE=2020-01-10`

### BR-007 — Pièce d'Identité Émise Avant la Naissance du Titulaire
- **Gravité :** Critical
- **Objectif métier :** Détecter une incohérence entre la date de naissance et la date d'émission du document.
- **Colonnes concernées :** `DOB`, `ID_ISSUE_DATE`
- **Condition métier exacte :** `ID_ISSUE_DATE` < `DOB` (les deux renseignées).
- **Pourquoi c'est important :** Un document ne peut légalement être émis avant la naissance de son titulaire — signale une usurpation d'identité ou une corruption de donnée critique.
- **Exemple valide :** `DOB=1990-04-12`, `ID_ISSUE_DATE=2015-06-01`
- **Exemple invalide :** `DOB=1990-04-12`, `ID_ISSUE_DATE=1985-06-01`

---

## C. Cohérence Temporelle / Cycle de Vie

### BR-008 — Date de Naissance Future
- **Gravité :** Critical
- **Objectif métier :** Détecter les dates de naissance impossibles.
- **Colonnes concernées :** `DOB`
- **Condition métier exacte :** `DOB` > date du jour.
- **Pourquoi c'est important :** Une date de naissance future est physiquement impossible et compromet directement la fiabilité de tout le dossier KYC associé.
- **Exemple valide :** `DOB=1988-11-02`
- **Exemple invalide :** `DOB=2031-01-01`

### BR-009 — Date de Modification Antérieure à la Date de Création
- **Gravité :** High
- **Objectif métier :** Garantir la cohérence chronologique du cycle de vie de l'enregistrement.
- **Colonnes concernées :** `CREATED_ON`, `MODIFIED_ON`
- **Condition métier exacte :** `MODIFIED_ON` < `CREATED_ON`.
- **Pourquoi c'est important :** Un enregistrement ne peut être modifié avant d'avoir été créé. Révèle une anomalie technique de migration ou de synchronisation faussant tout l'historique d'audit.
- **Exemple valide :** `CREATED_ON=2022-03-01`, `MODIFIED_ON=2023-07-14`
- **Exemple invalide :** `CREATED_ON=2023-07-14`, `MODIFIED_ON=2022-03-01`

### BR-010 — Date de Naissance Postérieure à la Création du Compte
- **Gravité :** Critical
- **Objectif métier :** Détecter une incohérence entre l'existence du souscripteur et la date de création du compte.
- **Colonnes concernées :** `DOB`, `CREATED_ON`
- **Condition métier exacte :** `DOB` > `CREATED_ON`.
- **Pourquoi c'est important :** Un compte ne peut être créé pour une personne pas encore née. Anomalie critique de corruption de donnée ou d'usurpation.
- **Exemple valide :** `DOB=1995-05-20`, `CREATED_ON=2021-09-10`
- **Exemple invalide :** `DOB=2025-05-20`, `CREATED_ON=2021-09-10`

### BR-011 — Souscripteur Mineur Actif
- **Gravité :** Critical
- **Objectif métier :** Détecter les comptes actifs appartenant à des personnes n'ayant pas l'âge légal minimum requis.
- **Colonnes concernées :** `STATUS`, `DOB`, `CREATED_ON`
- **Condition métier exacte :** `STATUS = "Active"` ET âge calculé (date du jour ou `CREATED_ON` − `DOB`) inférieur au seuil légal (ex. 18 ans).
- **Pourquoi c'est important :** L'ouverture ou le maintien d'un compte Mobile Money actif pour un mineur non accompagné viole généralement la réglementation locale sur l'âge contractuel minimum — risque réglementaire direct.
- **Exemple valide :** `DOB=1990-01-01`, `STATUS=Active`
- **Exemple invalide :** `DOB=2015-01-01`, `STATUS=Active`

---

## D. Cohérence Référentielle

### BR-012 — Référence Renseignée Sans Code Utilisateur
- **Gravité :** Medium
- **Objectif métier :** Garantir la traçabilité entre l'identifiant de référence et le code utilisateur associé.
- **Colonnes concernées :** `REFERENCE_ID`, `USER_CODE`
- **Condition métier exacte :** `REFERENCE_ID` non vide ET `USER_CODE` vide/NULL.
- **Pourquoi c'est important :** Une référence orpheline casse la chaîne de traçabilité inter-systèmes, compliquant les rapprochements d'audit et les investigations de conformité.
- **Exemple valide :** `REFERENCE_ID=REF00234`, `USER_CODE=USR0093`
- **Exemple invalide :** `REFERENCE_ID=REF00234`, `USER_CODE=""`

### BR-013 — Code Utilisateur Renseigné Sans Code Externe
- **Gravité :** Medium
- **Objectif métier :** Garantir le rattachement entre le code utilisateur interne et l'identifiant externe.
- **Colonnes concernées :** `USER_CODE`, `EXTERNAL_CODE`
- **Condition métier exacte :** `USER_CODE` non vide ET `EXTERNAL_CODE` vide/NULL.
- **Pourquoi c'est important :** Un profil sans code externe ne peut être rapproché des systèmes tiers (partenaires, régulateur), créant un angle mort dans les contrôles inter-systèmes.
- **Exemple valide :** `USER_CODE=USR0093`, `EXTERNAL_CODE=EXT88231`
- **Exemple invalide :** `USER_CODE=USR0093`, `EXTERNAL_CODE=""`

---

## E. Cohérence Employé / Gouvernance Interne

### BR-014 — Code Employé Attribué à un Profil Non-Employé
- **Gravité :** High
- **Objectif métier :** Détecter les profils disposant d'un code employé alors que leur type ne le justifie pas.
- **Colonnes concernées :** `USER_TYPE`, `EMPLOYEE_CODE`
- **Condition métier exacte :** `USER_TYPE ≠ "Employee"` ET `EMPLOYEE_CODE` non vide.
- **Pourquoi c'est important :** Un code employé attribué à un abonné ou un agent standard peut signaler un conflit d'intérêt, un privilège d'accès non autorisé, ou une fraude interne — point de contrôle gouvernance des données.
- **Exemple valide :** `USER_TYPE=Subscriber`, `EMPLOYEE_CODE=""`
- **Exemple invalide :** `USER_TYPE=Subscriber`, `EMPLOYEE_CODE=EMP0456`

### BR-015 — Profil Employé Sans Code Employé
- **Gravité :** High
- **Objectif métier :** Garantir que tout profil déclaré employé dispose d'un code employé valide.
- **Colonnes concernées :** `USER_TYPE`, `EMPLOYEE_CODE`
- **Condition métier exacte :** `USER_TYPE = "Employee"` ET `EMPLOYEE_CODE` vide/NULL.
- **Pourquoi c'est important :** Un employé sans code interne ne peut être rattaché à la structure organisationnelle/RH, empêchant tout contrôle d'accès ou de responsabilité.
- **Exemple valide :** `USER_TYPE=Employee`, `EMPLOYEE_CODE=EMP0456`
- **Exemple invalide :** `USER_TYPE=Employee`, `EMPLOYEE_CODE=""`

---

## F. Cohérence des Rôles de Distribution

### BR-016 — MSISDN Identique Entre Rôles Distincts
- **Gravité :** High
- **Objectif métier :** Détecter les cas où un même numéro sert simultanément de souscripteur, distributeur et/ou revendeur.
- **Colonnes concernées :** `MSISDN`, `DIST_MSISDN`, `RET_MSISDN`
- **Condition métier exacte :** `MSISDN = DIST_MSISDN` OU `MSISDN = RET_MSISDN` OU `DIST_MSISDN = RET_MSISDN` (les deux valeurs comparées étant renseignées).
- **Pourquoi c'est important :** La confusion des rôles dans la chaîne de distribution Orange Money constitue un risque de gouvernance et de séparation des tâches (self-dealing), pouvant masquer des schémas de fraude.
- **Exemple valide :** `MSISDN=2250700000001`, `DIST_MSISDN=2250700000002`
- **Exemple invalide :** `MSISDN=2250700000001`, `DIST_MSISDN=2250700000001`

### BR-017 — Rattachement Distributeur/Revendeur Incohérent Avec le Type d'Utilisateur
- **Gravité :** Medium
- **Objectif métier :** Garantir que seuls les profils habilités disposent d'un rattachement distributeur/revendeur.
- **Colonnes concernées :** `USER_TYPE`, `DIST_MSISDN`, `RET_MSISDN`
- **Condition métier exacte :** `USER_TYPE = "Subscriber"` (profil standard) ET (`DIST_MSISDN` non vide OU `RET_MSISDN` non vide).
- **Pourquoi c'est important :** Un abonné standard ne devrait pas être rattaché à un canal de distribution/revente. Cette incohérence peut indiquer une mauvaise classification ou un contournement du circuit de distribution officiel.
- **Exemple valide :** `USER_TYPE=Distributor`, `DIST_MSISDN=2250700000002`
- **Exemple invalide :** `USER_TYPE=Subscriber`, `DIST_MSISDN=2250700000002`

---

## Synthèse

| ID | Nom | Gravité | Colonnes |
|---|---|---|---|
| BR-001 | Statut Actif Sans Identité Vérifiée | Critical | STATUS, ID_NO |
| BR-002 | Incohérence Hiérarchique Status/Sub-Status | High | STATUS, SUB_STATUS |
| BR-003 | Pièce Expirée Sur Compte Actif | Critical | STATUS, ID_EXPIRY_DATE |
| BR-004 | Type de Pièce Sans Numéro | High | ID_TYPE, ID_NO |
| BR-005 | Numéro de Pièce Sans Type | Medium | ID_NO, ID_TYPE |
| BR-006 | Dates de Pièce Incohérentes | Critical | ID_ISSUE_DATE, ID_EXPIRY_DATE |
| BR-007 | Pièce Émise Avant Naissance | Critical | DOB, ID_ISSUE_DATE |
| BR-008 | Date de Naissance Future | Critical | DOB |
| BR-009 | Modification Avant Création | High | CREATED_ON, MODIFIED_ON |
| BR-010 | Naissance Après Création du Compte | Critical | DOB, CREATED_ON |
| BR-011 | Souscripteur Mineur Actif | Critical | STATUS, DOB, CREATED_ON |
| BR-012 | Référence Sans Code Utilisateur | Medium | REFERENCE_ID, USER_CODE |
| BR-013 | Code Utilisateur Sans Code Externe | Medium | USER_CODE, EXTERNAL_CODE |
| BR-014 | Code Employé Sur Profil Non-Employé | High | USER_TYPE, EMPLOYEE_CODE |
| BR-015 | Profil Employé Sans Code Employé | High | USER_TYPE, EMPLOYEE_CODE |
| BR-016 | MSISDN Identique Entre Rôles | High | MSISDN, DIST_MSISDN, RET_MSISDN |
| BR-017 | Rôle Distribution Incohérent | Medium | USER_TYPE, DIST_MSISDN, RET_MSISDN |

**Total : 17 Business Rules**, réparties en 6 catégories fonctionnelles (Statut, Identité, Temporalité, Référentiel, Gouvernance Interne, Distribution). Chaque règle est indépendante et à responsabilité unique — aucune ne recouvre une règle de qualité de format, de valeur manquante, de doublon ou d'analyse cross-sheet déjà existante.
