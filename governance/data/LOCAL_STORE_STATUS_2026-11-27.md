# État du stockage scientifique local — 27 novembre 2026

Le dépôt historique `C:\Users\ab\Finance` conserve les fichiers sources originaux. Le nouveau stockage adressé par SHA-256 est sous `data/processed/science_store` ; sa copie indépendante est sous `D:\ai-financial-risk-reliability-data-backup\2026-11-27\science_store`. Les deux emplacements ont été relus et contrôlés par empreinte après copie. Les originaux n'ont été ni déplacés ni remplacés.

Le manifeste G4 contient **55 entrées** : 49 ont leurs octets locaux attendus, quatre sources IEF/GLD sont absentes et deux entrées ont le statut bloqué sans fichier local déclaré. Les 49 entrées présentes représentent **56 fichiers distincts** et **87 221 388 octets** copiés dans chacun des deux stockages. Un fichier intermédiaire additionnel, `data/interim/rl_audit_probe.json` (54 458 octets ; SHA-256 `b8ebc0bd42f26a237d0a9f1273dc44ef9ab09ddffc743bee3f18f80cc39afb71`), n'est pas dans le manifeste : il reste `UNCLASSIFIED_NOT_AUTHORIZED` et n'est pas une entrée scientifique utilisable.

La projection causale G4.2 possède un snapshot distinct : les objets SPY et BIL sont présents et identiques sur `C:` et `D:`. Les objets IEF et GLD manquent encore. Le gate G4 lit **ces objets locaux par défaut** ; l'audit du fournisseur brut est une opération séparée. Aucun fournisseur externe n'est consulté par le calcul. Le stockage est donc opérationnel pour les données présentes, mais la couverture G4.2 n'est pas complète.

Ces chiffres décrivent l'état local observé à cette date, pas une garantie perpétuelle. Tout futur calcul doit résoudre les IDs et revérifier les SHA-256. La récupération des deux objets causaux IEF/GLD doit conserver leur provenance et leurs empreintes gelées ; une version différente constitue un nouveau snapshot, non une substitution silencieuse.

## Statut de succession documentaire — récupération ultérieure le 27 novembre 2026

La couverture G4.2 décrite ci-dessus était incomplète au moment de ce relevé. Le document successeur [G4_ARTIFACT_RECOVERY_2026-11-27.md](../phase6/G4_ARTIFACT_RECOVERY_2026-11-27.md) consigne la récupération vérifiée des quatre tranches causales et des deux artefacts historiques. Le manifeste des sources brutes G4.1 reste incomplet.
