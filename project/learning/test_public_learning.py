from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from .public_learning import catalogue, ROOT, published_lessons
from .public_demos import SPECS
from urllib.parse import urlsplit
from .route_consolidation import lesson_target, canonical_paths
import hashlib
import xml.etree.ElementTree as ET


@override_settings(BIH_V4_ANALYTICS_ENABLED=False)
class PublicLearningTests(SimpleTestCase):
    def setUp(self):
        self.row=catalogue()["lessons"][1]
        self.lesson=reverse("public_learning:lesson",args=[self.row["module"],self.row["slug"]])

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_disabled_by_default_boundary(self):
        self.assertRedirects(self.client.get(reverse("public_learning:home")), reverse("users:home"), status_code=301, fetch_redirect_response=False)
        self.assertEqual(self.client.get(self.lesson).status_code,404)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=True,BIH_PUBLIC_LEARNING_PREVIEW=True,ENVIRONMENT="test")
    def test_all_anonymous_teaching_pages(self):
        rows=published_lessons()
        self.assertEqual(len(rows),43)
        self.assertEqual(len({r["module"] for r in rows}),10)
        approved = {row["id"] for row in rows}
        for item in rows:
            url=reverse("public_learning:lesson",args=[item["module"],item["slug"]])
            target=lesson_target(item, approved)
            self.assertRedirects(self.client.get(url), target, status_code=301, fetch_redirect_response=False)
            response=self.client.get(urlsplit(target).path)
            self.assertContains(response, item["id"])
            self.assertNotContains(response,"Practise independently:")
            self.assertNotContains(response,"Reveal explanation")
            self.assertNotContains(response,"assessor_tests")
            self.assertNotContains(response,"python_studio.js")
            self.assertNotContains(response,"pyodide.js")
            self.assertEqual(response["X-Robots-Tag"],"noindex, nofollow")
            self.assertIn("no-store",response["Cache-Control"])
        response=self.client.get(self.lesson, follow=True)
        self.assertContains(response,"Discrete data")
        self.assertContains(response,"data-v4-demo")
        course_response = self.client.get(reverse("public_learning:course"), follow=True)
        self.assertTemplateUsed(course_response,"foundation_topic.html")
        self.assertContains(course_response,"Common Data Foundations")
        self.assertNotContains(course_response,"Individual published lesson index")
        self.assertContains(course_response,'data-course-module="11"')
        self.assertEqual(self.client.get("/sitemap.xml").status_code,404)
        self.assertContains(self.client.get("/robots.txt"),"Disallow: /")

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=True,BIH_PUBLIC_LEARNING_PREVIEW=True,ENVIRONMENT="production",
                       BIH_PUBLIC_LEARNING_APPROVED_REVISION="",BIH_PUBLIC_LEARNING_APPROVED_LESSONS="")
    def test_pending_not_published_in_production(self):
        self.assertEqual(self.client.get(self.lesson).status_code,404)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=True,BIH_PUBLIC_LEARNING_PREVIEW=True,ENVIRONMENT="test")
    def test_public_read_only(self):
        self.assertEqual(self.client.post(self.lesson,{}).status_code,405)
        self.assertEqual(self.client.get("/learn/python-for-data/unknown/unknown/").status_code,404)
        self.assertEqual(self.client.get("/learn/python-for-data/understanding-data/discrete-and-continuous-data/").status_code,301)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=True,BIH_PUBLIC_LEARNING_INDEX=True,
                       BIH_PUBLIC_LEARNING_ORIGIN="https://learning.example.org",ENVIRONMENT="production",
                       ALLOWED_HOSTS=["learning.example.org","testserver"])
    def test_index_only_approved_canonical_origin(self):
        from unittest.mock import patch
        with patch.dict("os.environ",{"VERCEL":"0"}),override_settings(
                BIH_PUBLIC_LEARNING_APPROVED_REVISION=catalogue()["blob_sha"],
                BIH_PUBLIC_LEARNING_APPROVED_LESSONS=self.row["id"]):
            target=lesson_target(self.row,{self.row["id"]})
            response=self.client.get(self.lesson,secure=True,HTTP_HOST="learning.example.org",follow=True)
            self.assertContains(response,'rel="canonical" href="https://learning.example.org'+target+'"')
            self.assertContains(response,"BreadcrumbList")
            self.assertNotIn("X-Robots-Tag",response)
            sitemap=self.client.get("/sitemap.xml",secure=True,HTTP_HOST="learning.example.org")
            self.assertEqual(sitemap.status_code,200)
            locations=[n.text for n in ET.fromstring(sitemap.content).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
            self.assertEqual(set(locations),{"https://learning.example.org"+path for path in canonical_paths([self.row])})
            self.assertIn("https://learning.example.org"+target,locations)
            self.assertNotIn("https://learning.example.org"+self.lesson,locations)
            self.assertEqual(self.client.get("/sitemap.xml",HTTP_HOST="testserver").status_code,404)
            self.assertEqual(self.client.get(self.lesson,HTTP_HOST="testserver",follow=True)["X-Robots-Tag"],"noindex, nofollow")

    def test_pinned_blob_and_demo_coverage(self):
        data=catalogue()
        raw=(ROOT/data["file"]).read_bytes()
        digest=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw,usedforsecurity=False).hexdigest()
        self.assertEqual(digest,data["blob_sha"])
        ids={d for row in data["lessons"] for d in row["demos"]}
        self.assertEqual(ids-set(SPECS),{"classify","type-predict"})
        self.assertGreaterEqual(len(SPECS),12)

    @override_settings(BIH_PUBLIC_LEARNING_ENABLED=False)
    def test_anonymous_private_endpoints_still_require_login(self):
        for name in ("foundation_v3_home","python_studio","python_frame","grading_inbox"):
            result=self.client.get(reverse("learning:"+name))
            self.assertEqual(result.status_code,302,name)
            self.assertIn("/login/",result["Location"])
        self.assertEqual(self.client.get(reverse("v4learning:practice")).status_code,302)
