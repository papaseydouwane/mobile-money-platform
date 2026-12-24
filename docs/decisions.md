# Journal des décisions

Une entrée par choix structurant, à rédiger avec tes propres mots.

## Modèle

### AAAA-MM-JJ : titre

- **Question :**
- **Options :**
- **Choix :**
- **Raison :**

## Lot 1 : questions à traiter

- Pourquoi une génération reproductible, et pourquoi un aléatoire propre à chaque jour ?
- Pourquoi une photo quotidienne des agents plutôt qu'un fichier unique ?
- Pourquoi injecter des défauts, et pourquoi des doublons entre deux fichiers ?
- Pourquoi séparer les étiquettes de fraude des transactions ?
- Pourquoi un schéma PyArrow explicite plutôt que l'inférence de pandas ?

## Lot 2 : questions à traiter

- Pourquoi la clé de bronze est-elle la position dans le fichier, et non `transaction_id` ?
- Pourquoi un MERGE plutôt qu'un `dropDuplicates` suivi d'un INSERT ?
- Pourquoi refuser de remplacer un fichier déjà livré ?
- Pourquoi une table de rejets, et pourquoi un agent manquant n'est-il pas un rejet ?
- Pourquoi garder l'historique des agents, mais pas celui des clients ?
