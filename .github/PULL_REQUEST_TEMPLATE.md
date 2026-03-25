# Soumission de plugin Prisme

Merci de contribuer au catalogue Prisme ! Merci de remplir cette checklist avant de soumettre.

## Informations

- **Nom du plugin** :
- **ID** (`snake_case`) :
- **Version** :
- **Auteur / Organisation** :
- **Licence** :
- **Description courte** :

## Checklist

### Fichiers
- [ ] `plugins/<id>.prm` ajouté
- [ ] Entrée ajoutée dans `registry.json`
- [ ] `sha256` dans `registry.json` correspond au fichier `.prm`
- [ ] `prm_url` pointe vers le bon chemin dans ce repo

### Qualité du plugin
- [ ] Le `manifest.json` est complet (`id`, `label`, `icon`, `color`, `description`, `version`, `author`)
- [ ] L'`id` est unique et en `snake_case`
- [ ] Le plugin implémente `teardown()` pour nettoyer les layers MapLibre
- [ ] Aucune donnée personnelle n'est collectée sans consentement explicite
- [ ] Les requêtes réseau utilisent des APIs publiques ou documentées
- [ ] Le code est lisible et commenté

### Sécurité
- [ ] Aucun `eval()` ou `new Function()` sur des données distantes non validées
- [ ] Aucune clé API ou secret dans le code
- [ ] Les URLs appelées sont déclarées dans la description

## Description des données utilisées

> Expliquez d'où viennent les données, leur licence, leur fréquence de mise à jour.

## Captures d'écran

> Ajoutez une capture de votre plugin en action (optionnel mais fortement recommandé).
