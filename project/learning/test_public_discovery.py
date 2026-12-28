import re
from unittest.mock import patch
from urllib.parse import urlsplit
from xml.etree import ElementTree

from django.test import SimpleTestCase, override_settings
from .public_learning import catalogue
from users.learning_library import LEARNING_HOST

ORIGIN = "https://" + LEARNING_HOST


@override_settings(ENVIRONMENT="production", ALLOWED_HOSTS=[LEARNING_HOST],
                   BIH_PUBLIC_LEARNING_ENABLED=True, BIH_PUBLIC_LEARNING_INDEX=True,
                   BIH_PUBLIC_LEARNING_ORIGIN=ORIGIN)
class PublicDiscoveryTests(SimpleTestCase):
    def get(self, path):
        return self.client.get(path, HTTP_HOST=LEARNING_HOST, secure=True)

    @patch.dict("os.environ", VERCEL="1", VERCEL_ENV="production")
    def test_anonymous_sitemap(self):
        data = catalogue()
        with self.settings(BIH_PUBLIC_LEARNING_APPROVED_REVISION=data["blob_sha"],
                           BIH_PUBLIC_LEARNING_APPROVED_LESSONS=",".join(r["id"] for r in data["lessons"])):
            robots = self.get("/robots.txt")
            self.assertContains(robots, "Sitemap: " + ORIGIN + "/sitemap.xml")
            self.assertNotContains(robots, "Disallow: /learn/\n")
            xml = self.get("/sitemap.xml")
            self.assertEqual(xml.status_code, 200)
            urls = [n.text for n in ElementTree.fromstring(xml.content).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
            self.assertEqual(len(urls), len(set(urls)))
            for path in ("/", "/fields/", "/learn/common-data-foundations/", "/learn/ds101/",
                         "/learn/ds101/lesson/scientific-workflow/", "/learn/common-data-foundations/unit/lab-03/"):
                self.assertIn(ORIGIN + path, urls)
            titles, descriptions = set(), set()
            for url in urls:
                with self.subTest(url=url):
                    path = urlsplit(url).path
                    self.assertEqual(url, ORIGIN + path)
                    self.assertNotRegex(path, r"/(gateway|studio|competency|workspace|admin|learning|login)/")
                    response = self.get(path)
                    self.assertContains(response, 'rel="canonical" href="' + url + '"')
                    self.assertNotIn("noindex", response.get("X-Robots-Tag", ""))
                    self.assertNotContains(response, 'content="noindex')

                    html = response.content.decode()
                    for pattern, seen in [(r"<title>([^<]+)</title>", titles),
                                          (r'<meta name="description" content="([^"]+)">', descriptions)]:
                        matches = re.findall(pattern, html)
                        self.assertEqual(len(matches), 1)
                        self.assertNotIn(matches[0], seen)
                        seen.add(matches[0])
                    if path.startswith("/learn/"):
                        nav = re.search(r'aria-label="Related lessons">(.*?)</nav>', html, re.S)
                        self.assertIsNotNone(nav)
                        links = re.findall(r'href="([^"]+)"', nav[1])
                        self.assertGreaterEqual(len(set(links)), 2)
                        self.assertNotIn(path, links)
                        for target in links:
                            self.assertIn(ORIGIN + target, urls)

    @patch.dict("os.environ", VERCEL="1", VERCEL_ENV="preview")
    def test_preview_closed(self):
        self.assertEqual(self.get("/sitemap.xml").status_code, 404)
        self.assertIn("noindex", self.get("/learn/ds101/")["X-Robots-Tag"])
