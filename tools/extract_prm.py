#!/usr/bin/env python3
"""
Prisme Plugin Extractor — Extrait le contenu d'un fichier .prm.

Usage:
  python extract_prm.py <plugin.prm>                # extrait dans ./<plugin_id>/
  python extract_prm.py <plugin.prm> -o <dossier>   # extrait dans le dossier spécifié
"""

import sys
import os
import io
import json
import zipfile

# Forcer UTF-8 sur Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')  # type: ignore
if sys.stderr.encoding != 'utf-8':
    sys.stderr.reconfigure(encoding='utf-8')  # type: ignore

MAGIC_START = bytes([0x50, 0x52, 0x49, 0x53, 0x4D, 0x45])         # PRISME
MAGIC_END   = bytes([0x42, 0x59, 0x20, 0x4B, 0xC9, 0x4C, 0x49, 0x41, 0x4E])  # BY KÉLIAN


def error(msg: str) -> None:
    print(f'✗ {msg}')
    sys.exit(1)


def extract_prm(prm_path: str, output_dir: str | None = None) -> None:
    print(f'\nPrisme Plugin Extractor')
    print(f'Fichier : {os.path.abspath(prm_path)}\n')

    with open(prm_path, 'rb') as f:
        data = f.read()

    # Vérifier les magic numbers
    if not data.startswith(MAGIC_START):
        error('Magic number de début invalide — ce fichier n\'est pas un .prm Prisme')

    if not data.endswith(MAGIC_END):
        error('Magic number de fin invalide — fichier corrompu ou incomplet')

    # Reconstruire le ZIP (PRISME remplace PK, il faut le remettre)
    footer_pos = data.rfind(MAGIC_END)
    zip_data = b'PK' + data[len(MAGIC_START):footer_pos]

    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_data))
    except zipfile.BadZipFile:
        error('Le contenu interne n\'est pas une archive ZIP valide')

    # Déterminer le dossier de sortie
    if output_dir is None:
        # Essayer de lire l'id du manifest pour nommer le dossier
        try:
            manifest = json.loads(zf.read('manifest.json'))
            plugin_id = manifest.get('id', '')
        except Exception:
            plugin_id = ''

        if plugin_id:
            output_dir = os.path.join(os.getcwd(), plugin_id)
        else:
            base = os.path.splitext(os.path.basename(prm_path))[0]
            output_dir = os.path.join(os.getcwd(), base)

    # Créer le dossier
    os.makedirs(output_dir, exist_ok=True)

    # Extraire tous les fichiers
    print(f'── Extraction dans {output_dir} ──\n')
    for name in zf.namelist():
        target = os.path.join(output_dir, name)
        os.makedirs(os.path.dirname(target) or output_dir, exist_ok=True)

        content = zf.read(name)
        with open(target, 'wb') as out:
            out.write(content)

        size = len(content)
        if size >= 1024:
            print(f'  ✓ {name} ({size / 1024:.1f} KB)')
        else:
            print(f'  ✓ {name} ({size} octets)')

    # Formater le manifest.json pour la lisibilité
    manifest_path = os.path.join(output_dir, 'manifest.json')
    if os.path.isfile(manifest_path):
        try:
            with open(manifest_path, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
            with open(manifest_path, 'w', encoding='utf-8') as f:
                json.dump(manifest, f, ensure_ascii=False, indent=2)
                f.write('\n')
        except Exception:
            pass

    print(f'\n✓ {len(zf.namelist())} fichier(s) extrait(s) dans {output_dir}')


def main() -> None:
    if len(sys.argv) < 2:
        print('Usage: python extract_prm.py <plugin.prm>')
        print('       python extract_prm.py <plugin.prm> -o <dossier>')
        sys.exit(1)

    prm_path = sys.argv[1]
    output_dir = None

    if '-o' in sys.argv:
        idx = sys.argv.index('-o')
        if idx + 1 < len(sys.argv):
            output_dir = sys.argv[idx + 1]
        else:
            error('Option -o requiert un chemin de dossier')

    if not os.path.isfile(prm_path):
        error(f'Fichier introuvable : {prm_path}')

    extract_prm(prm_path, output_dir)


if __name__ == '__main__':
    main()
