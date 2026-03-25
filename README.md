# Prisme Plugins

Catalogue officiel des plugins pour [Prisme](https://github.com/Game-K-Hack/prisme) — Dashboard National de données françaises en temps réel.

## Plugins disponibles

| Plugin | Auteur | Vérifié | Description |
|---|---|---|---|
| [Prix Carburants](plugins/fuel.prm) | Prisme Team | ✅ | Prix des carburants en France (data.gouv.fr) |

## Installer un plugin

Ouvrez Prisme → **Gérer les plugins** → onglet **Catalogue**.

Les plugins sont téléchargés et vérifiés automatiquement (SHA256).

## Publier votre plugin

Consultez [CONTRIBUTING.md](CONTRIBUTING.md) pour le guide complet.

En résumé :
```bash
# 1. Créez votre plugin avec les outils Prisme
python tools/build-prm.py mon-plugin/

# 2. Forkez ce repo et ajoutez votre plugin
python tools/add_plugin.py mon-plugin.prm

# 3. Ouvrez une Pull Request
```

## Format .prm

Les plugins Prisme utilisent le format `.prm` — une archive ZIP avec des magic numbers personnalisés :

- **Début :** `50 52 49 53 4D 45` (`PRISME` en ASCII)
- **Fin :** `42 59 20 4B C9 4C 49 41 4E`

Chaque `.prm` contient :
```
manifest.json   ← métadonnées (id, label, icon, settings…)
plugin.js       ← code du plugin (JavaScript)
```

## Licence

Ce repo est sous licence MIT. Chaque plugin conserve sa propre licence.
