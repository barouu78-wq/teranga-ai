"""Logo et aperçu de partage en SVG.

Leurs versions PNG sont des fichiers de static/images/, dessinés par scripts/images_site.py.
"""

from __future__ import annotations

from .site_layout import LOGO_SVG

# Version 3.0 « Nuit dorée » : le logo (baobab doré) sur le noir de la nuit.
ICON_SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect rx="14" width="64" height="64" fill="#0b0d10"/>
<g transform="translate(6 6) scale(0.52)">{LOGO_SVG}</g>
</svg>"""

OG_SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630">
<rect width="1200" height="630" fill="#fbf8f1"/>
<circle cx="1080" cy="80" r="220" fill="#f3dca6"/>
<g transform="translate(80 150) scale(1.16)">{LOGO_SVG}</g>
<text x="80" y="340" font-size="72" font-family="Georgia,serif" fill="#14110d">Teranga AI</text>
<text x="80" y="410" font-size="32" font-family="Georgia,serif" fill="#5e574b">L’assistant du Sénégal · FR · EN · WO</text>
</svg>"""
