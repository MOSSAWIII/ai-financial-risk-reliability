# Phase 6 — réconciliation G4 au 27 novembre 2026

## Objets distincts et statut

| Objet | Référence immuable | Statut actuel |
|---|---|---|
| G3A, SPY–BIL | `RL/results/g3_learning_value/canonical_validation.json` au commit G4 `ce73b12` | Résultat historique séparé : contraste primaire positif contre G2, absence de valeur dynamique incrémentale ; aucune promotion vers G4. |
| G4.2, transitions de marché | `RL/configs/g4_transition_protocol.json`, `RL/results/g4_problem_redesign/transition_build_report.json` au commit `ce73b12` | Gel historique de 959 lignes et SHA-256 `dd95e2bd438fca90f9636cda3b8c7c86c1ab3b4e0c0834cc171f4af95fde9a0d` ; **pas de performance de politique**. |
| Laboratoire G4 oracle–myope | Nouveau protocole et code dans cette branche | Expérience structurelle synthétique autonome. Elle ne sera pas interprétée comme une reproduction des 959 transitions ni comme une comparaison historique. |

La branche `research/g4-problem-redesign` est retrouvée localement à `ce73b12aa06012c99e2eeae20e5d72cf17c70033` et n'est pas réécrite. Les jobs `causal-tests` et `source-semantic-audit` des exécutions GitHub [43056193204](https://github.com/MOSSAWIII/ai-financial-risk-reliability/actions/runs/43056193204) et [43056556439](https://github.com/MOSSAWIII/ai-financial-risk-reliability/actions/runs/43056556439) sont marqués réussis. Les artefacts ZIP existent encore au 27 novembre ; leurs SHA-256 d'enveloppe ZIP diffèrent, ce qui ne permet pas de conclure que leur JSONL interne diffère ou concorde. Leur contenu n'a pas été téléchargé dans cet audit.

## Réconciliation workflow–protocole–artefacts

1. Le workflow G4 historique (commit `ce73b12`) acquiert des réponses Yahoo courantes dans `source-semantic-audit` ; ce n'est pas un job hors ligne à données figées. `g4_source_semantic_audit.py` expose les empreintes brutes et causales, mais la comparaison au gel n'est pas une condition d'échec du workflow. `g4_transition_builder.py` publie les empreintes et le nombre de lignes sans les comparer au rapport figé dans le job. Le succès du workflow ne suffit donc pas, seul, à affirmer une égalité de hash.
2. Le rapport gelé et le protocole concordent sur 959 transitions, quatre actifs, 35 actions de grille, 52 semaines d'historique, les quatre empreintes causales et l'absence de comparaison de politiques. Le constructeur n'inclut dans chaque ligne que l'état de marché, la covariance et la réalisation suivante ; l'état contrôlé est propagé par une fonction distincte. **959 lignes de marché ne sont pas 959 évaluations de politiques.**
3. Le contrôle local initial a reproduit exactement les empreintes causales SPY et BIL depuis leurs sources brutes manifestées du 19 octobre. Les deux réponses Yahoo IEF et GLD du 11 novembre manquent aux chemins déclarés. Leurs archives de distributions IEF/GLD manquent aussi pour refaire l'audit G4.1 complet. Le JSONL local est absent. En conséquence, ni les empreintes IEF/GLD ni les 959 lignes ne sont actuellement revérifiées localement. Le rapport de blocage est conservé hors du dépôt ; il ne change pas le verdict G4.2 historique.
4. **Successeur local :** `governance/data/g4_causal_snapshot_v1.json` indexe les quatre tranches causales par SHA-256 dans un stockage local immuable. `ci/g4_reproduction_gate.py` consomme désormais ces objets par défaut, sans lire Yahoo ni nécessiter les réponses brutes. Il construit le JSONL temporairement, vérifie ses 959 lignes et compare les hashes au gel. Le mode `raw-audit` reste un contrôle forensic distinct pour refaire la projection depuis les octets bruts. Les deux objets SPY/BIL peuvent être semés depuis les sources locales déjà vérifiées ; IEF/GLD restent à retrouver localement.
5. Dans le modèle contrôlé, un budget épuisé après dérive peut laisser la position héritée hors des 35 cibles de grille. `feasible_actions` ne renvoie alors aucune cible, alors que conserver les positions est économiquement faisable. Le laboratoire synthétique définit explicitement le maintien des poids hérités comme action sans transaction en plus des cibles de grille admissibles. C'est un contrat nouveau du laboratoire, sans modification du constructeur ou du protocole G4.2 gelés.

## Condition de levée du blocage local

Pour reproduire **G4.2**, retrouver les deux tranches causales IEF/GLD exactes, les installer dans le stockage local par empreinte, puis lancer le gate sans réseau et à données montées en lecture seule. Les réponses Yahoo brutes ne sont pas une dépendance du calcul G4.2. Pour refaire **G4.1**, retrouver en plus les deux fichiers de distributions et les réponses brutes du millésime, ou déclarer un nouvel audit sur un nouveau millésime. Une source nouvellement acquise ne remplace pas automatiquement les octets de novembre 2026. Aucune comparaison historique de politiques, formation RL ou réécriture de G3A/G4.2 n'est autorisée par ce document.

## Statut de succession documentaire — récupération ultérieure le 27 novembre 2026

Les constats de manque ci-dessus décrivent l'état avant récupération. Le document successeur [G4_ARTIFACT_RECOVERY_2026-11-27.md](G4_ARTIFACT_RECOVERY_2026-11-27.md) établit la récupération exacte des quatre objets causaux et du JSONL historique, ainsi que la limite du recalcul local Windows. Les conclusions historiques ne sont pas réécrites.
