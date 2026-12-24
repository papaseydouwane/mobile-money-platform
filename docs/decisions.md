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

## Lot 3 : questions à traiter

- Pourquoi reconstruire le SCD de type 2 depuis silver plutôt qu'utiliser `dbt snapshot` ?
- Pourquoi la table de faits pointe-t-elle vers une version d'agent, et non vers `agent_id` ?
- Pourquoi des lignes « inconnu » et « sans objet » plutôt que des clés nulles ?
- Pourquoi ne pas copier les noms et téléphones en gold, même masqués ?
- Pourquoi seule la table de faits est-elle incrémentale ?

## Lot 4 : questions à traiter

- Pourquoi contrôler entre les couches plutôt qu'à la fin ?
- Qu'est-ce qui mérite un arrêt, et qu'est-ce qui mérite un simple avertissement ?
- Pourquoi un masque en silver, mais pas en bronze ?
- Pourquoi une table d'habilitations plutôt qu'un groupe, et que ferait-on en entreprise ?
- Pourquoi séparer le droit de lire une table et celui de lire en clair ?

## Lot 5 : questions à traiter

- Pourquoi Airflow lance-t-il les traitements sans les exécuter lui-même ?
- Pourquoi une tâche par étape plutôt qu'une seule tâche pour tout le job ?
- Pourquoi relancer un chargement, mais jamais un contrôle ?
- Pourquoi un compte technique, et quels droits lui a-t-on refusés ?
- Pourquoi laisser un paramètre choisir le dossier du code était-il dangereux ?
- Pourquoi un tirage pouvait-il différer entre Windows et Linux malgré la même graine ?

## Lot 6 : questions à traiter

- Pourquoi la CI construit-elle gold dans un autre catalogue ?
- Pourquoi une PR venant d'une copie du dépôt ne reçoit-elle pas les secrets ?
- Pourquoi importer les données dans Power BI plutôt que d'interroger Databricks à chaque clic ?
- Pourquoi versionner le rapport en fichiers texte ?
- Si le projet passait en production, que changerais-tu en premier ?
