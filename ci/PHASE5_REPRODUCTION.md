# Phase 5 — données contrôlées et reproductions locales

`controlled_reproduction.py` fournit une liste fermée de cas. Il n'acquiert aucune donnée et ne modifie aucun fichier de recherche gelé. Son inventaire lit le manifeste G4, vérifie tailles et SHA-256 des fichiers locaux, et distingue les sources manquantes des sources sans fichier prévu. Les quatre sources IEF/GLD G4 manquent encore dans `C:\Users\ab\Finance` ; cette absence interdit une nouvelle reproduction locale G4.2 et ne retire rien au rapport historique gelé.

## Exécution

Depuis le worktree de gouvernance, avec Python 3.11.5 et les versions de `ci/pr-fast.lock.json`, `ci/pilots.lock.json` et `ci/notebooks.lock.json` :

```powershell
python ci/controlled_reproduction.py inventory --archive-root C:\Users\ab\Finance
python ci/controlled_reproduction.py run --case fr-07 --archive-root C:\Users\ab\Finance --output-dir C:\chemin\hors-depot\fr-07-run-01
python ci/controlled_reproduction.py run --case positive-c1-c2 --archive-root C:\Users\ab\Finance --output-dir C:\chemin\hors-depot\c1-c2-run-01
```

Chaque répertoire de sortie doit être **nouveau** et extérieur aux deux worktrees. Un échec écrit un rapport daté dans ce répertoire et ne le remplace jamais. Le runner vérifie le commit et la propreté du worktree historique, les gels antérieurs, l'environnement requis, les empreintes des entrées avant et après l'exécution, et l'identité du runner lui-même. Il refuse une entrée manquante ou révisée. Les rapports et notebooks exécutés restent hors Git.

Cas admis : les trois pilotes de phase 3 (`synthetic-ledger`, `positive-c1-c2`, `blocked-2025-2026`), les sept notebooks FR-01 à FR-07, le notebook descriptif `fr-eda-01` et la reconstruction `rl-eda-01`. Le notebook `00_test_R.ipynb` est un essai d'environnement sans résultat scientifique ; aucun autre script ou notebook n'est découvert automatiquement. Le blocage C1–C2 2025–2026 est reproduit comme **non-évaluabilité**, sans calcul de performance.

Les notebooks FR utilisent une copie temporaire en lecture seule du ZIP Fama–French dont le SHA-256 est gelé. `rl-eda-01` utilise un miroir temporaire du script et du manifeste issus des **blobs Git G4**, plus cinq copies contrôlées des sources. Ses quatre fichiers dérivés doivent correspondre au manifeste gelé. Les fins de ligne Windows du checkout changent l'empreinte du script incluse dans `reconstruction_metadata.json` ; l'emploi du blob Git original restaure l'identité de ce rapport sans modifier le code historique. Les sorties visuelles et textuelles des notebooks ne sont pas comparées octet pour octet à leurs cellules archivées : un passage atteste l'exécution complète et les assertions intégrées, avec une portée scientifique inchangée.

Les pilotes historiques réutilisent `pilot_reproduction.py`, qui compare leurs sorties et verdicts aux enregistrements gelés. Les notebooks utilisent un noyau local et un garde Python qui n'autorise que les connexions de boucle locale nécessaires à Jupyter. Sous Windows, cela **ne constitue pas** une isolation réseau du noyau ni un montage de la source originale en lecture seule ; les scripts gelés sont inspectés et allowlistés, les notebooks n'accèdent qu'aux copies temporaires, et les empreintes originales sont revérifiées après l'exécution. Pour une garantie matérielle d'absence de réseau et d'écriture source, exécuter le même protocole dans un environnement isolé avec montage des données en lecture seule. Aucune reproduction locale n'est présentée comme indépendante d'une autre machine.
