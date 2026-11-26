from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase, override_settings


class FrontendNavigationTests(SimpleTestCase):
    def test_direct_links_and_refresh_serve_the_frontend(self):
        with TemporaryDirectory() as directory:
            frontend = Path(directory)
            (frontend / 'index.html').write_text('<div id="root">FitZone</div>', encoding='utf-8')
            with override_settings(FRONTEND_DIST=frontend):
                for route in ['', 'grafik', 'karnety', 'kluby', 'trenerzy', 'kontakt', 'konto', 'konto/ustawienia', 'konto/nagrody']:
                    for suffix in ([''] if not route else ['', '/']):
                        with self.subTest(route=route, suffix=suffix):
                            response = self.client.get('/' + route + suffix)
                            self.assertEqual(response.status_code, 200)
                            self.assertIn('text/html', response['Content-Type'])
                            self.assertIn(b'FitZone', b''.join(response.streaming_content))

    def test_unknown_api_and_page_paths_stay_404(self):
        for route in ['/api/missing/', '/konto/missing/', '/missing/']:
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 404)

