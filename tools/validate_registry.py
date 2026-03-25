#!/usr/bin/env python3
"""
Valide registry.json :
- Structure de chaque entrée
- SHA256 de chaque .prm présent dans plugins/
- Cohérence des champs obligatoires
"""

import json
import sys
import hashlib
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY_PATH = os.path.join(ROOT, 'registry.json')
PLUGINS_DIR   = os.path.join(ROOT, 'plugins')

REQUIRED = ['id', 'label', 'icon', 'color', 'description', 'version',
            'author', 'verified', 'prm_url', 'sha256']

errors  = []
ok_count = 0

def err(msg: str) -> None:
    errors.append(msg)
    print(f'  ✗ {msg}')

def ok(msg: str) -> None:
    global ok_count
    ok_count += 1
    print(f'  ✓ {msg}')


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()


print('── Validation de registry.json ──\n')

with open(REGISTRY_PATH, encoding='utf-8') as f:
    registry = json.load(f)

if not isinstance(registry, list):
    print('✗ registry.json doit être un tableau JSON')
    sys.exit(1)

ids_seen = set()

for i, entry in enumerate(registry):
    print(f'[{i}] {entry.get("id", "??")} — {entry.get("label", "??")}')

    # Champs requis
    for field in REQUIRED:
        if field not in entry:
            err(f"Champ manquant : '{field}'")
        else:
            ok(field)

    # ID unique
    pid = entry.get('id', '')
    if pid in ids_seen:
        err(f"ID dupliqué : '{pid}'")
    ids_seen.add(pid)

    # Vérification SHA256 si le .prm est présent localement
    prm_path = os.path.join(PLUGINS_DIR, f'{pid}.prm')
    if os.path.isfile(prm_path):
        actual   = sha256_file(prm_path)
        expected = entry.get('sha256', '')
        if actual == expected:
            ok(f'sha256 vérifié ({actual[:12]}…)')
        else:
            err(f'sha256 INCORRECT — attendu {expected[:12]}…, obtenu {actual[:12]}…')
    else:
        print(f'  ⚠ plugins/{pid}.prm absent localement — sha256 non vérifié')

    print()

print(f'── Résultat : {ok_count} OK, {len(errors)} erreur(s) ──')

if errors:
    print('\nErreurs :')
    for e in errors:
        print(f'  • {e}')
    sys.exit(1)
else:
    print('\n✓ Registry valide !')
