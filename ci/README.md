# `pr-fast` : environnement et frontière hors ligne

Ce contrôle PR succède au workflow G4 historique qui acquérait des données Yahoo et reconstruisait des transitions. Ce workflow ancien reste consultable au commit G4 `ce73b12aa06012c99e2eeae20e5d72cf17c70033`. Sa suppression dans cette branche n'efface ni ses deux exécutions de reproduction ni le gel scientifique G4.2.

## Exécution

Le job GitHub Actions requiert un runner Linux auto-hébergé portant le label `pr-fast-offline`, avec Python **3.11.5**, les onze distributions aux versions exactes de `ci/pr-fast.lock.json`, `git`, et `sudo -n unshare --net` autorisé. Le runner doit être provisionné **avant** les PR : le job n'installe, ne résout et ne télécharge aucun paquet. Il échoue si une version attendue, un commit de référence ou la capacité d'isoler le réseau manque. L'exactitude des versions est vérifiée par `importlib.metadata` ; ce fichier verrouille les **versions du couloir PR**, pas les octets de roues Python ni l'environnement complet des notebooks empiriques.

GitHub Actions et `actions/checkout` ont nécessairement besoin d'une connexion au service GitHub pour recevoir le job et obtenir le commit. Après checkout, `unshare --net` retire l'interface réseau du processus qui exécute le code du dépôt. Le script bloque aussi les sockets et les processus enfants au niveau Python ; il ne remplace pas l'isolation du noyau. Si `unshare` échoue, le job s'arrête avant tout test. Aucun secret n'est transmis et les permissions GitHub sont limitées à `contents: read`.

Le programme n'exécute qu'une liste explicite de tests fondés sur des entrées synthétiques, la validation des schémas de gouvernance et du contrat temporel des nouveaux protocoles. Il n'utilise pas la découverte générale de la suite, ne lit aucune source historique brute, ne reconstruit aucun résultat empirique et ne déclenche aucune acquisition. Les plugins pytest externes sont désactivés. Les anciennes portes G4.1 qui supposent `instruments_adopted=false` ne sont pas lancées contre la configuration G4.2.

Avant les contrôles, le programme compare les blobs Git et le worktree aux instantanés immuables du commit G4, de la gouvernance v1, des pilotes de phase 3 et de l'audit temporel de phase 4. Les fichiers successeurs nouveaux sont permis sous un nouveau nom ; les anciens fichiers doivent rester identiques selon la comparaison Git, y compris leurs conventions de fin de ligne. `CODEOWNERS` demande une revue du propriétaire pour ces chemins et pour le code de CI. Cette revue n'est effectivement obligatoire que si une règle de protection de branche GitHub exige les approbations des propriétaires et le succès du check `pr-fast` ; ces réglages distants ne sont pas modifiés par cette phase hors ligne.

Pour reproduire **localement le seul contrôle synthétique** avec l'environnement verrouillé : `python ci/pr_fast.py`. Sur Windows, le script impose le refus des opérations réseau Python mais n'offre pas l'isolation réseau du noyau utilisée par le runner Linux ; le résultat local ne prouve donc pas à lui seul l'absence absolue de trafic de tout code natif.

La reproduction empirique locale et les notebooks sont décrits dans [`PHASE5_REPRODUCTION.md`](PHASE5_REPRODUCTION.md). Ils ne sont pas exécutés dans `pr-fast`.
