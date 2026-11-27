# Protocole gelé — laboratoire structurel G4 oracle–myope

Statut : **préenregistrement avant lecture du résultat de ce laboratoire**. Le commit de ce fichier et de `governance/protocols/g4_oracle_myopic_synthetic.json` fixe les règles. Les tests de mécanisme ne constituent pas l'exécution du contraste primaire.

## Question et unité d'inférence

Sur **un modèle synthétique entièrement déclaré**, la planification dynamique exacte obtient-elle une espérance de log-richesse terminale supérieure à la politique myope à une étape, sous la même information et le même budget de rotation ? L'unité est cette configuration artificielle, non une période de marché. « Oracle » désigne la solution exacte du modèle probabiliste connu, **sans connaissance des réalisations futures**.

## Configuration fixée

- Quatre poches nommées SPY, IEF, GLD, BIL pour conserver la géométrie G4 ; leurs rendements ci-dessous sont fictifs. Grille des 35 cibles long-only par pas de 0,25, plus l'action explicite de maintien sans transaction si les poids hérités ont dérivé hors grille.
- Trois décisions ; poids hérités initiaux `(0.25, 0.25, 0.25, 0.25)`, richesse initiale 1, budget de rotation **résiduel** initial 0,50, plafond par décision 0,25, coût de 10 points de base par unité de rotation. Le budget 0,50 teste une ressource rare en cours de vie ; il ne remplace pas le budget initial de 2,0 du protocole empirique G4.
- Régime initial `ON`. Depuis `ON`, régime suivant `ON` avec probabilité 0,65, `OFF` avec 0,35 ; depuis `OFF`, `ON` avec 0,35, `OFF` avec 0,65. Les rendements bruts fictifs associés au régime suivant sont `ON=(1.04,1.00,1.00,1.0005)` et `OFF=(0.94,1.02,1.01,1.0005)`, dans l'ordre des quatre poches. Chaque branche est connue en distribution à la décision, mais sa réalisation ne l'est qu'après l'action.
- Même dynamique de rotation, coût, dérive des poids et budget que `apply_controlled_transition` au commit G4. Les deux politiques maximisent l'espérance de la somme des log-croissances nettes. L'oracle résout Bellman sur les trois décisions ; la myope choisit l'action au meilleur log-gain attendu immédiat et répète cette règle au régime suivant. En cas d'égalité à `1e-14` près, choisir l'action lexicographiquement première.

## Critère et contrôles fixés avant résultat

Contraste primaire `Δ = E[log W_3 | oracle] − E[log W_3 | myope]`. Résultat `POSITIVE` si `Δ > 1e-10`, `NEGATIVE` si `|Δ| ≤ 1e-10`, `INCONCLUSIVE` si les contrôles échouent ou si `Δ < -1e-10`. Contrôles obligatoires : mêmes actions admissibles et mêmes distributions pour les deux politiques ; horizon d'une décision, où elles doivent être égales à `1e-12` près ; budget nul, où elles doivent être égales à `1e-12` près ; aucune action ne dépasse le budget ou le plafond ; résultat déterministe sur deux exécutions. Les cas d'égalité ou négatifs seront conservés.

Le laboratoire n'utilise aucune transition G4 empirique, aucune date historique, aucune estimation, aucune sélection ex post de scénario, et n'autorise ni backtest, ni comparaison historique, ni PPO/CQL/IQL. Il sera enregistré séparément de G3A et G4.2.
