# G4.2 — récupération des artefacts causaux, 27 novembre 2026

**Statut documentaire :** successeur de `G4_RECONCILIATION.md` et de `LOCAL_STORE_STATUS_2026-11-27.md` pour la disponibilité des objets G4.2. Les observations antérieures restent des états historiques datés. Aucun protocole ni résultat gelé n'a été réécrit.

## Ce qui est récupéré et vérifié

Deux artefacts `g4-source-semantic-audit` ont été récupérés depuis les exécutions GitHub Actions [43056193204](https://github.com/MOSSAWIII/ai-financial-risk-reliability/actions/runs/43056193204) et [43056556439](https://github.com/MOSSAWIII/ai-financial-risk-reliability/actions/runs/43056556439). Leurs archives ZIP ont été contrôlées avant toute extraction : chemins, doublons, liens symboliques, taille et SHA-256. Les deux archives ont été conservées, avec leurs rapports et leur JSONL, sous forme d'objets immuables adressés par contenu dans le stockage causal G4 local et sa copie sur `D:`.

| Exécution | Artefact | Commit de tête | SHA-256 du ZIP |
|---|---:|---|---|
| 43056193204 | 13871098312 | `7b44668660b52e66df5a60856b8575740a684502` | `4f2dff1f6a30378505291e528cf48b42b56d6a7f089ebc40b566e74814e62a82` |
| 43056556439 | 13871018691 | `448629f42ffa27c5d87d7cc15c96d82b10b5fac4` | `2495efc8be90fabfcc5d9998a4dc4efded1b3aa152f30760fb4cc6ba548c5752` |

Les quatre tranches causales sont **identiques octet pour octet entre les deux artefacts** et concordent avec le snapshot et le rapport G4.2 gelés :

| Actif | Octets | SHA-256 causal |
|---|---:|---|
| SPY | 144 863 | `1a5113d3ef96d4681bf6045ab34cb3d287ae37fe2a8ca186f890ddba71641948` |
| IEF | 152 333 | `da6a037ec2b2b927874d991b4254019c3073b31566fc798818b28a6d2797f267` |
| GLD | 141 977 | `f1aa5a7075feb3c33a9a3de88c38f0cad8e21d7a89277a436250bdd9f4722305` |
| BIL | 145 063 | `bd1b75b96dd83c07d54a1b115114a162a7b4f5f16471f947f406d26f0656cb02` |

Le JSONL présent dans les deux artefacts est lui aussi identique octet pour octet : **959 lignes**, SHA-256 `dd95e2bd438fca90f9636cda3b8c7c86c1ab3b4e0c0834cc171f4af95fde9a0d`, égal au gel historique. Son rapport embarqué concorde sur les paramètres et les empreintes de sources. Cela vérifie la récupération du **résultat technique G4.2 historique** et fournit enfin les entrées locales nécessaires à sa reproduction. Cela ne constitue aucune comparaison de politiques ou performance RL.

## Recalcul local indépendant : limite exacte observée

`ci/g4_reproduction_gate.py` a relu les quatre objets locaux, reconstruit les transitions avec le constructeur historique inchangé, puis audité **chacune des 959 lignes** : dates de décision et de réalisation, ordre temporel, univers des actifs, caractéristiques, covariances et rendements bruts. Ce contrôle structurel passe. Sous **Windows CPython 3.11.5**, le JSONL reconstruit a le SHA-256 `d7d406ba23ee4a45279c88c73878eb5a70403f81ea214360124b4f554921310a`, différent du gel. Une comparaison champ par champ avec l'artefact récupéré trouve des différences dans les 959 lignes, exclusivement numériques, d'amplitude absolue maximale `8.326672684688674e-17`; aucun champ non numérique ne diffère. La tolérance `1e-15` est une analyse diagnostique **post hoc**, pas un changement du critère de reproduction exact.

Le workflow historique utilisait `ubuntu-latest` et Python `3.12`. Le constructeur G4.2 n'a pas changé entre le premier commit d'artefact `7b44668` et le gel `ce73b12`. Le système Windows local ne dispose actuellement ni d'une instance WSL fonctionnelle ni d'un moteur Docker actif, et son installation CPython 3.12 enregistrée est absente. La cause précise des derniers bits numériques reste donc **hypothèse d'environnement** (version Python, bibliothèque mathématique ou les deux), pas un fait démontré. Le gate conserve honnêtement le statut `DIVERGED_TRANSITIONS` tant que le hash exact n'est pas reproduit sur un environnement contrôlé. Étape suivante : recalcul **hors ligne** sous Ubuntu/Python 3.12 avec les quatre objets locaux montés en lecture seule, puis comparaison exacte au SHA gelé ; ne pas arrondir les chiffres ni modifier le code historique pour forcer une égalité.

## Ce que ces artefacts ne réparent pas

Les rapports `source_audit_report.json` des deux exécutions ont des SHA-256 différents. Les quatre empreintes brutes Yahoo diffèrent **entre les deux exécutions** et chacune diffère des empreintes brutes G4.1 gelées (`raw_sha_matches_g4_1: false` pour chaque actif). La projection causale est une transformation avec perte ; les octets bruts G4.1 ne peuvent pas être déduits de ces tranches. Les deux archives de distributions IEF/GLD sont également absentes localement. Le statut de **reproduction de l'audit des sources G4.1** demeure `BLOCKED_MISSING_FROZEN_RAW_SOURCES`. Les anciennes conclusions documentaires ne sont pas corrigées rétroactivement.

## Statuts de succession

| Objet | Statut au 27 novembre 2026 après récupération |
|---|---|
| Entrées causales G4.2 dans le stockage local `C:` et miroir `D:` | `RECOVERED_EXACT_AND_HASH_VERIFIED` |
| JSONL historique dans deux artefacts indépendants | `RECOVERED_EXACT_959_ROWS_AND_FROZEN_SHA_VERIFIED` |
| Recalcul local Windows/Python 3.11.5 | `STRUCTURALLY_VALID_NUMERICALLY_EQUIVALENT_EXACT_HASH_DIVERGED` |
| Recalcul hors ligne Ubuntu/Python 3.12 à partir des objets locaux | `NOT_YET_RUN` |
| Audit G4.1 depuis les octets bruts gelés | `BLOCKED_MISSING_FROZEN_RAW_SOURCES` |
| Évaluation de politique G4.2 | `NOT_AUTHORIZED_OR_PERFORMED` |

Les preuves machine spécifiques (chemins des objets, hashes des rapports, SHA bruts de chaque exécution et comparaison numérique détaillée) sont dans les rapports de récupération et de recalcul conservés hors dépôt. Le script `ci/g4_recover_artifacts.py` reprend le contrôle des archives et l'ingestion sans écrasement ; l'acquisition des ZIP a utilisé le réseau, tandis que l'ingestion et le recalcul se sont faits hors ligne.

## Statut de succession — reproduction exacte ultérieure le 27 novembre 2026

Le statut `NOT_YET_RUN` ci-dessus était exact au moment de cette récupération. Le document successeur [G4_OFFLINE_UBUNTU_REPRODUCTION_2026-11-27.md](G4_OFFLINE_UBUNTU_REPRODUCTION_2026-11-27.md) établit la reconstruction exacte, hors ligne pendant le calcul, des 959 transitions et du SHA-256 gelé sous Ubuntu/Python 3.12. Le blocage de l'audit brut G4.1 demeure inchangé.
