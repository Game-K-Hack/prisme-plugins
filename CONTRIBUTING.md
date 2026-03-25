# Contribuer au catalogue Prisme

## Prérequis

- [Prisme](https://github.com/Game-K-Hack/prisme) installé
- Python 3.10+
- Git

## Créer un plugin

### 1. Structure du dossier

```
mon-plugin/
├── manifest.json   ← métadonnées obligatoires
└── plugin.js       ← code du plugin
```

### 2. manifest.json

```json
{
  "id": "mon_plugin",
  "label": "Mon Plugin",
  "icon": "Star",
  "color": "#6366f1",
  "description": "Description courte (1-2 phrases)",
  "version": "1.0.0",
  "author": "Votre_nom_d_utilisateur_GitHub",
  "license": "MIT",
  "tags": ["catégorie"],
  "settings": []
}
```

**Règles pour l'`id` :**
- `snake_case` uniquement (`mon_plugin`, pas `MonPlugin` ni `mon-plugin`)
- Unique dans tout le catalogue
- Ne peut plus changer une fois publié
- L'auteur (`author`) doit correspondre à votre nom d'utilisateur GitHub

### Champ `icon` — deux formats acceptés

**Format 1 — Nom d'icône Lucide** (recommandé)

Utilisez le nom PascalCase exact depuis [lucide.dev/icons](https://lucide.dev/icons/) :

```json
{ "icon": "Fuel" }
{ "icon": "Train" }
{ "icon": "Zap" }
```

> ⚠️ La casse est importante : `"fuel"` ou `"FUEL"` ne fonctionnent pas, il faut `"Fuel"`.

Icônes utiles pour des plugins de données françaises :

| Icône | Nom |
|---|---|
| Transport | `Train`, `Bus`, `Car`, `Bike`, `Plane`, `Ship` |
| Énergie | `Fuel`, `Zap`, `PlugZap`, `Sun`, `Wind`, `Flame` |
| Santé | `Hospital`, `Pill`, `Heart`, `Stethoscope` |
| Nature | `Trees`, `Waves`, `Droplets`, `Thermometer`, `Cloud` |
| Infrastructure | `Construction`, `Landmark`, `Building`, `Radio` |
| Services | `Vote`, `BookOpen`, `Package`, `ShoppingCart` |

**Format 2 — URL d'image**

Pour une icône personnalisée (SVG ou PNG), fournissez une URL absolue ou un data URI :

```json
{ "icon": "https://exemple.com/mon-icone.svg" }
{ "icon": "https://exemple.com/logo.png" }
{ "icon": "data:image/svg+xml;base64,..." }
```

Recommandations si vous utilisez une URL :
- Préférez le SVG (vectoriel, s'adapte à toutes les tailles)
- Fond transparent obligatoire
- Taille recommandée : 48×48 px minimum
- L'image doit être hébergée de façon pérenne (GitHub raw, CDN…)
- Les data URIs en base64 fonctionnent mais alourdissent le `.prm`

### 3. plugin.js

Le plugin est un objet JavaScript retourné par une IIFE :

```js
({
  // Appelé quand l'utilisateur active le plugin
  setup(map) {
    map.addSource('mon_source', {
      type: 'geojson',
      data: { type: 'FeatureCollection', features: [] }
    })
    map.addLayer({
      id: 'mon_layer',
      type: 'circle',
      source: 'mon_source',
      paint: { 'circle-radius': 6, 'circle-color': '#6366f1' }
    })
  },

  // OBLIGATOIRE : nettoyer ce que setup() a créé
  teardown(map) {
    if (map.getLayer('mon_layer')) map.removeLayer('mon_layer')
    if (map.getSource('mon_source')) map.removeSource('mon_source')
  }
})
```

**APIs disponibles dans plugin.js :**

| Global | Description |
|---|---|
| `window.__PRISME_SELECT_FEATURE__(pluginId, props)` | Ouvre le panneau détail |
| `window.__PRISME_CLEAR_FEATURE__(pluginId)` | Ferme le panneau détail |
| `window.__PRISME_GET_SETTING__(pluginId, key)` | Lit un paramètre utilisateur |
| `window.__PRISME_SET_PLUGIN_DATA__(pluginId, key, val)` | Partage des données avec l'UI |
| `window.__PRISME_REGISTER_ACTION__(pluginId, key, fn)` | Enregistre un bouton d'action |

### 4. Générer le .prm

```bash
# Depuis le dossier Prisme
python tools/build-prm.py mon-plugin/
```

Cela génère `mon-plugin.prm`.

---

## Soumettre au catalogue

### 1. Forker ce repo

```bash
git clone https://github.com/Game-K-Hack/prisme-plugins
cd prisme-plugins
```

### 2. Ajouter votre plugin

```bash
python tools/add_plugin.py /chemin/vers/mon-plugin.prm
```

Ce script :
- Calcule le SHA256
- Copie le `.prm` dans `plugins/`
- Ajoute l'entrée dans `registry.json`

### 3. Valider localement

```bash
python tools/validate_registry.py
```

### 4. Créer une Pull Request

```bash
git checkout -b add-mon-plugin
git add plugins/mon_plugin.prm registry.json
git commit -m "feature: add Mon Plugin"
git push origin add-mon-plugin
```

Ouvrez une PR sur GitHub. La GitHub Action vérifiera automatiquement votre soumission.

---

## Badges de confiance

| Badge | Description |
|---|---|
| ✅ **Vérifié** | Code audité manuellement par l'équipe Prisme |
| 🔵 **Communautaire** | Soumis via PR, non audité en profondeur |
| ⚠️ **Local** | Importé manuellement, non répertorié |

Les plugins **Vérifiés** sont installés sans avertissement.
Les plugins **Communautaires** affichent un avertissement à l'installation.

---

## Règles de publication

- Pas de clés API en dur dans le code
- Pas de collecte de données personnelles sans consentement explicite
- Les sources de données doivent être publiques ou librement accessibles
- `teardown()` est obligatoire
- L'`id` ne doit pas commencer par `prisme_` (réservé aux plugins officiels)
