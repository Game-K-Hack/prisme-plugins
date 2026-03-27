#!/usr/bin/env python3
"""
Valide un ou plusieurs fichiers .prm Prisme :
- Format binaire (magic numbers + archive ZIP)
- manifest.json : champs requis, formats, validation de l'icon
- plugin.js : setup(), teardown(), règles de sécurité

Usage:
  python tools/validate_prm.py plugins/plugin.prm [plugins/autre.prm ...]
  python tools/validate_prm.py plugins/          # valide tous les .prm du dossier
"""

import sys
import os

# Forcer UTF-8 sur Windows (cp1252 ne gère pas ✓, ✗, ─, etc.)
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')  # type: ignore
if sys.stderr.encoding != 'utf-8':
    sys.stderr.reconfigure(encoding='utf-8')  # type: ignore
import json
import re
import zipfile
import io
import glob
import urllib.request
import urllib.error
import urllib.parse

MAGIC_START = bytes([0x50, 0x52, 0x49, 0x53, 0x4D, 0x45])         # PRISME
MAGIC_END   = bytes([0x42, 0x59, 0x20, 0x4B, 0xC9, 0x4C, 0x49, 0x41, 0x4E])  # BY KÉLIAN

REQUIRED_FIELDS = ['id', 'label', 'icon', 'color', 'description', 'version', 'author', 'license', 'tags']

SEMVER_RE      = re.compile(r'^\d+\.\d+\.\d+$')
HEX_COLOR_RE   = re.compile(r'^#[0-9a-fA-F]{6}$')
SNAKE_CASE_RE  = re.compile(r'^[a-z][a-z0-9_]*$')
PASCAL_CASE_RE = re.compile(r'^[A-Z][A-Za-z0-9]+$')
DATA_URI_RE    = re.compile(r'^data:image/(svg\+xml|png|jpeg|gif|webp|x-icon)(;base64)?,')
IMAGE_EXT_RE   = re.compile(r'\.(svg|png|jpg|jpeg|gif|webp|ico)(\?.*)?$', re.IGNORECASE)

# Patterns de clés API en dur
API_KEY_RE = re.compile(
    r'(?:api[_\-]?key|apikey|api[_\-]?secret|access[_\-]?token)\s*[=:]\s*["\'][A-Za-z0-9_\-]{16,}["\']'
    r'|Authorization:\s*["\']?(?:Bearer|Token)\s+[A-Za-z0-9._\-]{20,}',
    re.IGNORECASE,
)

# Patterns JavaScript interdits
FORBIDDEN_JS = [
    (re.compile(r'\beval\s*\('),          'eval() interdit'),
    (re.compile(r'document\.cookie'),      'accès aux cookies interdit'),
    (re.compile(r'document\.write\s*\('), 'document.write() interdit'),
    (re.compile(r'window\.location\s*='), 'redirection window.location interdite'),
    (re.compile(r'new\s+WebSocket\s*\('), 'WebSocket non autorisé'),
]


def _pascal_to_kebab(name: str) -> str:
    """Convertit PascalCase → kebab-case (pour l'API Lucide)."""
    return re.sub(r'(?<!^)(?=[A-Z])', '-', name).lower()


class PrmValidator:

    def __init__(self, path: str, registry: list[dict] | None = None):
        self.path     = path
        self.name     = os.path.basename(path)
        self.registry = registry or []          # entrées de registry.json
        self.errors:   list[str] = []
        self.warnings: list[str] = []

    # ── Helpers d'affichage ────────────────────────────────────────────────

    def err(self, msg: str) -> None:
        self.errors.append(msg)
        print(f'  ✗ {msg}')

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)
        print(f'  ⚠ {msg}')

    def ok(self, msg: str) -> None:
        print(f'  ✓ {msg}')

    # ── Validation de l'icon ───────────────────────────────────────────────

    def validate_icon(self, icon: str) -> None:
        """
        Trois formats acceptés :
          1. data URI image  (data:image/...)
          2. URL HTTP/HTTPS  pointant vers une image
          3. Nom PascalCase  d'une icône Lucide existante

        Tout autre format (lien relatif, texte libre, casse incorrecte…) est refusé.
        """

        # 1. data URI
        if DATA_URI_RE.match(icon):
            self.ok('icon : data URI image valide')
            return

        # 2. URL absolue
        if icon.startswith('http://') or icon.startswith('https://'):
            self._validate_image_url(icon)
            return

        # 3. Nom Lucide PascalCase
        if PASCAL_CASE_RE.match(icon):
            self._validate_lucide_icon(icon)
            return

        # Aucun format valide — messages d'erreur contextuels
        if '/' in icon or icon.startswith('www.'):
            self.err(
                f'icon : "{icon[:80]}" ressemble à une URL mais n\'est pas absolue — '
                'utilisez une URL commençant par https://'
            )
        elif icon and icon[0].islower():
            self.err(
                f'icon : "{icon}" — les noms Lucide sont en PascalCase '
                f'(ex: "Fuel", pas "fuel")'
            )
        else:
            self.err(
                f'icon : format non reconnu — attendu :\n'
                '          • Nom Lucide PascalCase  (ex: "Fuel", "Train")\n'
                '          • URL image absolue       (ex: "https://…/icon.svg")\n'
                '          • data URI image          (ex: "data:image/svg+xml;base64,…")'
            )

    def _validate_image_url(self, url: str) -> None:
        """Vérifie qu'une URL HTTP pointe réellement vers une image."""
        has_image_ext = bool(IMAGE_EXT_RE.search(url))
        try:
            req = urllib.request.Request(url, method='HEAD')
            req.add_header('User-Agent', 'prisme-validator/1.0')
            with urllib.request.urlopen(req, timeout=10) as resp:
                ct = resp.headers.get('Content-Type', '')
                ct_short = ct.split(';')[0].strip()
                if 'image' in ct or 'svg' in ct:
                    self.ok(f'icon : URL image accessible (Content-Type: {ct_short})')
                else:
                    self.err(
                        f'icon : l\'URL ne pointe pas vers une image '
                        f'(Content-Type reçu : {ct_short or "inconnu"})'
                    )
        except urllib.error.HTTPError as e:
            if e.code == 404:
                self.err('icon : URL introuvable (404) — vérifiez que l\'image est hébergée à cette adresse')
            elif e.code == 405:
                # Serveur ne supporte pas HEAD → on se fie à l'extension
                if has_image_ext:
                    self.warn('icon : vérification HEAD non supportée par le serveur, extension image reconnue')
                else:
                    self.err('icon : URL sans extension image reconnue et HEAD non supporté — vérifiez que c\'est bien une image')
            else:
                self.warn(f'icon : URL inaccessible lors de la validation (HTTP {e.code}) — vérifiez la disponibilité pérenne')
        except urllib.error.URLError as e:
            if has_image_ext:
                self.warn(f'icon : URL injoignable ({e.reason}) — extension image reconnue, vérifiez la disponibilité pérenne')
            else:
                self.err(f'icon : URL injoignable et sans extension image reconnue — format invalide')

    def _validate_github_user(self, username: str) -> None:
        """Vérifie qu'un username correspond à un compte GitHub actif."""
        url = f'https://api.github.com/users/{urllib.parse.quote(username)}'
        try:
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'prisme-validator/1.0')
            req.add_header('Accept', 'application/vnd.github+json')
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read())
                account_type = data.get('type', 'User')
                self.ok(f'author : "{username}" est un compte GitHub actif ({account_type})')
        except urllib.error.HTTPError as e:
            if e.code == 404:
                self.err(f'author : "{username}" n\'existe pas sur GitHub — vérifiez votre nom d\'utilisateur')
            elif e.code == 403:
                self.warn(f'author : rate limit GitHub atteint — impossible de vérifier "{username}"')
            else:
                self.warn(f'author : impossible de vérifier "{username}" sur GitHub (HTTP {e.code})')
        except Exception as e:
            self.warn(f'author : impossible de vérifier "{username}" sur GitHub ({e})')

    def _validate_lucide_icon(self, name: str) -> None:
        """Vérifie qu'un nom PascalCase correspond à une icône Lucide existante."""
        kebab = _pascal_to_kebab(name)
        url = f'https://unpkg.com/lucide-static@latest/icons/{kebab}.svg'
        try:
            req = urllib.request.Request(url, method='HEAD')
            req.add_header('User-Agent', 'prisme-validator/1.0')
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status == 200:
                    self.ok(f'icon : "{name}" est une icône Lucide valide')
                else:
                    self.err(f'icon : "{name}" — réponse inattendue de Lucide (HTTP {resp.status})')
        except urllib.error.HTTPError as e:
            if e.code == 404:
                self.err(f'icon : "{name}" n\'existe pas dans Lucide — vérifiez le nom exact sur lucide.dev/icons')
            else:
                self.warn(f'icon : impossible de vérifier "{name}" dans Lucide (HTTP {e.code})')
        except Exception as e:
            self.warn(f'icon : impossible de vérifier "{name}" dans Lucide ({e})')

    # ── Vérification de propriété ─────────────────────────────────────────

    def _check_id_ownership(self, pid: str, author: str) -> None:
        """
        Si l'id existe déjà dans le registre, vérifie que l'auteur est identique.
        Empêche n'importe qui de soumettre une mise à jour d'un plugin qui ne lui appartient pas.
        """
        existing = next((e for e in self.registry if e.get('id') == pid), None)
        if existing is None:
            self.ok(f'id : "{pid}" — nouveau plugin (ID disponible)')
            return

        registered_author = existing.get('author', '')
        if author.lower() == registered_author.lower():
            self.ok(f'id : "{pid}" — mise à jour autorisée (auteur "{author}" confirmé)')
        else:
            self.err(
                f'id : "{pid}" est déjà enregistré par "{registered_author}" — '
                f'"{author}" n\'est pas autorisé à le modifier'
            )

    # ── Validation du manifest ─────────────────────────────────────────────

    def validate_manifest(self, manifest: dict) -> None:
        print('\n  [manifest.json]')

        # Champs obligatoires
        for field in REQUIRED_FIELDS:
            if field not in manifest:
                self.err(f'Champ manquant : "{field}"')

        # id
        pid = manifest.get('id', '')
        if 'id' in manifest:
            if not pid:
                self.err('id : vide')
            elif not SNAKE_CASE_RE.match(pid):
                self.err(f'id : "{pid}" n\'est pas en snake_case (lettres minuscules, chiffres, underscores)')
            elif pid.startswith('prisme_'):
                self.err(f'id : "{pid}" — le préfixe "prisme_" est réservé aux plugins officiels')
            else:
                self.ok(f'id : "{pid}"')

        # label
        if 'label' in manifest:
            label = manifest.get('label', '')
            if label.strip():
                self.ok(f'label : "{label}"')
            else:
                self.err('label : vide')

        # icon
        if 'icon' in manifest:
            icon = manifest.get('icon', '')
            if icon:
                self.validate_icon(icon)
            else:
                self.err('icon : vide')

        # color
        if 'color' in manifest:
            color = manifest.get('color', '')
            if HEX_COLOR_RE.match(color):
                self.ok(f'color : "{color}"')
            else:
                self.err(f'color : "{color}" n\'est pas une couleur hex valide (format attendu : #rrggbb)')

        # description
        if 'description' in manifest:
            desc = manifest.get('description', '')
            if len(desc.strip()) >= 10:
                self.ok(f'description : {len(desc)} caractère(s)')
            else:
                self.err('description : trop courte ou vide (minimum 10 caractères)')

        # version
        if 'version' in manifest:
            ver = manifest.get('version', '')
            if SEMVER_RE.match(ver):
                self.ok(f'version : "{ver}"')
            else:
                self.err(f'version : "{ver}" n\'est pas au format semver (ex: 1.0.0)')

        # author
        if 'author' in manifest:
            author = manifest.get('author', '')
            if author.strip():
                self._validate_github_user(author.strip())
            else:
                self.err('author : vide — doit correspondre à votre nom d\'utilisateur GitHub')

        # license
        if 'license' in manifest:
            lic = manifest.get('license', '')
            if lic.strip():
                self.ok(f'license : "{lic}"')
            else:
                self.err('license : vide')

        # tags
        if 'tags' in manifest:
            tags = manifest.get('tags')
            if isinstance(tags, list):
                self.ok(f'tags : {tags}')
            else:
                self.err('tags : doit être un tableau JSON (ex: ["transport", "énergie"])')

        # propriété de l'id dans le registre
        pid    = manifest.get('id', '').strip()
        author = manifest.get('author', '').strip()
        if pid and author and self.registry:
            self._check_id_ownership(pid, author)

    # ── Validation de plugin.js ────────────────────────────────────────────

    def validate_plugin_js(self, code: str) -> None:
        print('\n  [plugin.js]')

        # setup() obligatoire
        if re.search(r'\bsetup\s*\(', code):
            self.ok('setup() présent')
        else:
            self.err('setup() manquant — obligatoire (voir CONTRIBUTING.md)')

        # teardown() obligatoire
        if re.search(r'\bteardown\s*\(', code):
            self.ok('teardown() présent')
        else:
            self.err('teardown() manquant — obligatoire pour éviter les fuites mémoire')

        # Clés API en dur
        if API_KEY_RE.search(code):
            self.err('Clé API ou token en dur détecté — interdit par les règles de publication')

        # Patterns JS interdits
        for pattern, msg in FORBIDDEN_JS:
            if pattern.search(code):
                self.err(f'Pattern interdit : {msg}')

        # Taille
        size_kb = len(code.encode('utf-8')) / 1024
        if size_kb > 500:
            self.warn(f'plugin.js très volumineux ({size_kb:.1f} KB) — évitez d\'embarquer des ressources dans le code')
        else:
            self.ok(f'Taille : {size_kb:.1f} KB')

    # ── Point d'entrée ────────────────────────────────────────────────────

    def validate(self) -> bool:
        print(f'\n── Validation de {self.name} ──\n')

        with open(self.path, 'rb') as f:
            data = f.read()

        # Magic numbers
        if not data.startswith(MAGIC_START):
            self.err('Magic number de début invalide — ce fichier n\'est pas un .prm Prisme valide')
            return False
        self.ok('Magic number de début : OK')

        if not data.endswith(MAGIC_END):
            self.err('Magic number de fin invalide — fichier corrompu ou incomplet')
            return False
        self.ok('Magic number de fin : OK')

        # Le builder remplace les 2 octets "PK" (signature ZIP) par PRISME (6 octets),
        # puis ajoute le footer. Pour reconstruire le ZIP il faut remettre "PK" devant.
        footer_pos = data.rfind(MAGIC_END)
        zip_data = b'PK' + data[len(MAGIC_START):footer_pos]
        try:
            zf = zipfile.ZipFile(io.BytesIO(zip_data))
        except zipfile.BadZipFile:
            self.err('Le contenu interne n\'est pas une archive ZIP valide')
            return False
        self.ok('Archive ZIP : OK')

        names = zf.namelist()

        # manifest.json
        if 'manifest.json' not in names:
            self.err('manifest.json absent de l\'archive')
        else:
            try:
                manifest = json.loads(zf.read('manifest.json'))
                self.ok('manifest.json : JSON valide')
                self.validate_manifest(manifest)
            except json.JSONDecodeError as e:
                self.err(f'manifest.json : JSON invalide — {e}')

        # plugin.js
        if 'plugin.js' not in names:
            self.err('plugin.js absent de l\'archive')
        else:
            self.ok('plugin.js présent')
            try:
                code = zf.read('plugin.js').decode('utf-8', errors='replace')
                self.validate_plugin_js(code)
            except Exception as e:
                self.err(f'plugin.js : impossible à lire — {e}')

        return len(self.errors) == 0


# ── Entrée principale ──────────────────────────────────────────────────────

def main() -> None:
    if len(sys.argv) < 2:
        print('Usage: python tools/validate_prm.py <plugin.prm> [plugin2.prm ...]')
        print('       python tools/validate_prm.py plugins/')
        sys.exit(1)

    # Chargement du registre — obligatoire pour la vérification de propriété
    registry_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'registry.json')
    if not os.path.isfile(registry_path):
        print(f'✗ registry.json introuvable ({registry_path})')
        print('  Le registre est obligatoire pour vérifier la propriété des plugins.')
        sys.exit(1)

    try:
        with open(registry_path, encoding='utf-8') as f:
            registry = json.load(f)
        if not isinstance(registry, list):
            print('✗ registry.json doit être un tableau JSON')
            sys.exit(1)
        print(f'Registre chargé : {len(registry)} plugin(s) connu(s)\n')
    except json.JSONDecodeError as e:
        print(f'✗ registry.json invalide : {e}')
        sys.exit(1)

    # Résolution des chemins
    paths: list[str] = []
    for arg in sys.argv[1:]:
        if os.path.isdir(arg):
            found = sorted(glob.glob(os.path.join(arg, '*.prm')))
            if not found:
                print(f'⚠ Aucun fichier .prm dans {arg}/')
            paths.extend(found)
        elif os.path.isfile(arg):
            paths.append(arg)
        else:
            print(f'✗ Introuvable : {arg}')
            sys.exit(1)

    if not paths:
        print('⚠ Aucun fichier .prm à valider')
        sys.exit(0)

    total_errors   = 0
    total_warnings = 0
    results: list[tuple[str, list[str], list[str]]] = []

    for path in paths:
        v = PrmValidator(path, registry)
        v.validate()
        total_errors   += len(v.errors)
        total_warnings += len(v.warnings)
        results.append((v.name, v.errors, v.warnings))

    # Résumé final
    sep = '─' * 45
    print(f'\n{sep}')
    print(f'Résultat : {len(paths)} fichier(s) — {total_errors} erreur(s), {total_warnings} avertissement(s)')

    if total_errors > 0:
        print('\nErreurs :')
        for name, errors, _ in results:
            if errors:
                print(f'\n  {name} :')
                for e in errors:
                    print(f'    • {e}')
        sys.exit(1)

    if total_warnings > 0:
        print('\nAvertissements :')
        for name, _, warnings in results:
            if warnings:
                print(f'\n  {name} :')
                for w in warnings:
                    print(f'    • {w}')

    print('\n✓ Tous les fichiers .prm sont valides !')
    sys.exit(0)


if __name__ == '__main__':
    main()
