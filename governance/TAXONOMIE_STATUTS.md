# Taxonomie des statuts scientifiques

Version de gouvernance : 1.0. Cette taxonomie qualifie les **enregistrements de gouvernance**. Elle ne remplace aucun verdict ni statut inscrit dans un artefact historique gelé.

## Axes indépendants

Chaque protocole, analyse ou conclusion doit conserver quatre axes distincts. Un résultat négatif peut être techniquement valide et reproductible ; un blocage documentaire ne constitue pas un rendement négatif.

| Axe | Valeurs | Sens |
|---|---|---|
| Cycle documentaire | `DRAFT`, `FROZEN`, `EXECUTED`, `BLOCKED`, `CLOSED`, `SUPERSEDED` | Où se trouve l'objet dans sa propre histoire. `SUPERSEDED` exige un lien vers un successeur et ne supprime pas l'objet antérieur. |
| Chronologie de décision | `PRE_RESULT_LOCKED`, `RETROSPECTIVE_LOCKED`, `POST_HOC`, `EXPLORATORY`, `UNKNOWN` | Moment où question, règles et seuils ont été fixés par rapport à l'examen des résultats. `PRE_RESULT_LOCKED` ne signifie pas nécessairement hors échantillon si les données ont déjà été consultées. |
| Type de résultat | `POSITIVE`, `NEGATIVE`, `INCONCLUSIVE`, `DOCUMENTARY_BLOCK`, `TECHNICAL_ONLY`, `NOT_EVALUATED` | Nature du verdict pour la **question précise** du protocole. `NEGATIVE` est un résultat conservé ; `DOCUMENTARY_BLOCK` signifie qu'aucune comparaison économique valide n'a été terminée. |
| Niveau de preuve | `VISIBLE`, `TECHNICALLY_VALIDATED`, `COMPUTATIONALLY_REPRODUCED`, `SCIENTIFICALLY_INTERPRETED` | Ce qui est établi : artefact consultable, contrat logiciel contrôlé, sorties reconstruites à partir d'entrées déclarées, puis portée d'inférence explicitée. Ces niveaux ne sont pas interchangeables et peuvent être consignés séparément. |

## Règles d'emploi

- Conserver le **verdict original exact** dans le registre, en plus du type de résultat normalisé. Une qualification nouvelle est une annotation, pas une réécriture.
- Un résultat `POSITIVE` pour un seuil préspécifié ne prouve que ce critère, dans son épisode et ses hypothèses. Les contrôles négatifs, égalités entre politiques et limites d'identification restent visibles.
- `COMPUTATIONALLY_REPRODUCED` exige les empreintes des entrées et sorties effectivement vérifiées et l'identité de la reconstruction. Une empreinte recopiée d'un rapport, ou un test synthétique seul, ne suffit pas.
- `SCIENTIFICALLY_INTERPRETED` exige l'unité d'inférence, le statut exploratoire ou confirmatoire, les comparateurs et les limites. Ce niveau n'est pas une certification de généralisation.
- `BLOCKED` doit indiquer la cause, le jalon interrompu et la condition de levée ; aucune performance terminale ne doit être imputée.
- Une branche éditoriale, un README et un handover sont des vues datées. Leur statut documentaire peut devenir `SUPERSEDED` sans que les protocoles ou résultats auxquels ils renvoient changent.
- Pour les artefacts antérieurs à cette taxonomie, `UNKNOWN` ou `non évalué` est préférable à une chronologie ou une reproduction inventée.

## Succession documentaire

Une notice de succession comporte : référence exacte de l'objet historique, commit ou empreinte disponible, statut original, périmètre valable, raison de succession, référence du successeur et date de la notice. La succession n'autorise ni correction silencieuse des données ni modification du critère d'un protocole exécuté.
