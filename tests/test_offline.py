import os
import shutil
import subprocess
from pathlib import Path

import pytest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

SW = Path(__file__).resolve().parents[1] / "static" / "sw.js"


def test_service_worker_is_served_from_root_with_full_scope():
    from app import app

    response = app.test_client().get("/sw.js")
    assert response.status_code == 200
    assert response.mimetype == "application/javascript"
    assert response.headers["Service-Worker-Allowed"] == "/"
    assert response.headers["Cache-Control"] == "no-store"
    assert "caches.open" in response.get_data(as_text=True)


def test_service_worker_never_caches_private_or_live_endpoints():
    source = SW.read_text(encoding="utf-8")
    never = source.split("const NEVER_CACHE = [", 1)[1].split("];", 1)[0]
    for path in ("/chat", "/tts", "/stt", "/realtime-call", "/csrf", "/api/", "/image-proxy"):
        assert f"'{path}'" in never
    assert "'/offline'" in source.split("const PRECACHE = [", 1)[1].split("];", 1)[0]


@pytest.mark.skipif(shutil.which("node") is None, reason="node non disponible")
def test_service_worker_is_valid_javascript():
    result = subprocess.run([shutil.which("node"), "--check", str(SW)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_offline_page_is_available_and_not_indexed():
    from app import app

    response = app.test_client().get("/offline")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Vous êtes hors ligne" in html
    assert '<meta name="robots" content="noindex">' in html
    assert '<link rel="stylesheet" href="/static/site.css?v=' in html


def test_service_worker_is_registered_inline_in_head():
    html = (Path(__file__).resolve().parents[1] / "templates" / "home.html").read_text(encoding="utf-8")
    head = html.split("</head>", 1)[0]
    assert "navigator.serviceWorker.register('/sw.js'" in head


def test_precached_pages_are_never_trimmed():
    sw = (Path(__file__).resolve().parents[1] / "static" / "sw.js").read_text(encoding="utf-8")
    trim = sw[sw.index("async function trimPages()"):]
    trim = trim[: trim.index("\n}") ]
    assert "PRECACHE_PAGES" in trim and "'/urgences'" in sw


@pytest.mark.skipif(shutil.which("node") is None, reason="node non disponible")
def test_le_cache_indisponible_ne_remplace_pas_une_reponse_reseau():
    # Exécuter le vrai gestionnaire fetch, sans réseau ni stockage du navigateur.
    script = r"""
const assert = require('node:assert/strict');
const handlers = {};
global.self = {location:{origin:'https://test.invalid'}, addEventListener:(k, fn)=>handlers[k]=fn};
require(process.argv[1]);

async function essai(page, panne, ancienne=false) {
  const reponse = {ok:true, type:'basic', clone(){return {...this}}};
  const copie = ancienne ? {ancienne:true} : undefined;
  const cache = {
    async match() {if (panne==='lecture') throw Error('lecture'); return copie},
    async put() {if (panne==='ecriture') throw Error('QuotaExceededError')},
    async keys() {throw Error('purge')}
  };
  global.caches = {
    async open() {if (panne==='ouverture') throw Error('ouverture'); return cache},
    async match() {return 'hors ligne'}
  };
  global.fetch = async () => {if (panne==='reseau') throw Error('reseau'); return reponse};
  const fond = [];
  let resultat;
  handlers.fetch({
    request:{url:self.location.origin+(page?'/lieux':'/static/home.js?v=1'),method:'GET',mode:page?'navigate':'cors'},
    respondWith(p){resultat=p}, waitUntil(p){fond.push(p)}
  });
  const attendu = panne==='reseau' ? copie || 'hors ligne' : (!page && ancienne ? copie : reponse);
  assert.equal(await resultat, attendu, (page?'page ':'script ')+panne);
  await Promise.all(fond);
}
(async()=>{
  async function installer(name) {
    let installation;
    self.skipWaiting = async () => true;
    global.caches = {async open(){return {async addAll(){throw Object.assign(Error(), {name})}}}};
    handlers.install({waitUntil(p){installation=p}});
    return installation;
  }
  assert.equal(await installer('QuotaExceededError'), true);
  await assert.rejects(installer('NetworkError'), {name:'NetworkError'});
  for (const page of [true,false]) {
    for (const panne of ['ecriture','ouverture','lecture']) await essai(page,panne);
    await essai(page,'ecriture',true);
    await essai(page,'reseau',true);
  }
  await essai(true,'purge');
  await essai(true,'reseau');
})().catch(err=>{console.error(err);process.exitCode=1});
"""
    result = subprocess.run([shutil.which("node"), "--unhandled-rejections=strict", "-e", script, str(SW)],
                            capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
