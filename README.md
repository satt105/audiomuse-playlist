# Noms propres (plugin AudioMuse-AI)

Retire `_automatic`, `_instant` et les `_` des noms de playlists dans Navidrome.

- Tâche `plugin.noms_propres.renommer`, planifiée à 3 h 30 (Administration > Scheduled Tasks).
- L'ancien lot est supprimé uniquement quand un nouveau lot est arrivé.
- Une playlist renommée à la main n'est plus suivie : elle est conservée.
- Les playlists `_instant` sont renommées, jamais supprimées.

Dépôt à ajouter dans AudioMuse (Plugins > Repositories) :
`https://raw.githubusercontent.com/satt105/audiomuse-playlist/main/manifest.json`

Le dépôt doit rester en ligne et public : AudioMuse y retélécharge le plugin quand son conteneur est recréé.
