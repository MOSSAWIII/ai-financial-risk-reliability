# Protocole préenregistré — option de conserver le budget G4

**Identifiant :** `G4-BUDGET-OPTION-SYNTHETIC-002`. **Statut avant exécution :** `FROZEN`. Ce protocole succède comme **nouvelle question** au laboratoire `G4-STRUCTURAL-ORACLE-MYOPIC-001`, dont le résultat négatif reste intact. Le modèle ci-dessous est choisi analytiquement pour isoler la valeur d'un budget de rotation conservé jusqu'à l'arrivée d'un signal ; il n'est pas choisi à partir d'un balayage de sorties informatiques ou d'une recherche de performance historique.

## Question et unité

Dans un laboratoire artificiel à deux décisions, l'optimisation dynamique de l'espérance de log-richesse terminale produit-elle un avantage matériel sur une règle myope, **avec le même ensemble d'information**, uniquement parce que la première transaction épuise un budget de rotation qui serait utile après l'observation d'un signal ? L'unité est un problème de décision synthétique complètement spécifié, pas une année de marché ni une politique d'investissement.

## Information et chronologie

À `t0`, les deux contrôleurs connaissent la loi complète du modèle et le rendement de la première période. Le gagnant de la seconde période est encore inconnu. À `t1`, un signal `IEF_WIN` ou `GLD_WIN`, de probabilité `0.5` chacun, est observé **avant** la seconde action ; les deux contrôleurs reçoivent le même signal. Le rendement de la seconde période n'est réalisé qu'après cette action. Aucun contrôleur n'a accès au signal réalisé à `t0`. Les dates du sidecar sont des dates fictives qui vérifient uniquement cet ordre.

## Paramètres figés

- Quatre poches nommées SPY, IEF, GLD, BIL, avec rendements entièrement fictifs ; poids initiaux `(0, 0, 0, 1)`.
- Grille historique des 35 cibles long-only par pas de `0.25`, plus le maintien exact des poids hérités sans transaction après dérive ; même ensemble d'actions pour les deux contrôleurs.
- Budget initial de rotation `0.25`, plafond par décision `0.25`, coût `10` points de base par unité de rotation ; rotation `0.5 × somme des écarts absolus` ; état et dérive selon `apply_controlled_transition` du constructeur G4.2 gelé.
- Première période : facteurs bruts `(1.02, 1.00, 1.00, 1.00)` dans l'ordre SPY, IEF, GLD, BIL, quel que soit le futur signal.
- Seconde période : si `IEF_WIN`, facteurs `(1.00, 1.50, 1.00, 1.00)` ; si `GLD_WIN`, `(1.00, 1.00, 1.50, 1.00)`.
- L'oracle choisit à `t0` l'action qui maximise `log(croissance nette t0) + E[max_action_t1 log(croissance nette t1) | signal observé à t1]`. La règle myope maximise uniquement `log(croissance nette t0)` à `t0`, puis maximise `log(croissance nette t1)` après le signal. Les probabilités et coûts sont identiques. Les égalités à `1e-14` près sont départagées par l'action lexicographiquement première.

Le mécanisme attendu est précis : le petit gain SPY immédiat incite la myope à dépenser `0.25` à `t0`; l'oracle peut préserver cette ressource pour acheter `0.25` du gagnant révélé à `t1`. Ce raisonnement motive le protocole avant le calcul ; seule l'exécution gelée établira son verdict numérique. Les résultats ne seront pas interprétés comme une preuve que ce mécanisme est fréquent ou rentable dans les données G4 empiriques.

## Critère primaire et contrôles

L'écart primaire est `E[log W_terminal | oracle] − E[log W_terminal | myope]`. `POSITIVE_MECHANISM` exige un écart **strictement supérieur à `0.01`** log-point, des actions initiales différentes, et tous les contrôles ci-dessous valides. Un écart inférieur ou égal au seuil, avec contrôles valides, reçoit `NEGATIVE_NO_MATERIAL_GAP`; un contrôle invalide reçoit `INCONCLUSIVE`. Aucun seuil ni paramètre ne sera changé après lecture du résultat.

Contrôles préenregistrés, avec tolérance absolue `1e-10` pour les écarts nuls :

1. Horizon d'une seule décision : oracle = myope.
2. Budget initial nul : oracle = myope, maintien obligatoire.
3. Budget initial `0.50` avec le même plafond par décision : la myope peut acheter SPY puis le gagnant révélé ; l'écart attendu est nul.
4. Opportunité future supprimée : les quatre facteurs de seconde période sont `1.00` dans chaque branche ; l'écart attendu est nul.

Un écart positif dans le cas principal avec ces contrôles démontrerait seulement la **possibilité structurelle** d'une valeur de planification dans ce modèle construit. Il ne confirmerait pas le laboratoire négatif précédent, n'évaluerait pas les 959 transitions historiques, ne mesurerait aucune performance exécutable et n'autoriserait aucun entraînement PPO/CQL/IQL. Une confirmation indépendante demanderait un nouveau modèle ou une période empirique dont les paramètres et le critère auront été verrouillés avant consultation de leurs résultats.
