"""Accueil allégé en douceur sur téléphone (« Ok parfait » du propriétaire, 9 décembre 2026, après la maquette
avant / après). Rien n'est retiré, contrairement à #663 (annulé par #666) : tout est plus serré.

- « Je suis… » tient sur une ligne qu'on fait glisser ;
- le convertisseur est replié en une ligne qui s'ouvre d'un geste ;
- WhatsApp et « Copier le lien » sont côte à côte ;
- huit guides visibles, les autres derrière « Voir tous les guides » (tous restent dans la page).
"""

import datetime

PHONE = {"width": 390, "height": 844}
FINIES = """() => document.getAnimations().filter((a) => a.effect && a.effect.getComputedTiming().iterations !== Infinity)
  .every((a) => a.playState === 'finished')"""
VISIBLES = """() => {
  const visibles = [...document.querySelectorAll('a,button,summary,input,select,textarea')].filter((e) => {
  const r = e.getBoundingClientRect();
  return r.width > 0 && r.height > 0 && e.checkVisibility({visibilityProperty: true});
  });
  const escales = visibles.filter(e => e.closest('#escales, #autresEscales')).length;
  return { autres: visibles.length - escales, escales };
}"""

def _accueil(page, base_url):
    page.set_viewport_size(PHONE)
    page.clock.install(time=datetime.datetime(2026, 10, 5, 11, 0))
    page.add_init_script("localStorage.setItem('teranga-voice', '0')")
    page.goto(base_url + "/")
    page.locator("#heroInput").wait_for(timeout=5000)
    page.wait_for_function(FINIES, timeout=5000)


def _boite(page, selecteur):
    return page.evaluate("(s) => { const r = document.querySelector(s).getBoundingClientRect();"
                         " return {top: r.top, bottom: r.bottom, left: r.left, right: r.right, height: r.height}; }",
                         selecteur)


def test_les_profils_tiennent_sur_une_ligne_qui_glisse(page, base_url):
    _accueil(page, base_url)
    tops = page.eval_on_selector_all("#audienceMode .audience-btn", "els => els.map(e => Math.round(e.getBoundingClientRect().top))")
    assert len(tops) == 5 and len(set(tops)) == 1
    assert page.eval_on_selector("#audienceMode", "e => e.scrollWidth > e.clientWidth")
    assert page.evaluate("document.documentElement.scrollWidth") <= PHONE["width"]


def test_le_convertisseur_est_replie_et_s_ouvre_d_un_geste(page, base_url):
    _accueil(page, base_url)
    assert not page.locator("#fxAmount").is_visible()
    resume = page.locator("#fxFold > summary")
    assert resume.is_visible() and resume.bounding_box()["height"] >= 44
    resume.click()
    page.locator("#fxAmount").fill("10")
    page.wait_for_function("document.getElementById('fxResult').textContent.includes('6')")
    assert "FCFA" in page.locator("#fxResult").text_content()
    assert page.locator("#fxNote").is_visible()


def test_whatsapp_et_copier_le_lien_cote_a_cote(page, base_url):
    _accueil(page, base_url)
    wa, copie = _boite(page, "#waShare"), _boite(page, "#copyLink")
    assert abs(wa["top"] - copie["top"]) < 2 and wa["right"] <= copie["left"]
    assert wa["height"] >= 44 and copie["height"] >= 44
    # Quand le navigateur propose d'installer l'appli, « Installer » passe sur sa propre ligne (remarque de Codex).
    page.evaluate("document.getElementById('installBtn').hidden = false")
    wa, copie, installer = _boite(page, "#waShare"), _boite(page, "#copyLink"), _boite(page, "#installBtn")
    assert abs(wa["top"] - copie["top"]) < 2 and installer["top"] >= wa["bottom"]


def test_huit_guides_visibles_les_autres_s_ouvrent_et_restent_dans_la_page(page, base_url):
    _accueil(page, base_url)
    liens = page.locator(".guide-section .guide-links a")
    total = liens.count()
    assert total >= 20
    visibles = page.eval_on_selector_all(".guide-section .guide-links a", "els => els.filter(e => e.checkVisibility()).length")
    assert visibles == 8
    plus = page.locator("#guidesMore > summary")
    assert plus.is_visible() and plus.bounding_box()["height"] >= 44
    plus.click()
    visibles = page.eval_on_selector_all(".guide-section .guide-links a", "els => els.filter(e => e.checkVisibility()).length")
    assert visibles == total


def test_l_accueil_est_plus_court_et_a_moins_de_boutons(page, base_url):
    # Mesure de la maquette : 53 contrôles et 2 460 px avant, 42 et 1 850 px après.
    _accueil(page, base_url)
    counts = page.evaluate(VISIBLES)
    # Le panorama ajoute son lien, sa commande de pause et les deux escapades.
    assert 0 < counts["escales"] <= 4
    assert counts["autres"] <= 44
    bas = page.eval_on_selector("#feedbackLink", "e => e.getBoundingClientRect().bottom + document.getElementById('stage').scrollTop")
    panorama = page.evaluate("""() => {
      const height = s => document.querySelector(s).getBoundingClientRect().height;
      return height('#escales') + height('#autresEscales') + 2 * parseFloat(getComputedStyle(document.querySelector('#hero')).rowGap);
    }""")
    # Les deux sections du panorama s’ajoutent à la hauteur de la maquette initiale.
    assert panorama <= 360
    assert bas - panorama <= 2000
