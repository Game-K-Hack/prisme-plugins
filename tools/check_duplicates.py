#!/usr/bin/env python3
"""Vérifie qu'il n'y a pas d'IDs dupliqués dans registry.json."""

import json, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

with open(os.path.join(ROOT, 'registry.json'), encoding='utf-8') as f:
    registry = json.load(f)

ids = [e['id'] for e in registry if 'id' in e]
dupes = {i for i in ids if ids.count(i) > 1}

if dupes:
    print(f'✗ IDs dupliqués trouvés : {", ".join(dupes)}')
    sys.exit(1)

print(f'✓ Aucun doublon — {len(ids)} plugin(s) dans le registre')
