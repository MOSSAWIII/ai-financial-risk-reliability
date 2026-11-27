# Reproductions canoniques pilotes — phase 3

Exécution locale du **27 novembre 2026**, sous Windows et Python 3.11.5. Le code de ce worktree dérive de `ce73b12aa06012c99e2eeae20e5d72cf17c70033` ; les deux pilotes historiques utilisent le worktree principal `C:\Users\ab\Finance` au commit exact `8dd703dfad1f083cae7b5e462b75b26694139a81` et ses données locales exclues de Git. Ces données n'ont été ni copiées ni publiées. Le contrôle exige un worktree historique propre et les versions exactes `openpyxl 3.1.5`, `pandas 2.2.3`, `numpy 2.2.1` et leurs dépendances déclarées dans `ci/pilots.lock.json`. Les trois enregistrements JSON de ce dossier satisfont `governance/experiment.schema.json`.

| Cas | Contrôle réellement exécuté | Verdict de cette reproduction | Portée |
|---|---|---|---|
| Registre comptable synthétique | `RL/tests/test_synthetic_portfolio_ledger.py` : **48/48** tests actuels réussis, aucun saut | `TECHNICAL_ONLY`, contrôle technique `PASS`, reproductibilité d'une sortie canonique `NOT_ASSESSED` | Scénarios artificiels ; aucune sortie scientifique figée à comparer octet pour octet, aucun résultat de marché. Le rapport du 19 octobre 2026 consignait **29** tests à son jalon ; ce nombre historique n'est pas réécrit. |
| C1 contre C2, 2024–2025 | Source et grilles vérifiées ; **8** cellules complètes, **16** exécutions, **416** décisions C2 ; les **5** sorties reconstruites en répertoire temporaire sont identiques octet pour octet aux fichiers gelés, avec leurs SHA-256 attendus | `POSITIVE`, reproduction computationnelle `PASS` | C2−C1 positif dans les huit cellules, de **519,07 à 590,12 USD** sur cet épisode exploratoire conditionnel ; aucune supériorité générale ou exécution de courtier prouvée. |
| Réplication C1/C2, 2025–2026 | Verrou et grille reconstruits ; **252** séances, **52** décisions candidates ; les **2** artefacts documentaires gelés et leurs SHA-256 concordent ; cycle **47** bloqué le **20 avril 2026**, huit cellules affectées, zéro cellule terminale complète | `DOCUMENTARY_BLOCK`, reproduction du blocage `PASS` | Aucun résultat financier C1/C2 n'a été produit ou imputé à 2025–2026 ; le succès du contrôle signifie que l'arrêt préspécifié fonctionne. |

Les sources vérifiées par les scripts sont exposées dans les enregistrements : sept identifiants et le fingerprint composite pour C1–C2, huit identifiants pour le blocage, ainsi que les empreintes des grilles et des artefacts produits. Le programme `ci/pilot_reproduction.py` refuse toute différence avec `ci/pilots.lock.json`, valide chaque enregistrement contre le schéma de la phase 1 et n'écrit que des **nouveaux** enregistrements de ce dossier lors de `--write`. Sans `--write`, il vérifie leur égalité exacte. Il n'appelle pas d'acquisition de données. Un garde Python interdit les opérations réseau pendant les contrôles ; cette exécution Windows ne constitue pas une preuve d'isolation du réseau au niveau du noyau.

## Commandes de vérification ciblée

Depuis la racine du worktree de gouvernance, avec les versions de `ci/pr-fast.lock.json` installées et le worktree historique disponible :

```powershell
python ci/pilot_reproduction.py --case synthetic-ledger
python ci/pilot_reproduction.py --case positive-c1-c2 --archive-root 'C:\Users\ab\Finance'
python ci/pilot_reproduction.py --case blocked-2025-2026 --archive-root 'C:\Users\ab\Finance'
```

Les deux derniers contrôles restent **locaux** : le clone Git public ne contient pas leurs sources brutes. Ils ne sont pas ajoutés au workflow `pr-fast`, qui demeure limité aux tests synthétiques et aux schémas. Un runner indépendant avec les mêmes octets archivés serait nécessaire pour vérifier une reproductibilité externe.

## Diagnostic connexe conservé : V2/G1

Un essai de reconstruction de V2/G1 a été réalisé avant de choisir le registre comptable comme pilote technique. Le CSV `sequentiality_results.csv` reconstruit était identique octet pour octet au fichier gelé et le verdict restait `G1_PASS`. Le JSON `sequentiality_report.json` ne l'était pas : sur Windows, le checkout CRLF change les SHA-256 **des fichiers de code et de protocole lus depuis le worktree**, alors que leurs blobs Git sont identiques aux commits de gel ; de plus, `wealth_uplift` à 25 pb diffère d'une unité au dernier chiffre flottant (`0.0008530687569178862` contre `0.0008530687569178861`). Cette observation ne modifie ni le protocole ni le résultat V2. Elle interdit simplement de déclarer sa reproduction JSON octet pour octet dans cet environnement. Elle justifie un futur contrat explicite pour la sérialisation numérique et les empreintes de sources, sans correction rétroactive.
