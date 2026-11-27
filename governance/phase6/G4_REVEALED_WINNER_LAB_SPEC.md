# Protocole successeur préenregistré — signal futur et ensemble d'actions G4

**Identifiant :** `G4-REVEALED-WINNER-CONSTRAINTS-003`. **Statut avant exécution :** `FROZEN`. Ce laboratoire est distinct du résultat négatif `001` et succède à `002`, dont le verdict `INCONCLUSIVE` est conservé. Il a été conçu **après lecture** de `002` : le contrôle « budget 0,50 donne un écart nul » y a échoué, car le plafond par décision conserve une valeur de prépositionnement. La présente étude change explicitement le contrôle et les facteurs de rendement ; elle est préenregistrée avant **son propre** résultat, mais ne constitue pas une confirmation indépendante du mécanisme.

## Question

Dans le même type de portefeuille fictif à quatre poches et deux décisions, un oracle de programmation dynamique obtient-il plus de `0.01` log-point d'espérance de log-richesse terminale qu'une règle myope, lorsque le gagnant de la seconde période n'est révélé qu'avant la seconde action et que le couple budget cumulatif/plafond par décision limite les actions futures ? Les deux politiques connaissent la même loi et observent le même signal aux mêmes instants. L'objectif est une **possibilité structurelle**, sans donnée de marché ni revendication RL.

## Modèle complet et chronologie

À `t0`, les deux contrôleurs connaissent les facteurs de première période, la distribution du signal et les facteurs conditionnels de seconde période, mais **pas** la réalisation du signal. Le signal `IEF_WIN` ou `GLD_WIN` arrive à `t1` avant la seconde décision, chacun avec probabilité `0.5` ; le résultat de seconde période survient après cette décision.

- Ordre des poches : SPY, IEF, GLD, BIL ; poids initiaux `(0, 0, 0, 1)` ; quatre noms conservés pour la géométrie G4, tous les rendements sont artificiels.
- Grille historique de 35 cibles long-only par incréments de `0.25`, plus maintien sans transaction des poids hérités après dérive ; mêmes actions admissibles pour l'oracle et la myope.
- Budget cumulatif initial `0.25`, plafond par décision `0.25`, coût de transaction `10` points de base par unité de rotation. La rotation, les coûts, la dérive des poids et le budget restant utilisent `apply_controlled_transition` du constructeur G4.2 historique inchangé.
- Première période : facteurs bruts `(1.01, 1.00, 1.00, 1.00)`.
- Seconde période : `IEF_WIN` donne `(1.00, 1.40, 1.00, 1.00)` ; `GLD_WIN` donne `(1.00, 1.00, 1.40, 1.00)`.
- Oracle : maximise dès `t0` la somme de `log(croissance nette t0)` et de l'espérance de la meilleure `log(croissance nette t1)` après signal. Myope : maximise seulement la croissance log immédiate à chaque décision. Les égalités à `1e-14` près sont départagées dans l'ordre lexicographique.

Le contraste attendu est que la myope achète SPY pour le faible gain immédiat, alors que l'oracle garde une action utile pour le gagnant annoncé plus tard. Cette attente est motivée avant exécution ; elle n'est pas traitée comme un résultat. Le modèle 003 utilise un gain immédiat et un gain futur plus faibles que 002, sans sélection par balayage informatique de scénarios.

## Verdict et contrôles figés

Le résultat primaire est `E[log W_terminal | oracle] − E[log W_terminal | myope]`. `POSITIVE_MECHANISM` exige : écart **strictement supérieur à `0.01`**, actions initiales différentes, et quatre contrôles réussis. Si les contrôles passent mais que le seuil n'est pas dépassé, le verdict est `NEGATIVE_NO_MATERIAL_GAP`. Si un contrôle, la faisabilité ou le déterminisme échoue, le verdict est `INCONCLUSIVE`. Aucune modification après résultat ne peut convertir ce verdict.

Contrôles attendus nuls à `1e-10` près : horizon un ; budget initial zéro ; opportunité future supprimée en posant tous les facteurs de seconde période à `1.00` ; **contraintes de rotation relâchées conjointement**, budget initial `2.0` et plafond par décision `1.0`, avec les mêmes coûts et la même grille. Ce dernier contrôle remplace l'hypothèse erronée de 002 : il teste l'effet du **couple de contraintes**, pas du seul budget cumulatif. Le cas budget `0.50`, plafond `0.25` est rapporté comme diagnostic sans condition de réussite, précisément parce que 002 a montré qu'il n'est pas un contrôle nul fiable.

Un succès est une démonstration d'existence dans ce modèle construit, pas une estimation de fréquence, de profitabilité ou de nécessité du RL. Les 959 transitions G4.2, G3A et le blocage C1–C2 ne sont pas utilisés. Une confirmation indépendante nécessitera un autre modèle fixé avant ses résultats ou une période empirique réservée et un comparateur économique préspécifiés.
