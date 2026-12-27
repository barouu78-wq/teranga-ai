"""La production n'a pas besoin de Pillow (CVE-2026-137940, 22 décembre 2026 : aucune version corrigée sur PyPI).

Le site ne dessinait que quatre images toujours identiques (aperçu de partage, icônes). Elles sont enregistrées dans
static/images/ ; Pillow reste un outil de développement (scripts/images_site.py et tests).
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SANS_PILLOW = """
import sys
sys.modules["PIL"] = None  # toute importation de Pillow échoue, comme en production
from app import app
client = app.test_client()
for path in ("/og.png", "/icon-192.png", "/icon-512.png", "/favicon.ico"):
    r = client.get(path)
    assert r.status_code == 200 and r.mimetype == "image/png" and r.data[:8] == b"\\x89PNG\\r\\n\\x1a\\n", (path, r.mimetype)
print("ok")
"""


def test_le_site_sert_ses_images_sans_pillow():
    env = dict(os.environ, OPENAI_API_KEY="test-key")
    r = subprocess.run([sys.executable, "-c", SANS_PILLOW], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and r.stdout.strip().endswith("ok"), r.stderr[-800:]


def test_pillow_n_est_pas_une_dependance_de_production():
    def noms(fichier):
        return [ligne.split("=")[0].split(">")[0].strip().lower() for ligne in (ROOT / fichier).read_text().splitlines()]

    assert "pillow" not in noms("requirements.txt")
    assert "pillow" in noms("requirements-dev.txt")
