# Règles d'immuabilité et de succession

Version de gouvernance : 1.0. Ces règles s'appliquent aux futurs enregistrements et à la conservation des jalons déjà publiés. Elles n'amendent pas rétroactivement les protocoles historiques.

1. **Identifier le gel.** Un protocole gelé est désigné par sa branche, son commit, son chemin et, lorsqu'elle existe, son empreinte SHA-256. Les fichiers bruts exclus de Git sont désignés par identifiant de manifeste, chemin de conservation, empreinte et millésime. Un nom de branche seul est insuffisant car sa tête peut avancer.
2. **Conserver les octets historiques.** Ne pas modifier, normaliser, régénérer ni remplacer en place un protocole, une configuration, un résultat ou un manifeste gelé. Cela vaut aussi pour les conclusions négatives et les artefacts de blocage. La branche et le commit historiques restent citables.
3. **Publier un successeur pour toute correction.** Une erreur de transcription, d'encodage, de source ou de calcul reçoit un nouvel objet versionné avec lien `supersedes`, motif, comparaison des différences et incidence scientifique. Le prédécesseur reste accessible. Un changement de question, seuil, fenêtre, données, objectif ou comparateur est un nouveau protocole, non un simple correctif.
4. **Distinguer les données brutes des tranches causales.** Un fournisseur peut réviser métadonnées ou valeurs historiques. Conserver l'empreinte des octets acquis et, si le protocole le prévoit, celle de la projection causalement admissible consommée par l'analyse. Une acquisition actuelle n'est pas automatiquement interchangeable avec le millésime gelé.
5. **Ne jamais promouvoir une reproduction absente.** Un rapport CI historique demeure une preuve historique ; la reproduction locale actuelle exige les entrées déclarées, les contrôles d'empreintes et les sorties reconstruites. Une entrée manquante se note `non disponible localement`, sans invalider ni confirmer à nouveau le verdict passé.
6. **Préserver les portes et les résultats négatifs.** Un blocage de données, un contrôle qui échoue, une égalité dynamique–myope et un résultat post hoc sont conservés avec leur frontière d'interprétation. Aucune cellule interrompue n'est remplacée par une valeur extrapolée ; aucune période déjà consultée n'est renommée « holdout ».
7. **Tracer l'environnement sans exiger un moteur nouveau.** Pour les futurs enregistrements, consigner commit de code, versions utiles, plateforme, horodatage, empreintes et identifiants de run. Une absence historique est notée explicitement ; elle ne justifie pas de réexécuter une expérience pendant cette phase de gouvernance.

## Application immédiate au dossier

- Le worktree de gouvernance dérive du commit G4 `ce73b12` ; il ne fusionne ni ne réécrit `main`, `research-overview` ou `research/g4-problem-redesign`.
- Les six fichiers G4 contenant `�` dans les blobs Git et leurs versions lisibles dans le fragment local restent des témoins **distincts**. Toute réparation future devra comparer leurs différences sémantiques puis créer un successeur explicite.
- Le validateur `RL/scripts/g4_protocol_gate.py` et son rapport `readiness_report.json` restent la porte historique G4.1. Leur divergence avec la configuration G4.2 courante est signalée dans le registre, sans changement de code.
- Les quatre entrées G4 IEF/GLD absentes des chemins locaux déclarés restent manquantes pour une reproduction locale actuelle ; les verdicts et empreintes G4.2 déjà publiés restent inchangés.
