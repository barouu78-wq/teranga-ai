"""Essai sans requête réseau ni identifiant réel."""
import json
import os
import unittest
from unittest.mock import Mock, patch

from services import serper_images as provider
from services.image_topics import fetch_topic_images
from services.photo_search import fold_place_text


class TestImages(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, SERPER_API_KEY="test", SERPER_IMAGES_ENABLED="1")
        env.start()
        self.addCleanup(env.stop)
        self.db = Mock()
        self.db.get.return_value = None
        self.db.incr.return_value = 1
        self.addCleanup(setattr, provider, "_counter", provider._counter)
        self.addCleanup(setattr, provider, "_catalog", provider._catalog)
        provider.configure(self.db, {"places": [{"name": "Saly", "image_queries": ["Saly Sénégal"]}]})
        network = patch.object(provider, "_json")
        self.network = network.start()
        self.addCleanup(network.stop)
        self.url = "https://upload.wikimedia.org/wikipedia/commons/a/ab/Saly.jpg"
        self.results = {"images": [{"link": "https://commons.wikimedia.org/wiki/File:Saly_plage.jpg",
                                    "imageUrl": "https://example.org/a.jpg"}]}
        self.info = {"mime": "image/jpeg", "thumburl": self.url, "extmetadata": {
            "LicenseShortName": {"value": "CC BY-SA 4.0"}, "Artist": {"value": "Awa"}}}
        self.data = {"query": {"pages": {"1": {"title": "File:Saly plage.jpg", "imageinfo": [self.info]}}}}
        self.network.side_effect = [self.results, self.data]

    def test_source_et_cache(self):
        photos = provider.search("Saly Sénégal")
        self.assertEqual(photos[0]["url"], self.url)
        self.assertIn("Awa", photos[0]["credit"])
        self.assertEqual(self.network.call_args_list[0].args[0], "google.serper.dev")
        self.db.get.return_value = json.dumps(photos)
        self.assertEqual(provider.search("Saly"), photos)
        self.db.incr.assert_called_once()

    def test_plafond_et_confidentialite(self):
        self.assertEqual(provider.search("Mon nom est Awa à Saly"), [])
        with patch.dict(os.environ, SERPER_IMAGES_ENABLED="0"):
            self.assertEqual(provider.search("Dakar"), [])
        self.db.incr.assert_not_called()
        self.db.incr.return_value = 51
        self.assertEqual(provider.search("Dakar"), [])
        self.db.get.side_effect = TimeoutError
        self.assertEqual(provider.search("Dakar"), [])
        self.network.assert_not_called()

    def test_licence_absente(self):
        self.info["extmetadata"] = {}
        self.assertEqual(provider.search("Saly"), [])

    def test_mauvais_lieu(self):
        self.assertEqual(provider.search("Dakar"), [])

    def test_source_non_verifiee(self):
        self.results["images"][0]["link"] = "https://example.org/wiki/File:Saly_plage.jpg"
        self.assertEqual(provider.search("Saly"), [])
        self.network.assert_called_once()

    def gallery(self):
        from services.image_topics import _TOPIC_IMAGE_CACHE
        _TOPIC_IMAGE_CACHE.clear()
        self.addCleanup(_TOPIC_IMAGE_CACHE.clear)
        return fetch_topic_images("Montre-moi Saly", {"places": [{"name": "Saly"}]},
            normalize=fold_place_text, should_fetch_images=lambda _: True,
            topic_wikipedia_titles=lambda *_: [], fetch_commons_images=lambda *a, **k: [{"url": "secours"}],
            fetch_city_image=lambda _: None, image_proxy_url=str, logger=Mock())

    def test_ordre(self):
        self.assertEqual(self.gallery()[0]["url"], self.url)

    def test_repli(self):
        self.network.side_effect = TimeoutError
        self.assertEqual(self.gallery()[0]["url"], "secours")
