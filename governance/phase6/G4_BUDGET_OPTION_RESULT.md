# Résultat conservé — laboratoire G4 budget option 002

**Verdict préenregistré : `INCONCLUSIVE`.** Le protocole et le code ont été figés au commit `1dda9a907b4e375264efbf97c8a9b3bb600d7be1` avant l'exécution primaire. Le résultat primaire donne un écart oracle–myope de `0.11279549414534451` log-point ; l'oracle conserve BIL à la première décision, tandis que la myope achète 25 % SPY. Les contrôles horizon un, budget nul et absence d'opportunité future donnent un écart nul.

Le quatrième contrôle préenregistré, budget initial `0.50` avec plafond par décision `0.25`, donne **`0.04769271631787428`**, alors qu'un écart nul était requis. L'hypothèse de ce contrôle était erronée : même avec davantage de budget cumulatif, le plafond de rotation par décision donne une valeur à l'anticipation et au prépositionnement. Selon la règle figée, ce défaut impose `INCONCLUSIVE` malgré un résultat primaire positif. Il ne sera ni écarté du tableau, ni requalifié en succès après coup.

Deux exécutions locales sans changement de paramètres ont produit des résultats identiques, SHA-256 `81bc30b40e19c307fbaba3419701563b04d4e5cd44f38ca1ce546d56fbecedcf`. Le fichier canonique est `results/g4_budget_option_002.json` ; l'enregistrement gouvernance est `experiments/g4_budget_option_002.json`. Le laboratoire 003 est un **successeur conçu après observation de cette erreur** : il affaiblit les facteurs de rendement et remplace le contrôle fautif par un contrôle qui relâche ensemble budget et plafond. Il ne constitue pas une confirmation indépendante de 002.

Aucune donnée historique G4, comparaison de performance, formation RL ou modification du laboratoire négatif 001 n'a été effectuée ici.
