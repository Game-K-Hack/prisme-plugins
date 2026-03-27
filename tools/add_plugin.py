#!/usr/bin/env python3
"""
Ajoute un plugin au registre en calculant son SHA256 automatiquement.

Usage:
  python tools/add_plugin.py <chemin/vers/plugin.prm> [--verified]
"""

import sys, os, json, hashlib, shutil, re

# Forcer UTF-8 sur Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')  # type: ignore
if sys.stderr.encoding != 'utf-8':
    sys.stderr.reconfigure(encoding='utf-8')  # type: ignore

ROOT        = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY    = os.path.join(ROOT, 'registry.json')
PLUGINS_DIR = os.path.join(ROOT, 'plugins')
GITHUB_RAW  = 'https://raw.githubusercontent.com/Game-K-Hack/prisme-plugins/main/plugins'

MAGIC_START = bytes([0x50, 0x52, 0x49, 0x53, 0x4D, 0x45])
MAGIC_END   = bytes([0x42, 0x59, 0x20, 0x4B, 0xC9, 0x4C, 0x49, 0x41, 0x4E])

if len(sys.argv) < 2:
    print('Usage: python tools/add_plugin.py <plugin.prm> [--verified]')
    sys.exit(1)

prm_path = sys.argv[1]
verified = '--verified' in sys.argv

if not os.path.isfile(prm_path):
    print(f'✗ Fichier introuvable : {prm_path}')
    sys.exit(1)

# Vérifier le magic number
with open(prm_path, 'rb') as f:
    data = f.read()

if not data.startswith(MAGIC_START):
    print('✗ Magic number de début invalide — ce fichier n\'est pas un .prm Prisme')
    sys.exit(1)

if not data.endswith(MAGIC_END):
    print('✗ Magic number de fin invalide — fichier corrompu ou incomplet')
    sys.exit(1)

# Extraire le ZIP (entre les deux magic numbers)
import zipfile, io
zip_data = b'PK' + data[len(MAGIC_START):-len(MAGIC_END)]

try:
    zf = zipfile.ZipFile(io.BytesIO(zip_data))
    manifest_raw = zf.read('manifest.json')
    manifest = json.loads(manifest_raw)
except Exception as e:
    print(f'✗ Impossible de lire le manifest : {e}')
    sys.exit(1)

plugin_id = manifest.get('id', '')
if not plugin_id or not re.match(r'^[a-z][a-z0-9_]*$', plugin_id):
    print(f'✗ ID invalide : "{plugin_id}" (doit être en snake_case)')
    sys.exit(1)

# SHA256
sha256 = hashlib.sha256(data).hexdigest()

# Copier dans plugins/ (sauf si le fichier est déjà à destination)
dest = os.path.join(PLUGINS_DIR, f'{plugin_id}.prm')
if os.path.abspath(prm_path) != os.path.abspath(dest):
    shutil.copy2(prm_path, dest)
    print(f'✓ Copié → plugins/{plugin_id}.prm')
else:
    print(f'✓ Fichier déjà dans plugins/{plugin_id}.prm')

# Lire registry existant
with open(REGISTRY, encoding='utf-8') as f:
    registry = json.load(f)

# Vérifier doublon
if any(e['id'] == plugin_id for e in registry):
    print(f'⚠ ID "{plugin_id}" déjà dans le registre — mise à jour')
    registry = [e for e in registry if e['id'] != plugin_id]

# Construire l'entrée
entry = {
    'id':          plugin_id,
    'label':       manifest.get('label', ''),
    'icon':        manifest.get('icon', 'Package'),
    'color':       manifest.get('color', '#6366f1'),
    'description': manifest.get('description', ''),
    'version':     manifest.get('version', '0.0.1'),
    'author':      manifest.get('author', ''),
    'verified':    verified,
    'prm_url':     f'{GITHUB_RAW}/{plugin_id}.prm',
    'sha256':      sha256,
    'repository':  '',
    'license':     manifest.get('license', ''),
    'tags':        manifest.get('tags', []),
    'min_prisme_version': manifest.get('min_prisme_version', '0.1.0'),
}

registry.append(entry)

with open(REGISTRY, 'w', encoding='utf-8') as f:
    json.dump(registry, f, ensure_ascii=False, indent=2)

print(f'✓ Entrée ajoutée dans registry.json')
print(f'  id       : {plugin_id}')
print(f'  label    : {entry["label"]}')
print(f'  verified : {verified}')
print(f'  sha256   : {sha256[:16]}…')
print(f'\n✓ Prêt ! Commitez plugins/{plugin_id}.prm + registry.json')
