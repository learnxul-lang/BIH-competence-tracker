from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from users.models import User_Registration_Table

class LearningTests(TestCase):
    def test_unimplemented_endpoint_returns_explicit_status(self):
        user = User.objects.create_user(username="learner")
        User_Registration_Table.objects.create(user=user, active_status="approved")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("learning:task_list")).status_code, 501)
        self.assertEqual(self.client.get(reverse("learning:update_progress")).status_code, 405)
        self.assertEqual(self.client.post(reverse("learning:set_lab_estimate")).status_code, 403)


from .catalog import load_catalog, resource_catalog, valid_path


class ResourceLibraryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="frontend-learner")
        self.profile = User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="FRT_DEV")
        self.url = reverse("learning:content_list")
        self.client.force_login(self.user)

    def test_frontend_catalog_uses_actual_department_resources(self):
        response = self.client.get(self.url)
        self.assertContains(response, "<h1>My Learning</h1>", html=True)
        self.assertContains(response, "HTML Foundations")
        self.assertNotContains(response, "Advanced Machine Learning")
        self.assertContains(response, "Beacon-Innovation-Hub/LEARNING-RESOURCES/blob/")

    def test_filter_and_shared_foundations(self):
        response = self.client.get(self.url, {"q": "JavaScript Foundations"})
        self.assertContains(response, "JavaScript Foundations")
        self.assertNotContains(response, "HTML Foundations")
        response = self.client.get(self.url, {"scope": "shared"})
        self.assertContains(response, "Fields in Computer Sciences")

    def test_pending_member_cannot_read_library(self):
        self.profile.active_status = "pending"
        self.profile.save(update_fields=["active_status"])
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_post_is_not_allowed(self):
        self.assertEqual(self.client.post(self.url).status_code, 405)

    def test_empty_cloud_placeholder_is_not_openable(self):
        self.profile.study_path = "CLOUD"
        self.profile.save(update_fields=["study_path"])
        response = self.client.get(self.url)
        self.assertContains(response, "No lessons available")
        self.assertNotContains(response, "In development")
        self.assertNotContains(response, "/blob/" + load_catalog()[0] + "/CLOUD")

    def test_fullstack_has_both_tracks_and_data_engineer_is_scoped(self):
        fullstack = resource_catalog("FS_DEV")
        paths = [item["path"] for group in fullstack["groups"] for item in group["items"]]
        self.assertTrue(any("/FRONTEND/" in path for path in paths))
        self.assertTrue(any("/BACKEND/" in path for path in paths))
        engineer = resource_catalog("DE")
        self.assertFalse(any("/Data Scientist/" in item["path"] for group in engineer["groups"] for item in group["items"]))

    def test_pinned_links_encode_special_characters(self):
        revision, items = load_catalog()
        csharp = next(item for item in items if "/C#/" in item["path"])
        self.assertIn(revision, csharp["url"])
        self.assertIn("C%23/", csharp["url"])
        self.assertFalse(valid_path("../secret.md"))
        self.assertFalse(valid_path("/secret.md"))
        self.assertFalse(valid_path("folder/../secret.md"))

    def test_unknown_path_and_scope_do_not_expose_other_departments(self):
        self.profile.study_path = "UNKNOWN"
        self.profile.save(update_fields=["study_path"])
        response = self.client.get(self.url, {"scope": "all"})
        self.assertContains(response, "No lessons available")
        self.assertNotContains(response, "JavaScript Foundations")


from unittest.mock import patch
from django.test import SimpleTestCase, Client
from .reader import render_lesson, youtube_id
from .source import lesson_markdown, SourceUnavailable
from .models import LessonReview, PersonalLesson
from users.models import RoleGrant
import hashlib


SAMPLE = """# HTML Foundations

## Learning Objectives
- Learn structure

## Practice
Write a page.

[Video](https://youtu.be/qz0aGYrrlhU)
[Duplicate](https://www.youtube.com/watch?v=qz0aGYrrlhU)

```python
print("<script>")
```
"""


class NativeReaderSecurityTests(SimpleTestCase):
    def setUp(self):
        self.revision, items = load_catalog()
        self.item = next(row for row in items if "HTML Foundations" in row["title"])

    def test_raw_html_and_unsafe_links_never_execute(self):
        result = render_lesson(SAMPLE + '\n<script>alert(1)</script>\n[bad](javascript:alert(1))\n![tracker](https://evil.example/pixel)', self.item, self.revision, {})
        self.assertNotIn("<script>", result["html"])
        self.assertNotIn('href="javascript:', result["html"])
        self.assertNotIn("<img", result["html"])
        self.assertEqual(len(result["videos"]), 1)
        self.assertEqual(result["videos"][0]["id"], "qz0aGYrrlhU")
        self.assertTrue(any(h["kind"] == "practice" for h in result["headings"]))
        self.assertIn("<pre>", result["html"])

    def test_video_host_and_id_are_strict(self):
        for url in ("https://youtube.com.evil.example/watch?v=qz0aGYrrlhU", "https://youtube.com@evil.example/watch?v=qz0aGYrrlhU", "https://youtu.be/../../x", "https://youtu.be/short", "http://youtu.be/qz0aGYrrlhU"):
            self.assertIsNone(youtube_id(url))
        self.assertEqual(youtube_id("https://youtu.be/qz0aGYrrlhU"), "qz0aGYrrlhU")

    def test_blob_hash_mismatch_fails_closed(self):
        data = b"# sample"
        sha = hashlib.sha1(f"blob {len(data)}\\0".encode().replace(b"\\0", b"\x00") + data, usedforsecurity=False).hexdigest()
        lesson_markdown.cache_clear()
        with patch("learning.source._read", return_value=data):
            self.assertEqual(lesson_markdown(self.revision, self.item["path"], sha, len(data)), "# sample")
            with self.assertRaises(SourceUnavailable):
                lesson_markdown(self.revision, self.item["path"], "0"*40, len(data))
        lesson_markdown.cache_clear()


class LearningCentreTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="learner-native")
        User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="FRT_DEV")
        self.admin = User.objects.create_superuser(username="content-admin")
        self.revision, items = load_catalog()
        self.item = next(row for row in items if "HTML Foundations" in row["title"])
        self.key = self.item["key"]
        self.url = reverse("learning:lesson", args=[self.key])
        self.save = reverse("learning:save_lesson", args=[self.key])
        self.review_url = reverse("learning:review_lesson", args=[self.key])
        self.client.force_login(self.user)

    def publish(self, video=True):
        return LessonReview.objects.create(lesson_key=self.key, revision=self.revision, status="published",
            rights_basis="Synthetic test license", quality_checked=True, allow_video=video, reviewed_by=self.admin)

    def test_pending_lesson_is_source_only_and_blocked_is_404(self):
        self.assertContains(self.client.get(self.url), "Open original GitHub resource")
        self.assertEqual(self.client.get(self.review_url).status_code, 403)
        review = self.publish()
        review.status = "blocked"
        review.save()
        self.assertEqual(self.client.get(self.url).status_code, 404)

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_published_reader_renders_and_does_not_preload_player(self, source):
        self.publish()
        response = self.client.get(self.url)
        self.assertContains(response, "Learning Objectives")
        self.assertContains(response, "Load YouTube video")
        self.assertNotContains(response, "<iframe")
        self.assertIn("frame-src 'self' https://www.youtube-nocookie.com", response["Content-Security-Policy"])
        self.assertIn("frame-ancestors 'none'", response["Content-Security-Policy"])

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_rights_and_quality_required_and_audited_review(self, source):
        self.client.force_login(self.admin)
        data = {"revision": self.revision, "status": "published"}
        self.assertEqual(self.client.post(self.review_url, data).status_code, 200)
        self.assertFalse(LessonReview.objects.exists())
        data.update(rights_basis="Permission documented", confirm_rights="on", quality_checked="on", allow_video="on", confirm_video="on")
        self.assertRedirects(self.client.post(self.review_url, data), reverse("learning:reviews"))
        self.assertEqual(LessonReview.objects.get().reviewed_by, self.admin)

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_progress_requires_bih_activity_confirmation_and_notes_are_private(self, source):
        self.publish()
        data = {"revision": self.revision, "progress": "completed", "notes": "<script>private</script>", "bookmarked": "on"}
        self.assertEqual(self.client.post(self.save, data).status_code, 200)
        self.assertFalse(PersonalLesson.objects.exists())
        data["activity_confirmed"] = "on"
        self.assertRedirects(self.client.post(self.save, data), self.url)
        record = PersonalLesson.objects.get()
        self.assertEqual(record.user, self.user)
        self.assertTrue(record.bookmarked)
        self.assertIsNotNone(record.completed_at)
        self.assertContains(self.client.get(reverse("learning:saved_lessons")), "&lt;script&gt;private&lt;/script&gt;")
        other = User.objects.create_user(username="other-native")
        User_Registration_Table.objects.create(user=other, active_status="approved", study_path="FRT_DEV")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(reverse("learning:saved_lessons")), "private")

    def test_old_version_and_cross_department_write_rejected(self):
        self.publish()
        self.assertEqual(self.client.post(self.save, {"revision": "0"*40}).status_code, 409)
        profile = self.user.user_registration_table
        profile.study_path = "CLOUD"
        profile.save(update_fields=["study_path"])
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.post(self.save, {"revision": self.revision}).status_code, 404)

    @patch("learning.centre.video_metadata", return_value={"creator": "Original creator", "title": "Tutorial"})
    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_video_endpoint_requires_review_and_membership_in_lesson(self, source, metadata):
        video_url = reverse("learning:video_info", args=[self.key, "qz0aGYrrlhU"])
        self.assertEqual(self.client.get(video_url).status_code, 403)
        self.publish()
        self.assertEqual(self.client.get(video_url).json()["creator"], "Original creator")
        unknown = reverse("learning:video_info", args=[self.key, "AAAAAAAAAAA"])
        self.assertEqual(self.client.get(unknown).status_code, 404)

    @patch("learning.centre.lesson_markdown", side_effect=SourceUnavailable)
    def test_source_failure_has_fallback(self, source):
        self.publish()
        self.assertContains(self.client.get(self.url), "Source temporarily unavailable", status_code=503)

    def test_save_requires_csrf(self):
        self.publish()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(self.save, {"revision": self.revision, "progress": "in_progress"}).status_code, 403)


class DirectAdministratorReviewTests(TestCase):
    def setUp(self):
        self.revision, items = load_catalog()
        self.item = next(row for row in items if "Data Analytics Foundations" in row["title"])
        self.key = self.item["key"]
        self.url = reverse("learning:lesson", args=[self.key])
        self.review_url = reverse("learning:review_lesson", args=[self.key])
        self.admin = User.objects.create_superuser(username="review-founder")
        User_Registration_Table.objects.create(user=self.admin, active_status="approved", study_path="DS")

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_admin_opens_pending_lesson_as_review_preview(self, source):
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.get(self.url), self.review_url)
        self.assertContains(self.client.get(self.review_url), "Administrator review preview")
        self.assertFalse(LessonReview.objects.exists())

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_admin_can_review_across_departments_without_participant_profile(self, source):
        admin = User.objects.create_superuser(username="review-only")
        self.client.force_login(admin)
        self.assertRedirects(self.client.get(self.url), self.review_url)

    def test_participant_does_not_gain_admin_preview(self):
        learner = User.objects.create_user(username="review-learner")
        User_Registration_Table.objects.create(user=learner, active_status="approved", study_path="DS")
        self.client.force_login(learner)
        self.assertContains(self.client.get(self.url), "Locked", status_code=403)
        self.assertEqual(self.client.get(self.review_url).status_code, 403)
        self.assertNotContains(self.client.get(reverse("learning:content_list")), "Review all departments")

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_review_save_and_open_published_lesson(self, source):
        self.client.force_login(self.admin)
        payload = {"revision": self.revision, "status": "published",
                   "rights_basis": "Synthetic license for test", "confirm_rights": "on",
                   "quality_checked": "on", "next_action": "open_lesson"}
        self.assertRedirects(self.client.post(self.review_url, payload), self.url, fetch_redirect_response=False)
        self.assertContains(self.client.get(self.url), "HTML Foundations")
        self.assertContains(self.client.get(self.review_url), "Publication settings")
        self.assertTrue(LessonReview.objects.filter(lesson_key=self.key, status="published").exists())

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_admin_preview_does_not_bypass_publication_review(self, source):
        self.client.force_login(self.admin)
        response = self.client.post(self.review_url, {"revision": self.revision, "status": "published", "next_action": "open_lesson"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(LessonReview.objects.exists())


class InlineVideoThumbnailTests(LearningCentreTests):
    def test_cards_follow_source_paragraphs_and_are_deduplicated(self):
        text = ("# Lesson\n\n[![Video title](https://evil.example/tracker.jpg)]"
                "(https://youtu.be/qz0aGYrrlhU)\n\nPractice here.\n\n"
                "[Duplicate](https://www.youtube.com/watch?v=qz0aGYrrlhU)\n\n"
                "- [Another](https://youtu.be/W6NZfCO5SIk)")
        result = render_lesson(text, self.item, self.revision, {},
            video_card=lambda video: '<section class="test-card">' + video["id"] + '</section>')
        self.assertEqual(result["html"].count('class="test-card"'), 1)
        self.assertLess(result["html"].index("test-card"), result["html"].index("Practice here."))
        self.assertEqual(result["videos"][0]["thumbnail"], "https://i.ytimg.com/vi/qz0aGYrrlhU/hqdefault.jpg")
        self.assertEqual(result["videos"][0]["title"], "Video title")
        self.assertEqual([v["id"] for v in result["remaining_videos"]], ["W6NZfCO5SIk"])
        self.assertNotIn("<img", result["html"])

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_thumbnail_visible_but_player_not_loaded_and_disabled_review_respected(self, source):
        review = self.publish()
        response = self.client.get(self.url)
        self.assertContains(response, 'src="https://i.ytimg.com/vi/qz0aGYrrlhU/hqdefault.jpg"')
        self.assertContains(response, 'referrerpolicy="no-referrer"')
        self.assertNotContains(response, "<iframe")
        self.assertIn("img-src 'self' https://i.ytimg.com", response["Content-Security-Policy"])
        review.allow_video = False
        review.save()
        response = self.client.get(self.url)
        self.assertNotContains(response, 'src="https://i.ytimg.com')
        self.assertNotContains(response, "Load YouTube video")

    @patch("learning.centre.video_metadata", return_value={"creator": "Original creator", "title": "Tutorial"})
    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_private_admin_preview_thumbnails_and_metadata_without_publication(self, source, metadata):
        metadata_url = reverse("learning:review_video_info", args=[self.key, "qz0aGYrrlhU"])
        self.assertEqual(self.client.get(metadata_url).status_code, 403)
        self.client.force_login(self.admin)
        response = self.client.get(self.review_url)
        self.assertContains(response, 'src="https://i.ytimg.com/vi/qz0aGYrrlhU/hqdefault.jpg"')
        self.assertContains(response, metadata_url)
        self.assertNotContains(response, "<iframe")
        self.assertEqual(self.client.get(metadata_url).json()["creator"], "Original creator")
        self.assertFalse(LessonReview.objects.exists())
        self.assertEqual(self.client.get(reverse("learning:review_video_info", args=[self.key, "AAAAAAAAAAA"])).status_code, 404)
        review = self.publish()
        review.status = "blocked"
        review.save()
        self.assertEqual(self.client.get(metadata_url).status_code, 403)
        self.assertNotContains(self.client.get(self.review_url), 'src="https://i.ytimg.com')


class AcademicReaderLayoutTests(LearningCentreTests):
    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_document_first_layout_keeps_reader_controls_and_records(self, source):
        self.publish()
        response = self.client.get(self.url)
        self.assertContains(response, 'class="lesson-body academic-note"')
        self.assertContains(response, 'id="study-note"')
        self.assertContains(response, 'aria-label="Contents"')
        self.assertContains(response, 'data-reader-progress')
        self.assertContains(response, 'id="learning-record"')
        self.assertContains(response, "Learning Objectives")
        self.assertContains(response, "Load YouTube video")
        self.assertNotContains(response, 'class="card lesson-sidebar"')
        self.assertNotContains(response, "<iframe")

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_review_controls_remain_accessible_without_publication(self, source):
        self.client.force_login(self.admin)
        response = self.client.get(self.review_url)
        self.assertContains(response, 'id="publication-review"')
        self.assertContains(response, "Save and open published lesson")
        self.assertContains(response, 'class="lesson-body academic-note"')
        self.assertFalse(LessonReview.objects.exists())

    def test_comment_only_paragraph_removed_but_code_preserved(self):
        result = render_lesson("<!-- internal source comment -->\n\n# Title\n\n```html\n<!-- example -->\n```", self.item, self.revision, {})
        self.assertNotIn("internal source comment", result["html"])
        self.assertIn("example", result["html"])
        self.assertIn("<pre>", result["html"])


from .models import LessonChecklist, LessonSubmission
from .activity_views import valid_evidence


ACTIVITY_SAMPLE = """# HTML Foundations

## Learning objectives

- [ ] Understand document structure
- [x] Build a page
- Ordinary list item
- [ ] Understand **attributes**

## Practice

Create a simple page.

### Suggested file

```text
- [ ] This is code, not a checklist
```

## BIH Lab 01 — Forms

- [ ] Create a form

## Practice Dataset

This is a reference section, not an exercise.

## Completion Checklist

- [ ] Test the page
"""


class InteractiveActivityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="activity-user")
        self.profile = User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="FRT_DEV")
        self.admin = User.objects.create_superuser(username="activity-admin")
        self.revision, items = load_catalog()
        self.item = next(row for row in items if "HTML Foundations" in row["title"])
        self.key = self.item["key"]
        self.url = reverse("learning:lesson", args=[self.key])
        self.check_url = reverse("learning:save_checklist", args=[self.key])
        self.inbox = reverse("learning:submission_inbox")
        self.mine = reverse("learning:my_submissions")
        self.activities = render_lesson(ACTIVITY_SAMPLE, self.item, self.revision, {})
        self.check = self.activities["checks"][0]["key"]
        self.task = self.activities["tasks"][0]["key"]
        self.submit_url = reverse("learning:save_submission", args=[self.key, self.task])
        self.client.force_login(self.user)

    def publish(self):
        return LessonReview.objects.create(lesson_key=self.key, revision=self.revision, status="published", rights_basis="Test permission", quality_checked=True, reviewed_by=self.admin)

    def test_parser_preserves_real_checks_and_practical_sections(self):
        self.assertEqual(len(self.activities["checks"]), 5)
        self.assertEqual([t["title"] for t in self.activities["tasks"]], ["Practice", "BIH Lab 01 — Forms"])
        self.assertEqual(self.activities["checks"], render_lesson(ACTIVITY_SAMPLE, self.item, self.revision, {})["checks"])
        fallback = render_lesson("# Intro\n\nRead this.", self.item, self.revision, {})
        self.assertEqual(fallback["tasks"][0]["title"], "Lesson submission")

    @patch("learning.centre.lesson_markdown", return_value=ACTIVITY_SAMPLE)
    def test_native_controls_and_unpublished_admin_preview(self, source):
        self.publish()
        response = self.client.get(self.url)
        self.assertContains(response, 'class="lesson-check"', count=5)
        self.assertContains(response, 'class="activity-submission"', count=2)
        self.assertContains(response, 'form="lesson-checklist-form"', count=5)
        self.assertContains(response, "Save draft", count=2)
        self.assertNotContains(response, ' checked>')
        self.assertContains(response, "This is code, not a checklist")
        LessonReview.objects.all().delete()
        self.client.force_login(self.admin)
        response = self.client.get(reverse("learning:review_lesson", args=[self.key]))
        self.assertContains(response, "Preview only.")
        self.assertNotContains(response, 'data-check-key=')
        self.assertNotContains(response, "Submit work")

    @patch("learning.activity_views.lesson_markdown", return_value=ACTIVITY_SAMPLE)
    def test_check_toggle_persists_and_rejects_other_activity_keys(self, source):
        self.publish()
        payload = {"revision": self.revision, "action": "toggle", "activity_key": self.check, "state": "1"}
        self.assertEqual(self.client.post(self.check_url, payload).json()["count"], 1)
        self.assertEqual(self.client.post(self.check_url, payload).json()["count"], 1)
        self.assertEqual(LessonChecklist.objects.count(), 1)
        payload["activity_key"] = self.task
        self.assertEqual(self.client.post(self.check_url, payload).status_code, 400)
        payload.update(activity_key=self.check, state="0")
        self.assertEqual(self.client.post(self.check_url, payload).json()["count"], 0)
        self.assertFalse(LessonChecklist.objects.exists())

    @patch("learning.activity_views.lesson_markdown", return_value=ACTIVITY_SAMPLE)
    def test_bulk_checklist_save_and_version_scope(self, source):
        self.publish()
        keys = [c["key"] for c in self.activities["checks"]]
        self.assertEqual(self.client.post(self.check_url, {"revision": self.revision, "action": "save_all", "checked": keys[:2]}).status_code, 302)
        self.assertEqual(LessonChecklist.objects.count(), 2)
        self.assertEqual(self.client.post(self.check_url, {"revision": "0"*40, "action": "save_all"}).status_code, 409)
        self.assertEqual(LessonChecklist.objects.count(), 2)
        self.assertEqual(self.client.post(self.check_url, {"revision": self.revision, "action": "save_all", "checked": [self.task]}).status_code, 400)
        self.assertEqual(LessonChecklist.objects.count(), 2)

    @patch("learning.activity_views.lesson_markdown", return_value=ACTIVITY_SAMPLE)
    def test_drafts_are_private_and_submissions_are_locked(self, source):
        self.publish()
        data = {"revision": self.revision, "action": "draft", "answer": "<script>private answer</script>", "evidence_url": "https://github.com/learner/example/pull/1"}
        self.assertEqual(self.client.post(self.submit_url, data).status_code, 302)
        record = LessonSubmission.objects.get()
        self.assertEqual(record.status, "draft")
        self.assertNotContains(self.client.get(self.mine), "private answer")
        self.assertContains(self.client.get(self.mine, {"view": "evidence"}), "&lt;script&gt;private answer&lt;/script&gt;")
        self.assertEqual(self.client.get(self.inbox).status_code, 403)
        self.client.force_login(self.admin)
        self.assertNotContains(self.client.get(self.inbox), "private answer")
        self.client.force_login(self.user)
        data["action"] = "submit"
        self.assertEqual(self.client.post(self.submit_url, data).status_code, 302)
        record.refresh_from_db()
        self.assertEqual(record.status, "submitted")
        self.assertIsNotNone(record.submitted_at)
        data["answer"] = "replacement"
        self.assertEqual(self.client.post(self.submit_url, data).status_code, 409)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(self.inbox), "&lt;script&gt;private answer&lt;/script&gt;")
        other = User.objects.create_user(username="activity-other")
        User_Registration_Table.objects.create(user=other, active_status="approved", study_path="FRT_DEV")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(self.mine), "private answer")
        self.assertNotContains(self.client.get(self.mine, {"view": "evidence"}), "private answer")

    @patch("learning.activity_views.lesson_markdown", return_value=ACTIVITY_SAMPLE)
    def test_write_guards_and_evidence_validation(self, source):
        data = {"revision": self.revision, "action": "submit", "answer": "Evidence"}
        self.assertEqual(self.client.post(self.submit_url, data).status_code, 403)
        self.publish()
        self.assertEqual(self.client.post(self.submit_url, {**data, "answer": "", "evidence_url": ""}).status_code, 400)
        self.assertEqual(self.client.post(self.submit_url, {**data, "evidence_url": "https://github.com.evil.example/a/b"}).status_code, 400)
        self.assertEqual(self.client.post(reverse("learning:save_submission", args=[self.key, self.check]), data).status_code, 404)
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user)
        self.assertEqual(csrf_client.post(self.submit_url, data).status_code, 403)
        self.profile.study_path = "CLOUD"
        self.profile.save(update_fields=["study_path"])
        self.assertEqual(self.client.post(self.submit_url, data).status_code, 404)
        self.assertFalse(LessonSubmission.objects.exists())
        self.assertTrue(valid_evidence("https://github.com/learner/repo/commit/abc123"))
        self.assertFalse(valid_evidence("https://github.com@evil.example/a/b"))
        self.assertFalse(valid_evidence("javascript:alert(1)"))


from .models import PythonExercise, SubmissionGrade
from .python_assessment import validate_cases
from django.core.exceptions import ValidationError
from users.models import RoleGrant
import hashlib
import base64
import json


class PythonAssessmentTests(TestCase):
    def setUp(self):
        self.learner = User.objects.create_user(username="python-learner")
        self.profile = User_Registration_Table.objects.create(user=self.learner, active_status="approved", study_path="FRT_DEV")
        self.admin = User.objects.create_superuser(username="python-founder")
        self.assessor = User.objects.create_user(username="python-assessor")
        User_Registration_Table.objects.create(user=self.assessor, active_status="approved", study_path="FRT_DEV")
        RoleGrant.objects.create(user=self.assessor, role="assessor")
        self.other = User.objects.create_user(username="python-other")
        User_Registration_Table.objects.create(user=self.other, active_status="approved", study_path="DS")
        RoleGrant.objects.create(user=self.other, role="assessor")
        self.revision, items = load_catalog()
        self.item = next(row for row in items if "HTML Foundations" in row["title"])
        self.key = self.item["key"]
        self.task = render_lesson(ACTIVITY_SAMPLE, self.item, self.revision, {})["tasks"][0]["key"]
        self.public = [{"name": "public arithmetic", "function": "add", "args": [2,3], "expected": 5}]
        self.hidden = [{"name": "private assessor case", "function": "add", "args": [-10,3], "expected": -7}]
        self.exercise = PythonExercise.objects.create(lesson_key=self.key, revision=self.revision, activity_key=self.task,
            starter="def add(a, b):\n    return a+b", public_tests=self.public, assessor_tests=self.hidden, rubric="Independent evidence", created_by=self.admin)
        LessonReview.objects.create(lesson_key=self.key, revision=self.revision, status="published", rights_basis="Test", quality_checked=True)
        self.lesson_url = reverse("learning:lesson", args=[self.key])
        self.config_url = reverse("learning:python_configure", args=[self.key, self.task])
        self.submit_url = reverse("learning:save_submission", args=[self.key, self.task])
        self.client.force_login(self.learner)

    def record(self, status="submitted"):
        return LessonSubmission.objects.create(user=self.learner, lesson_key=self.key, revision=self.revision, activity_key=self.task,
            activity_title="Practice", lesson_title=self.item["title"], answer="def add(a,b): return a+b", status=status, python_exercise=self.exercise)

    def test_frame_is_opaque_and_hash_pinned(self):
        url = reverse("learning:python_frame")
        result = self.client.get(url)
        self.assertEqual(result.status_code, 200)
        policy = result["Content-Security-Policy"]
        self.assertIn("sandbox allow-scripts", policy)
        self.assertNotIn("allow-same-origin", policy)
        self.assertNotIn("pypi.org", policy)
        self.assertIn("worker-src blob:", policy)
        self.assertEqual(result["X-Frame-Options"], "SAMEORIGIN")
        script = result.content.split(b"<script>",1)[1].split(b"</script>",1)[0]
        digest = base64.b64encode(hashlib.sha256(script).digest()).decode()
        self.assertIn("sha256-"+digest, policy)
        self.assertIn(b"runPythonAsync", script)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

    @patch("learning.centre.lesson_markdown", return_value=ACTIVITY_SAMPLE)
    def test_inline_studio_does_not_disclose_assessor_cases(self, source):
        result = self.client.get(self.lesson_url)
        self.assertContains(result, "data-python-studio")
        self.assertContains(result, "public arithmetic")
        self.assertNotContains(result, "private assessor case")
        self.assertContains(result, "def add(a, b)")
        self.assertIn("frame-src 'self' https://www.youtube-nocookie.com", result["Content-Security-Policy"])
        self.assertNotContains(result, "<iframe")

    @patch("learning.python_views.lesson_markdown", return_value=ACTIVITY_SAMPLE)
    def test_admin_only_versioned_configuration(self, source):
        self.assertEqual(self.client.get(self.config_url).status_code, 403)
        self.client.force_login(self.admin)
        payload = {"revision":self.revision, "starter":"def add(a,b): return a+b", "public_tests":json.dumps(self.public), "assessor_tests":json.dumps(self.hidden), "rubric":"Updated rubric"}
        self.assertEqual(self.client.post(self.config_url,payload).status_code, 302)
        self.assertEqual(PythonExercise.objects.count(), 2)
        self.exercise.refresh_from_db()
        self.assertEqual(self.exercise.rubric, "Independent evidence")
        self.assertEqual(self.client.post(self.config_url,{**payload,"public_tests":"invalid"}).status_code, 200)
        self.assertEqual(PythonExercise.objects.count(), 2)

    @patch("learning.activity_views.lesson_markdown", return_value=ACTIVITY_SAMPLE)
    def test_submission_pins_configuration_and_advisory_report(self, source):
        payload = {"revision":self.revision,"action":"submit","answer":"def add(a,b): return a+b","exercise_id":str(self.exercise.pk),"practice_report":"All passed (learner claim)"}
        self.assertEqual(self.client.post(self.submit_url,{**payload,"exercise_id":"0"}).status_code,409)
        self.assertFalse(LessonSubmission.objects.exists())
        self.assertEqual(self.client.post(self.submit_url,payload).status_code,302)
        record = LessonSubmission.objects.get()
        self.assertEqual(record.python_exercise_id,self.exercise.pk)
        self.assertEqual(record.practice_report,"All passed (learner claim)")
        self.assertFalse(SubmissionGrade.objects.exists())

    def test_grade_authorization_and_history(self):
        record = self.record()
        grade_url = reverse("learning:grade_submission",args=[record.pk])
        results = reverse("learning:grade_results",args=[record.pk])
        self.assertEqual(self.client.get(grade_url).status_code,403)
        self.assertContains(self.client.get(results),"Awaiting assessment")
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(grade_url).status_code,404)
        self.assertEqual(self.client.get(results).status_code,404)
        self.client.force_login(self.assessor)
        self.assertContains(self.client.get(grade_url),"private assessor case")
        payload = {"practical":48,"defence":23,"documentation":8,"feedback":"Independent assessment","test_evidence":"Observed tests","confirm":"on","last_grade":""}
        self.assertEqual(self.client.post(grade_url,{**payload,"practical":61}).status_code,200)
        self.assertEqual(self.client.post(grade_url,{**payload,"confirm":""}).status_code,200)
        self.assertFalse(SubmissionGrade.objects.exists())
        self.assertEqual(self.client.post(grade_url,payload).status_code,302)
        first = SubmissionGrade.objects.get()
        self.assertEqual(first.total,79)
        self.assertEqual(self.client.post(grade_url,payload).status_code,200)
        self.assertEqual(self.client.post(grade_url,{**payload,"last_grade":str(first.pk),"practical":50}).status_code,302)
        self.assertEqual(SubmissionGrade.objects.count(),2)
        self.client.force_login(self.learner)
        result = self.client.get(results)
        self.assertContains(result,"81/100")
        self.assertContains(result,"79/100")
        self.assertNotContains(result,"private assessor case")

    def test_assessor_cannot_grade_draft_or_own_submission(self):
        record = self.record(status="draft")
        url = reverse("learning:grade_submission",args=[record.pk])
        self.client.force_login(self.assessor)
        self.assertEqual(self.client.get(url).status_code,404)
        record.status = "submitted"
        record.user = self.assessor
        record.save()
        self.assertEqual(self.client.get(url).status_code,404)

    def test_bounded_case_schema(self):
        self.assertEqual(validate_cases(json.dumps(self.public)),self.public)
        for invalid in ("{}", '[{"name":"x","function":"__import__","args":[],"expected":1}]', '[{"name":"x","function":"f","args":[],"expected":NaN}]'):
            with self.assertRaises(ValidationError):
                validate_cases(invalid)


class CompactLibraryTests(ResourceLibraryTests):
    def test_compact_view_removes_noise_and_empty_files(self):
        response = self.client.get(self.url)
        self.assertContains(response, 'class="library-grid"')
        self.assertContains(response, '<summary>Library information</summary>')
        for text in ("Your department resources", "Department drafts", "Official BIH learning materials",
                     "placeholder drafts", "Original GitHub resource", "Review all departments"):
            self.assertNotContains(response, text)
        revision, items = load_catalog()
        empty = [item for item in items if not item["available"] and item["path"].startswith("SOFTWARE DEVELOPMENT/FRONTEND/")]
        for item in empty:
            self.assertNotContains(response, item["url"])
        self.assertTrue(all(item["available"] for group in response.context["groups"] for item in group["items"]))

    def test_withheld_is_hidden_from_participant_but_reviewable_by_admin(self):
        revision, items = load_catalog()
        item = next(row for row in items if "HTML Foundations" in row["title"])
        LessonReview.objects.create(lesson_key=item["key"], revision=revision, status="blocked")
        self.assertNotContains(self.client.get(self.url), item["title"])
        RoleGrant.objects.create(user=self.user, role="administrator")
        response = self.client.get(self.url)
        self.assertContains(response, item["title"])
        self.assertContains(response, reverse("learning:review_lesson", args=[item["key"]]))
        self.assertContains(response, "Withheld")
        self.assertNotContains(response, item["url"])

    def test_published_lesson_and_progress_remain_accessible(self):
        revision, items = load_catalog()
        item = next(row for row in items if "HTML Foundations" in row["title"])
        LessonReview.objects.create(lesson_key=item["key"], revision=revision, status="published")
        PersonalLesson.objects.create(user=self.user, lesson_key=item["key"], revision=revision, progress="in_progress", bookmarked=True)
        response = self.client.get(self.url)
        self.assertContains(response, reverse("learning:lesson", args=[item["key"]]))
        self.assertContains(response, "Resume")
        self.assertContains(response, 'aria-label="Bookmarked"')
        self.assertNotContains(response, reverse("learning:review_lesson", args=[item["key"]]))


from .python_assessment import ExerciseForm, validate_sql_cases


class EngineeringStudioTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="engineering-learner")
        User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="FRT_DEV")
        self.client.force_login(self.user)
        self.url = reverse("learning:engineering_studio")

    def test_tool_registry_and_native_blockers(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Engineering Studio")
        self.assertContains(response, "JavaScript")
        self.assertContains(response, "SQLite")
        self.assertContains(response, "Manual only")
        self.assertEqual(response.context["tools"][0]["id"],"html")
        for language in ("javascript","typescript","html","css","sql","json","yaml","network"):
            result = self.client.get(self.url, {"language":language})
            self.assertContains(result, 'data-language="'+language+'"')
            self.assertContains(result, "data-eng-run")
        result = self.client.get(self.url, {"language":"bash"})
        self.assertContains(result,"Native execution not provisioned")
        self.assertNotContains(result,"data-eng-run")
        self.assertEqual(self.client.get(self.url,{"language":"invalid"}).status_code,404)

    def test_frame_csp_and_login_gate(self):
        result = self.client.get(reverse("learning:engineering_frame"))
        self.assertEqual(result.status_code,200)
        policy = result["Content-Security-Policy"]
        self.assertIn("sandbox allow-scripts",policy)
        self.assertIn("connect-src 'none'",policy)
        self.assertNotIn("allow-same-origin",policy)
        self.assertEqual(result["X-Frame-Options"],"SAMEORIGIN")
        script = result.content.split(b"<script>",1)[1].split(b"</script>",1)[0]
        digest = base64.b64encode(hashlib.sha256(script).digest()).decode()
        self.assertIn("sha256-"+digest,policy)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("learning:engineering_frame")).status_code,302)

    def test_language_configuration_validation(self):
        cases=[{"name":"Rows","expected":[["Ada",82]],"setup":""}]
        self.assertEqual(validate_sql_cases(json.dumps(cases)),cases)
        for invalid in ('{}','[{"name":"x","expected":[[{}]]}]','[{"name":"x","expected":[[NaN]]}]'):
            with self.assertRaises(ValidationError):
                validate_sql_cases(invalid)
        form=ExerciseForm({"language":"sql","starter":"SELECT * FROM students","public_tests":json.dumps(cases),"rubric":"Review"})
        self.assertTrue(form.is_valid(),form.errors)
        form=ExerciseForm({"language":"docker","starter":"","public_tests":json.dumps(cases),"rubric":"Review"})
        self.assertFalse(form.is_valid())

    @patch("learning.centre.lesson_markdown",return_value=ACTIVITY_SAMPLE)
    def test_language_aware_inline_and_private_tests(self,source):
        revision, items=load_catalog()
        item=next(row for row in items if "HTML Foundations" in row["title"])
        task=render_lesson(ACTIVITY_SAMPLE,item,revision,{})["tasks"][0]["key"]
        LessonReview.objects.create(lesson_key=item["key"],revision=revision,status="published",quality_checked=True)
        exercise=PythonExercise.objects.create(lesson_key=item["key"],revision=revision,activity_key=task,language="javascript",
             starter="function add(a,b){return a+b;}",public_tests=[{"name":"public JS","function":"add","args":[1,2],"expected":3}],
             assessor_tests=[{"name":"secret JS","function":"add","args":[2,2],"expected":4}],rubric="Review")
        response=self.client.get(reverse("learning:lesson",args=[item["key"]]))
        self.assertContains(response,'data-language="javascript"')
        self.assertContains(response,"public JS")
        self.assertNotContains(response,"secret JS")
        self.assertContains(response, "function add")
        self.assertContains(response, 'name="exercise_id" value="'+str(exercise.pk)+'"')


class BilmTests(TestCase):
    def test_allowlisted_fences_are_rendered_without_source_html(self):
        from learning.bilm import NAMES
        from learning.reader import render_lesson
        revision, items = load_catalog()
        item = next(i for i in items if i["path"] == "DATA SCIENCE/Python For Data V2.md")
        md = "\n\n".join("```bilm\n"+name+"\n```" for name in sorted(NAMES))
        md += "\n\n```bilm\n<script>alert(1)</script>\n```\n\n<script>alert(2)</script>"
        result = render_lesson(md,item,revision,{})["html"]
        for name in NAMES:
            self.assertIn('data-bilm="'+name+'"',result)
        self.assertEqual(result.count('class="bilm"'),12)
        self.assertNotIn("<script>",result)
        self.assertIn("&lt;script&gt;",result)

    def test_v2_has_distinct_immutable_identity_and_department_scope(self):
        from learning.catalog import available_items, find_lesson
        revision, items = load_catalog()
        old = next(i for i in items if i["path"] == "DATA SCIENCE/Python For Data.md")
        new = next(i for i in items if i["path"] == "DATA SCIENCE/Python For Data V2.md")
        self.assertNotEqual(old["key"],new["key"])
        self.assertEqual(old["source_revision"],revision)
        self.assertEqual(new["source_revision"],"a38e075d8778f73842f261d4cfce0877743b5b22")
        self.assertEqual(new["source_path"],old["path"])
        self.assertIn(new["source_revision"],new["url"])
        self.assertEqual(find_lesson(new["key"],"DE")[1]["key"],new["key"])
        self.assertEqual(find_lesson(new["key"],"FRT_DEV")[1],None)

    def test_public_exercise_drafts_validate(self):
        import json
        from pathlib import Path
        from learning.python_assessment import ExerciseForm
        config=json.loads(Path(__file__).with_name("foundation_v2_public_exercises.json").read_text(encoding="utf-8"))
        self.assertEqual(len(config["exercises"]),10)
        self.assertEqual(sum(len(row["public_tests"]) for row in config["exercises"]),17)
        for row in config["exercises"]:
            self.assertNotIn("assessor_tests",row)
            form=ExerciseForm({"language":row["language"],"starter":row["starter"],"public_tests":json.dumps(row["public_tests"]),"rubric":row["rubric"]})
            self.assertTrue(form.is_valid(),form.errors)

    @patch("learning.centre.lesson_markdown",return_value="# Foundation\n\n```bilm\nweighted-score\n```\n\n- [ ] Learn\n")
    def test_published_v2_reader_serves_local_assets_and_exact_source(self, source):
        user=User.objects.create_superuser(username="bilm-learner")
        User_Registration_Table.objects.create(user=user,active_status="approved",study_path="DS")
        self.client.force_login(user)
        revision,items=load_catalog()
        new=next(i for i in items if i["path"]=="DATA SCIENCE/Python For Data V2.md")
        LessonReview.objects.create(lesson_key=new["key"],revision=revision,status="published",quality_checked=True)
        response=self.client.get(reverse("learning:review_lesson",args=[new["key"]]))
        self.assertContains(response,'data-bilm="weighted-score"')
        self.assertContains(response,"learning/bilm.js")
        self.assertContains(response,"learning/bilm.css")
        self.assertContains(response,"a38e075d8778")
        source.assert_called_once_with(new["source_revision"],new["source_path"],new["sha"],new["size"])
        self.assertIn("script-src 'self'",response["Content-Security-Policy"])


class CompactLessonReaderTests(LearningCentreTests):
    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_learner_view_has_no_admin_metadata(self, source):
        self.publish()
        response = self.client.get(self.url)
        for wording in ("Source version", "View original GitHub document", "Source details",
                        "Original video thumbnails load", "Publication settings", "Administrator review preview"):
            self.assertNotContains(response, wording)
        self.assertContains(response, "Load YouTube video")
        self.assertContains(response, 'id="learning-record"')
        self.assertContains(response, "My results")
        self.assertContains(response, reverse("learning:my_submissions"))

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_admin_details_are_collapsed_and_review_still_works(self, source):
        self.client.force_login(self.admin)
        response = self.client.get(self.review_url)
        self.assertContains(response, "<summary><strong>Publication settings</strong></summary>")
        self.assertContains(response, "<summary>Source details</summary>")
        self.assertContains(response, "View original GitHub document")
        self.assertContains(response, "Save and open published lesson")

    def test_v2_transition_is_shortened_without_changing_activities(self):
        revision, items = load_catalog()
        item = next(i for i in items if i["path"] == "DATA SCIENCE/Python For Data V2.md")
        md = "# Foundation\n\n- [ ] Learn\n\n## Lab 01\n\nSubmit work.\n\n## Next step\n\n```bilm\nlesson-completion\n```\n\nAfter the common foundation and its competence assessment, proceed to the chosen specialist foundation:\n\n[Data Analyst](Data%20Analyst/)\n"
        result = render_lesson(md, item, revision, {})
        self.assertIn("Foundation progress", result["html"])
        self.assertIn("Next pathways", result["html"])
        self.assertNotIn("After the common foundation", result["html"])
        self.assertNotIn("Saved through the lesson checklist", result["html"])
        original = render_lesson(md, {**item, "source_revision":revision}, revision, {})
        self.assertEqual(result["checks"], original["checks"])
        self.assertEqual(result["tasks"], original["tasks"])


class MandatoryDataFoundationTests(TestCase):
    def setUp(self):
        from learning.prerequisites import FOUNDATION_PATH
        self.user = User.objects.create_user(username="data-gateway-learner")
        self.profile = User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="DS")
        self.admin = User.objects.create_superuser(username="data-gateway-admin")
        self.client.force_login(self.user)
        self.revision, items = load_catalog()
        self.foundation = next(i for i in items if i["path"] == FOUNDATION_PATH)
        self.old = next(i for i in items if i["path"] == "DATA SCIENCE/Python For Data.md")
        self.specialist = next(i for i in items if i["path"].startswith("DATA SCIENCE/Data Scientist/") and i["available"])
        for item in (self.foundation,self.specialist):
            LessonReview.objects.create(lesson_key=item["key"],revision=self.revision,status="published",quality_checked=True,allow_video=True)
        self.url=reverse("learning:lesson",args=[self.specialist["key"]])
        self.foundation_url=reverse("learning:foundation_v3_home")

    def submit(self, title, index, *, lesson=None, status="submitted", user=None):
        from learning.models import LessonSubmission
        item=lesson or self.foundation
        return LessonSubmission.objects.create(user=user or self.user,lesson_key=item["key"],revision=self.revision,
            activity_key=hashlib.sha256(str(index).encode()).hexdigest(),activity_title=title,
            lesson_title=item["title"],answer="Evidence",status=status)

    def grade(self, submission, mark):
        from learning.models import SubmissionGrade
        practical=min(60,mark)
        defence=min(30,mark-practical)
        return SubmissionGrade.objects.create(submission=submission,grader=self.admin,practical=practical,
            defence=defence,documentation=mark-practical-defence,feedback="Reviewed evidence")

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_specialist_read_and_write_locked_but_foundation_open(self, source):
        from learning.prerequisites import foundation_status
        self.assertContains(self.client.get(self.url),"Locked",status_code=403)
        self.assertRedirects(self.client.get(self.foundation_url),reverse("learning:foundation_v3",args=["lab-01"])+"?stage=learn")
        key=self.specialist["key"]
        self.assertEqual(self.client.post(reverse("learning:save_lesson",args=[key]),{"revision":self.revision}).status_code,403)
        self.assertEqual(self.client.post(reverse("learning:save_checklist",args=[key]),{"revision":self.revision}).status_code,403)
        self.assertEqual(self.client.post(reverse("learning:save_submission",args=[key,"test"]),{"revision":self.revision}).status_code,403)
        self.assertEqual(self.client.get(reverse("learning:video_info",args=[key,"qz0aGYrrlhU"])).status_code,403)
        self.assertFalse(foundation_status(self.user,"DS")["passed"])
        response=self.client.get(reverse("learning:content_list"))
        self.assertContains(response,"Common Data Foundations")
        self.assertContains(response,"Locked")
        self.assertNotContains(response,self.specialist["url"])
        self.assertContains(response,self.foundation_url)

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_latest_official_capstone_and_all_nine_labs_required(self, source):
        from learning.prerequisites import LAB_TITLES,CAPSTONE_TITLE,foundation_status
        PersonalLesson.objects.create(user=self.user,lesson_key=self.foundation["key"],revision=self.revision,progress="completed")
        self.submit(LAB_TITLES[-1],100,lesson=self.old)
        for index,title in enumerate(LAB_TITLES[:-1]):
            self.submit(title,index)
        draft=self.submit(LAB_TITLES[-1],8,status="draft")
        capstone=self.submit(CAPSTONE_TITLE,9)
        self.grade(capstone,85)
        self.assertFalse(foundation_status(self.user,"DS")["passed"])
        draft.status="submitted"
        draft.save(update_fields=["status"])
        self.grade(capstone,64)
        self.assertFalse(foundation_status(self.user,"DS")["passed"])
        self.assertEqual(self.client.get(self.url).status_code,403)
        self.grade(capstone,65)
        self.assertTrue(foundation_status(self.user,"DS")["passed"])
        self.assertEqual(self.client.get(self.url).status_code,200)
        self.grade(capstone,50)
        self.assertFalse(foundation_status(self.user,"DS")["passed"])
        self.assertEqual(self.client.get(self.url).status_code,403)

    @patch("learning.centre.lesson_markdown", return_value=SAMPLE)
    def test_admin_review_remains_accessible_and_no_auto_publication(self, source):
        self.client.force_login(self.admin)
        response=self.client.get(reverse("learning:review_lesson",args=[self.specialist["key"]]))
        self.assertEqual(response.status_code,200)
        self.client.force_login(self.user)
        LessonReview.objects.filter(lesson_key=self.foundation["key"],revision=self.revision).delete()
        self.assertContains(self.client.get(self.url),"Common Data Foundations",status_code=403)
        self.assertFalse(LessonReview.objects.filter(lesson_key=self.foundation["key"],revision=self.revision).exists())

    def test_engineering_and_nondata_scopes(self):
        from learning.prerequisites import foundation_status,locked
        self.profile.study_path="DE"
        self.profile.save(update_fields=["study_path"])
        status=foundation_status(self.user,"DE")
        self.assertFalse(status["passed"])
        self.assertTrue(locked({"path":"DATA SCIENCE/Data Engineer/Level 1.md"},status))
        self.assertTrue(locked({"path":"DATA SCIENCE/SQL/SQL.md"},status))
        self.assertFalse(locked(self.foundation,status))
        self.assertIsNone(foundation_status(self.user,"FRT_DEV"))
        self.assertContains(self.client.get(reverse("learning:content_list")),"Common Data Foundations")

    def test_required_headings_match_public_exercise_configuration(self):
        from learning.prerequisites import LAB_TITLES,CAPSTONE_TITLE
        from pathlib import Path
        import json
        config=json.loads(Path(__file__).with_name("foundation_v2_public_exercises.json").read_text(encoding="utf-8"))
        self.assertEqual([r["heading"] for r in config["exercises"]],list(LAB_TITLES)+[CAPSTONE_TITLE])
        source="# Foundation\n\n"+"\n\n".join("### "+title+"\n\nSubmit work." for title in (*LAB_TITLES,CAPSTONE_TITLE))
        result=render_lesson(source,self.foundation,self.revision,{})
        self.assertEqual([task["title"] for task in result["tasks"]],list(LAB_TITLES)+[CAPSTONE_TITLE])

    def test_locked_pathway_links_route_to_foundation(self):
        md="[Data Scientist](Data%20Scientist/)\n\n[Resource](Data%20Scientist/Level%201%20-%20Foundations.md)"
        result=render_lesson(md,self.foundation,self.revision,{},data_foundation_locked=True)
        self.assertEqual(result["html"].count('href="'+self.foundation_url+'"'),2)


class ApprovedFoundationPublicationTests(TestCase):
    def test_explicit_release_is_scoped_idempotent_and_preserves_staff_configuration(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        from learning.bilm import NAMES
        from learning.prerequisites import FOUNDATION_PATH, LAB_TITLES, CAPSTONE_TITLE
        from learning.models import PythonExercise
        revision, items = load_catalog()
        item=next(i for i in items if i["path"]==FOUNDATION_PATH)
        scope={"lesson_key":item["key"],"revision":revision}
        source="# Foundation\n\n"+"\n\n".join("```bilm\n"+name+"\n```" for name in sorted(NAMES))+"\n\n"+"\n\n".join("### "+title+"\n\nSubmit work." for title in (*LAB_TITLES,CAPSTONE_TITLE))
        tasks=render_lesson(source,item,revision,{})["tasks"]
        existing=PythonExercise.objects.create(**scope,activity_key=tasks[0]["key"],starter="Keep me",rubric="Existing")
        with patch("learning.management.commands.publish_data_foundation.lesson_markdown",return_value=source):
            with self.assertRaises(CommandError):
                call_command("publish_data_foundation")
            self.assertFalse(LessonReview.objects.exists())
            call_command("publish_data_foundation",confirm_approved_release=True)
            call_command("publish_data_foundation",confirm_approved_release=True)
        review=LessonReview.objects.get(**scope)
        self.assertEqual(review.status,"published")
        self.assertTrue(review.quality_checked)
        self.assertFalse(review.allow_video)
        self.assertEqual(LessonReview.objects.count(),1)
        self.assertEqual(PythonExercise.objects.filter(**scope).count(),10)
        existing.refresh_from_db()
        self.assertEqual(existing.starter,"Keep me")


class FoundationV3Tests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(username="v3-learner")
        self.profile=User_Registration_Table.objects.create(user=self.user,active_status="approved",study_path="DS")
        self.admin=User.objects.create_superuser(username="v3-assessor")
        self.client.force_login(self.user)
        from learning.foundation_v3 import VERSION
        self.version=VERSION
        self.url=reverse("learning:foundation_v3",args=["lab-01"])

    def post(self,action,**data):
        return self.client.post(self.url,{"version":self.version,"action":action,**data})

    def answers(self,wrong=False):
        import json
        from learning.foundation_v3 import curriculum
        return {q["id"]:("incorrect" if wrong else json.dumps(q["answer"]) if q["kind"]=="output" else q["answer"]) for q in curriculum()["labs"][0]["questions"]}

    def master(self):
        self.assertEqual(self.post("learn").status_code,302)
        self.assertEqual(self.post("demo").status_code,302)
        self.assertEqual(self.post("practice",**self.answers()).status_code,302)

    def test_curriculum_has_34_labs_188_questions_102_valid_cases(self):
        from learning.foundation_v3 import curriculum, units, exercise_defaults, check_question
        import json
        data=curriculum()
        self.assertEqual(len(data["labs"]),34)
        self.assertEqual([sum(x["phase"]==i for x in data["labs"]) for i in range(1,7)],[8,5,6,6,5,4])
        self.assertEqual(sum(len(x["questions"]) for x in data["labs"]),188)
        self.assertEqual(sum(len(x["tests"]) for x in data["labs"]),102)
        self.assertEqual(len(units()),41)
        for lab in data["labs"]:
            self.assertGreaterEqual(len(lab["questions"]),5)
            self.assertEqual(len({q["id"] for q in lab["questions"]}),len(lab["questions"]))
            self.assertEqual(len(exercise_defaults({**lab,"kind":"lab"})["public_tests"]),3)
            for q in lab["questions"]:
                self.assertTrue(check_question(q,json.dumps(q["answer"]) if q["kind"]=="output" else q["answer"]))

    def test_practice_is_server_checked_and_required(self):
        from learning.foundation_v3 import snapshot
        from learning.models import FoundationPracticeAttempt, LessonSubmission
        self.assertContains(self.client.get(self.url),"Variables and data types")
        self.assertEqual(self.post("practice",**self.answers()).status_code,403)
        self.assertEqual(self.post("submit",attempt="1",answer="code").status_code,403)
        self.assertEqual(self.client.get(reverse("learning:foundation_v3",args=["lab-02"])).status_code,403)
        self.assertEqual(self.post("learn").status_code,302)
        self.assertEqual(self.post("demo").status_code,302)
        self.assertEqual(self.post("practice",**self.answers(wrong=True)).status_code,302)
        self.assertEqual(FoundationPracticeAttempt.objects.get().correct,0)
        self.assertFalse(snapshot(self.user)[0]["lab_open"])
        self.assertEqual(self.post("draft",attempt="1",answer="code").status_code,403)
        self.assertEqual(self.post("practice",**self.answers()).status_code,302)
        self.assertTrue(snapshot(self.user)[0]["lab_open"])
        self.assertContains(self.client.get(self.url,{"stage":"lab"}),"data-python-studio")
        self.assertEqual(self.post("draft",attempt="1",answer="draft").status_code,302)
        self.assertContains(self.client.get(self.url,{"stage":"lab"}),"draft")
        self.assertEqual(self.post("submit",attempt="1",answer="final").status_code,302)
        self.assertEqual(self.post("draft",attempt="1",answer="tampered").status_code,409)
        self.assertEqual(LessonSubmission.objects.get().answer,"final")
        self.assertEqual(self.client.get(reverse("learning:foundation_v3",args=["lab-02"])).status_code,200)

    def test_reassessment_and_phase_gate(self):
        from learning.foundation_v3 import units, snapshot, VERSION, REVISION, LESSON_KEY, activity_key
        from learning.models import FoundationPracticeAttempt, LessonSubmission, SubmissionGrade
        # Synthetic already-completed first phase labs.
        for unit in units()[:8]:
            FoundationPracticeAttempt.objects.create(user=self.user,version=VERSION,unit=unit["key"],answers={},correct=5,total=5)
            LessonSubmission.objects.create(user=self.user,lesson_key=LESSON_KEY,revision=REVISION,activity_key=activity_key(unit["key"],1),
                activity_title=unit["title"],lesson_title="V3",answer="Evidence",status="submitted")
        self.url=reverse("learning:foundation_v3",args=["phase-1"])
        self.assertEqual(self.client.get(self.url).status_code,200)
        self.assertEqual(self.post("submit",attempt="1",answer="project").status_code,302)
        record=snapshot(self.user)[8]["record"]
        self.assertEqual(self.client.get(reverse("learning:foundation_v3",args=["lab-09"])).status_code,403)
        SubmissionGrade.objects.create(submission=record,grader=self.admin,practical=40,defence=10,documentation=5,feedback="Revise")
        self.assertEqual(self.post("retry").status_code,302)
        self.assertEqual(self.post("submit",attempt="2",answer="improved").status_code,302)
        revised=snapshot(self.user)[8]["record"]
        self.assertNotEqual(record.pk,revised.pk)
        SubmissionGrade.objects.create(submission=revised,grader=self.admin,practical=50,defence=10,documentation=5,feedback="Passed")
        self.assertEqual(self.client.get(reverse("learning:foundation_v3",args=["lab-09"])).status_code,200)
        record.refresh_from_db()
        self.assertEqual(record.answer,"project")
        self.assertEqual(record.grades.first().total,55)

    def test_scoped_access_bank_and_autosave(self):
        self.assertEqual(self.client.get(reverse("learning:foundation_v3_bank")).status_code,403)
        self.master()
        result=self.client.post(self.url,{"version":self.version,"action":"draft","attempt":"1","answer":"Saved"},HTTP_X_FOUNDATION_AUTOSAVE="1")
        self.assertEqual(result.json(),{"saved":True})
        self.assertEqual(self.client.post(self.url,{"version":"other","action":"draft","attempt":"1"}).status_code,409)
        self.assertEqual(self.post("draft",attempt="1",answer="x",evidence_url="https://example.com/x").status_code,400)
        other=User.objects.create_user(username="v3-other")
        User_Registration_Table.objects.create(user=other,active_status="approved",study_path="DE")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(self.url),"Saved")
        self.assertEqual(self.client.get(self.url,{"stage":"lab"}).status_code,302)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("learning:foundation_v3_bank")),"Foundation question bank")
        self.client.force_login(self.user)
        self.profile.study_path="FRT_DEV"
        self.profile.save(update_fields=["study_path"])
        self.assertEqual(self.client.get(self.url).status_code,403)

    def test_current_foundation_is_mandatory(self):
        from learning.prerequisites import foundation_status
        from learning.foundation_v3 import REVISION
        status=foundation_status(self.user,"DS")
        self.assertEqual(status["labs_total"],34)
        self.assertFalse(status["passed"])


class FinalFoundationReleaseTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(username="final-foundation")
        User_Registration_Table.objects.create(user=self.user,active_status="approved",study_path="DS")
        self.client.force_login(self.user)
        self.revision, self.items=load_catalog()
    def test_single_course_and_legacy_read_redirect_and_write_denial(self):
        from learning.prerequisites import archived_foundation
        response=self.client.get(reverse("learning:content_list"))
        self.assertContains(response,"Common Data Foundations")
        self.assertNotContains(response,"Python For Data V2")
        self.assertNotContains(response,"Explore V3")
        self.assertNotContains(response,"Python For Data</h3>")
        for item in self.items:
            if archived_foundation(item):
                self.assertRedirects(self.client.get(reverse("learning:lesson",args=[item["key"]])),reverse("learning:foundation_v3_home"),fetch_redirect_response=False)
                self.assertEqual(self.client.post(reverse("learning:save_submission",args=[item["key"],"test"]),{"revision":self.revision}).status_code,403)
        response=self.client.get(reverse("learning:foundation_v3",args=["lab-01"]))
        self.assertContains(response,"Common Data Foundations")
        # Check displayed text rather than random CSRF tokens or asset filenames.
        from html.parser import HTMLParser
        class VisibleText(HTMLParser):
            def __init__(self):
                super().__init__()
                self.parts = []
                self.skip = 0
            def handle_starttag(self, tag, attrs):
                if tag in {"script", "style"}:
                    self.skip += 1
            def handle_endtag(self, tag):
                if tag in {"script", "style"}:
                    self.skip = max(0, self.skip - 1)
            def handle_data(self, data):
                if not self.skip:
                    self.parts.append(data)
        parser = VisibleText()
        parser.feed(response.content.decode())
        visible = " ".join(parser.parts)
        for obsolete_label in ("Pilot", "V2", "V3"):
            self.assertNotIn(obsolete_label, visible)
    def test_new_course_requires_all_practice_labs_phases_and_capstone(self):
        from learning.foundation_v3 import units, VERSION, REVISION, LESSON_KEY, activity_key
        from learning.models import FoundationPracticeAttempt, LessonSubmission, SubmissionGrade
        from learning.prerequisites import foundation_status
        grader=User.objects.create_superuser(username="final-grader")
        for unit in units():
            if unit["kind"]=="lab":
                FoundationPracticeAttempt.objects.create(user=self.user,version=VERSION,unit=unit["key"],answers={},correct=5,total=5)
            record=LessonSubmission.objects.create(user=self.user,lesson_key=LESSON_KEY,revision=REVISION,
                activity_key=activity_key(unit["key"],1),activity_title=unit["title"],lesson_title="Common Data Foundations",answer="Evidence",status="submitted")
            if unit["kind"]!="lab":
                SubmissionGrade.objects.create(submission=record,grader=grader,practical=50,defence=10,documentation=5,feedback="Pass")
        self.assertTrue(foundation_status(self.user,"DS")["passed"])
        self.assertTrue(foundation_status(self.user,"DE")["passed"])
        FoundationPracticeAttempt.objects.filter(user=self.user,unit="lab-01").delete()
        self.assertFalse(foundation_status(self.user,"DS")["passed"])


class FoundationTeachingTests(TestCase):
    def test_every_lab_has_distinct_teaching_and_visual_trace(self):
        from learning.foundation_v3 import curriculum
        from learning.foundation_teaching import teaching_notes
        notes=teaching_notes()
        labs=curriculum()["labs"]
        self.assertEqual(set(notes),{lab["id"] for lab in labs})
        self.assertEqual(len(notes),34)
        self.assertEqual(len({row["analogy"] for row in notes.values()}),34)
        self.assertEqual(sum(len(row["trace"]) for row in notes.values()),122)
        for lab in labs:
            row=notes[lab["id"]]
            self.assertGreaterEqual(len(row["explanation"]),3)
            self.assertGreaterEqual(len(row["syntax"]),3)
            self.assertGreaterEqual(len(row["trace"]),3)
            self.assertGreaterEqual(len(row["mistakes"]),2)
            self.assertTrue(row["career"])
        self.assertEqual([row["state"] for row in notes["04"]["trace"]][1:6],
            ["0 + 3 = 3","3 + 5 = 8","8 + 2 = 10","10 + 4 = 14","14 + 6 = 20"])

    def test_learn_stage_contains_teaching_before_practice(self):
        from learning.foundation_v3 import VERSION
        user=User.objects.create_user(username="foundation-teaching-test")
        User_Registration_Table.objects.create(user=user,active_status="approved",study_path="DS")
        self.client.force_login(user)
        url=reverse("learning:foundation_v3",args=["lab-01"])
        response=self.client.get(url)
        for wording in ("What you will learn","Think of it like this","Understanding the concept",
                        "How to read the code","Worked example","Common mistakes and how to fix them",
                        "Where you will use this","Continue to demonstration"):
            self.assertContains(response,wording)
        self.assertContains(response,"labelled containers")
        self.assertNotContains(response,"Open laboratory")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"submit","attempt":"1","answer":"bypass"}).status_code,403)
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"learn"}).status_code,302)
        demo=self.client.get(url,{"stage":"demo"})
        self.assertContains(demo,"data-fv-trace")
        self.assertContains(demo,"data-python-studio")


class FoundationAlignedTeachingTests(TestCase):
    def test_every_lab_has_guided_code_explanation_and_video(self):
        import ast
        from learning.foundation_v3 import units
        from learning.foundation_teaching import guided_for_unit, companion_videos, guided_examples
        labs=[u for u in units() if u["kind"]=="lab"]
        self.assertEqual(len(guided_examples()),34)
        video_ids=set()
        for unit in labs:
            example=guided_for_unit(unit)
            self.assertTrue(example["title"] and example["output"])
            ast.parse(example["code"])
            self.assertGreaterEqual(len(example["steps"]),3)
            self.assertTrue(example["try_it"] and example["solution"])
            self.assertNotIn(unit["starter"].splitlines()[0],example["code"])
            resources=companion_videos(unit)
            self.assertTrue(resources)
            for video in resources:
                video_ids.add(video["id"])
                self.assertEqual(video["url"],"https://www.youtube.com/watch?v="+video["id"])
        self.assertEqual(video_ids,{"wUSDVGivd-8","b093aqAZiPU","zI5ducyfyNc","QUT1VHiLmmI","EXIgjIBu4EU","2uvysYbKdjM","OZOOLe2imFo"})

    def test_first_lesson_teaches_function_dictionary_json_and_video_before_practice(self):
        from learning.foundation_v3 import VERSION
        user=User.objects.create_user(username="guided-foundation")
        User_Registration_Table.objects.create(user=user,active_status="approved",study_path="DS")
        self.client.force_login(user)
        url=reverse("learning:foundation_v3",args=["lab-01"])
        response=self.client.get(url)
        for wording in ("Before your first lab","A function is a small reusable program",
                        "A dictionary groups named fields","How to enter practice answers",
                        "Video companion","wUSDVGivd-8","b093aqAZiPU"):
            self.assertContains(response,wording)
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"learn"}).status_code,302)
        response=self.client.get(url,{"stage":"demo"})
        self.assertContains(response,"Editable guided example")
        self.assertContains(response,"def make_book")
        self.assertContains(response,"data-python-studio")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"submit","attempt":"1","answer":"bypass"}).status_code,403)


class FoundationInlineVideoTests(TestCase):
    def test_curated_players_and_scoped_csp(self):
        from learning.foundation_v3 import VERSION
        user=User.objects.create_user(username="inline-foundation-video")
        User_Registration_Table.objects.create(user=user,active_status="approved",study_path="DS")
        self.client.force_login(user)
        url=reverse("learning:foundation_v3",args=["lab-01"])
        response=self.client.get(url)
        self.assertContains(response,'data-fv-video data-video-id="wUSDVGivd-8"')
        self.assertContains(response,'data-fv-video-play',count=2)
        self.assertContains(response,'foundation_video.js')
        self.assertContains(response,'Watch on YouTube')
        self.assertNotContains(response,'<iframe')
        self.assertIn("frame-src 'self' https://www.youtube-nocookie.com;",response["Content-Security-Policy"])
        self.assertIn("script-src 'self';",response["Content-Security-Policy"])
        self.assertIn("connect-src 'self';",response["Content-Security-Policy"])
        self.assertEqual(response["Referrer-Policy"],"strict-origin")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"learn"}).status_code,302)
        demo=self.client.get(url,{"stage":"demo"})
        self.assertNotContains(demo,"data-fv-video-play")
        self.assertNotIn("https://www.youtube-nocookie.com",demo["Content-Security-Policy"])
        self.assertNotIn("https://i.ytimg.com",demo["Content-Security-Policy"])
        self.assertEqual(demo["Referrer-Policy"],"same-origin")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"demo"}).status_code,302)
        practice=self.client.get(url,{"stage":"practice"})
        self.assertNotContains(practice,"data-fv-video-play")
        self.assertNotIn("youtube-nocookie.com",practice["Content-Security-Policy"])
        self.assertEqual(practice["Referrer-Policy"],"same-origin")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"submit","attempt":"1","answer":"bypass"}).status_code,403)


    def test_thumbnails_and_distinct_stage_content(self):
        from learning.foundation_v3 import VERSION
        user=User.objects.create_user(username="distinct-foundation-stages")
        User_Registration_Table.objects.create(user=user,active_status="approved",study_path="DS")
        self.client.force_login(user)
        url=reverse("learning:foundation_v3",args=["lab-01"])
        learn=self.client.get(url)
        self.assertContains(learn,'https://i.ytimg.com/vi/wUSDVGivd-8/hqdefault.jpg')
        self.assertContains(learn,'https://i.ytimg.com/vi/b093aqAZiPU/hqdefault.jpg')
        self.assertIn("img-src 'self' https://i.ytimg.com;",learn["Content-Security-Policy"])
        self.assertContains(learn,"Understanding the concept")
        self.assertNotContains(learn,"data-fv-trace")
        self.assertNotContains(learn,"def make_book")
        self.assertNotContains(learn,"data-python-studio")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"learn"}).status_code,302)
        demo=self.client.get(url,{"stage":"demo"})
        self.assertContains(demo,"data-fv-trace")
        self.assertContains(demo,"Editable guided example")
        self.assertContains(demo,"def make_book",count=1)
        self.assertContains(demo,"data-python-studio",count=1)
        self.assertContains(demo,"Try it yourself")
        self.assertNotContains(demo,"data-fv-video-play")
        self.assertNotContains(demo,"Understanding the concept")
        self.assertNotContains(demo,"data-fv-demo-code")
        self.assertContains(demo,'href="?stage=learn">Review lesson</a>')
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"demo"}).status_code,302)
        practice=self.client.get(url,{"stage":"practice"})
        self.assertNotIn("i.ytimg.com",practice["Content-Security-Policy"])
        self.assertNotContains(practice,"data-fv-video-play")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"submit","attempt":"1","answer":"bypass"}).status_code,403)


class AdaptiveCareerRoadmapTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="roadmap-participant")
        self.profile = User_Registration_Table.objects.create(
            user=self.user, active_status="approved", study_path="FRT_DEV", level="BGR")
        self.client.force_login(self.user)
        self.url = reverse("learning:content_list")

    def test_roadmap_uses_catalogue_without_invented_foundation_requirements(self):
        from django.contrib.staticfiles import finders
        response = self.client.get(self.url)
        self.assertContains(response, "<h1>My Learning</h1>", html=True)
        self.assertEqual(response.context["department_name"], "Front-End Development")
        self.assertEqual(response.context["level_name"], "Beginner")
        self.assertContains(response, "Shared resources")
        self.assertContains(response, "Departments")
        self.assertNotContains(response, "YOUR STUDY PATHWAY")
        self.assertNotContains(response, "Your competence journey")
        self.assertContains(response, 'class="modern-department-grid"')
        self.assertContains(response, 'class="library-toolbar modern-library-toolbar"')
        self.assertContains(response, "learning/signature_portal.css")
        self.assertIsNotNone(finders.find("learning/signature_portal.css"))
        self.assertContains(response, "Desktop workspace navigation")
        self.assertContains(response, "Mobile workspace navigation")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, "learning/roadmap.css")
        self.assertIsNotNone(finders.find("learning/roadmap.css"))
        self.assertIsNone(response.context["foundation_gate"])
        self.assertEqual(response.context["foundation_modules"], [])
        self.assertEqual(response.context["roadmap_published"], 0)
        self.assertEqual(response.context["roadmap_completed"], 0)
        self.assertIsNone(response.context["roadmap_resume"])
        self.assertNotContains(response, reverse("learning:foundation_v3_home"))
        self.assertIn("no-store", response["Cache-Control"])

    def test_group_counts_and_resume_are_scoped_to_eligible_published_resources(self):
        revision, items = load_catalog()
        html = next(item for item in items if item["available"] and "HTML Foundations" in item["title"])
        js = next(item for item in items if item["available"] and "JavaScript Foundations" in item["title"])
        for item in (html, js):
            LessonReview.objects.create(lesson_key=item["key"], revision=revision, status="published")
        PersonalLesson.objects.create(user=self.user, lesson_key=html["key"], revision=revision,
                                      progress="completed", bookmarked=True)
        PersonalLesson.objects.create(user=self.user, lesson_key=js["key"], revision=revision,
                                      progress="in_progress")
        response = self.client.get(self.url)
        self.assertEqual(response.context["roadmap_published"], 2)
        self.assertEqual(response.context["roadmap_completed"], 1)
        self.assertEqual(response.context["roadmap_resume"]["key"], js["key"])
        self.assertContains(response, 'aria-label="Bookmarked"')
        self.assertContains(response, "Published")
        response = self.client.get(self.url, {"q": "JavaScript Foundations"})
        self.assertEqual(response.context["roadmap_published"], 1)
        self.assertEqual(response.context["roadmap_completed"], 0)
        self.assertNotContains(response, "HTML Foundations")
        self.assertNotContains(response, reverse("learning:reviews"))

    def test_foundation_modules_expose_only_allowed_activity_links(self):
        from learning.foundation_v3 import VERSION, units
        from learning.models import FoundationUnitProgress, FoundationPracticeAttempt
        self.profile.study_path = "DS"
        self.profile.save(update_fields=["study_path"])
        response = self.client.get(self.url)
        self.assertContains(response, "Common Data Foundations")
        self.assertContains(response, "Practice mastery")
        self.assertContains(response, "Labs submitted")
        self.assertContains(response, "Phases passed")
        self.assertContains(response, "Final capstone")
        self.assertContains(response, 'class="portal-metrics"')
        self.assertContains(response, 'class="modern-course-progress"')
        self.assertContains(response, '<progress value="0" max="34" aria-label="Labs submitted"></progress>', html=True)
        self.assertContains(response, "Course contents")
        self.assertContains(response, reverse("learning:foundation_v3_home"))
        self.assertContains(response, "Complete foundations to unlock specialist learning.")
        self.assertNotContains(response, "Required for specialist access")
        modules = response.context["foundation_modules"]
        self.assertEqual(len(modules), 7)
        activities = [unit for module in modules for unit in module["units"]]
        self.assertEqual(len(activities), len(units()))
        self.assertTrue(activities[0]["current"])
        self.assertIsNotNone(activities[0]["url"])
        self.assertTrue(all(unit["url"] is None and unit["status"] == "Locked" for unit in activities[1:]))
        self.assertNotContains(response, reverse("learning:foundation_v3", args=[activities[1]["key"]]))
        key = activities[0]["key"]
        FoundationUnitProgress.objects.create(user=self.user, version=VERSION, unit=key,
                                              learned=True, demonstrated=True)
        FoundationPracticeAttempt.objects.create(user=self.user, version=VERSION, unit=key,
                                                  answers={}, correct=5, total=5)
        response = self.client.get(self.url)
        first = response.context["foundation_modules"][0]["units"][0]
        self.assertTrue(first["mastered"])
        self.assertEqual(first["status"], "In progress")
        self.assertEqual(response.context["foundation_gate"]["mastered"], 1)
        self.assertFalse(response.context["foundation_gate"]["passed"])

    def test_role_visibility_and_access_remain_enforced(self):
        self.assertNotContains(self.client.get(self.url), reverse("learning:reviews"))
        RoleGrant.objects.create(user=self.user, role="administrator")
        self.assertContains(self.client.get(self.url), reverse("learning:reviews"))
        self.profile.active_status = "suspended"
        self.profile.save(update_fields=["active_status"])
        self.assertEqual(self.client.get(self.url).status_code, 403)


class ImmersiveClassroomTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="immersive-learner")
        User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="DS")
        self.client.force_login(self.user)
        self.url = reverse("learning:foundation_v3", args=["lab-01"])
        from learning.foundation_v3 import VERSION, curriculum
        self.version = VERSION
        self.questions = curriculum()["labs"][0]["questions"]

    def post_stage(self, action, **answers):
        return self.client.post(self.url, {"version": self.version, "action": action, **answers})

    def test_academic_reader_and_actual_stage_locks(self):
        from django.contrib.staticfiles import finders
        response = self.client.get(self.url)
        self.assertContains(response, "Understanding the concept")
        self.assertContains(response, "What you will learn")
        self.assertContains(response, "Think of it like this")
        self.assertContains(response, "Common mistakes")
        self.assertContains(response, "Where you will use this")
        self.assertContains(response, "data-classroom-reading-progress")
        self.assertContains(response, "data-classroom-focus")
        self.assertContains(response, "images/bih-logo.svg")
        for asset in ("learning/classroom.css", "learning/classroom.js"):
            self.assertIsNotNone(finders.find(asset))
            self.assertContains(response, asset)
        self.assertNotContains(response, 'href="?stage=practice"')
        self.assertEqual(self.post_stage("demo").status_code, 403)

    def test_guided_demo_keeps_existing_executable_sandbox(self):
        self.assertEqual(self.post_stage("learn").status_code, 302)
        response = self.client.get(self.url, {"stage": "demo"})
        self.assertContains(response, "data-fv-trace")
        self.assertContains(response, "data-python-studio")
        self.assertContains(response, "data-python-output")
        self.assertContains(response, "Editable guided example")
        self.assertContains(response, "learning/python_studio.js")
        self.assertContains(response, "Start practice")

    def test_practice_keeps_native_fields_review_and_server_marking(self):
        import json
        from learning.models import FoundationPracticeAttempt
        self.post_stage("learn")
        self.post_stage("demo")
        response = self.client.get(self.url, {"stage": "practice"})
        self.assertContains(response, "data-practice-question", count=len(self.questions))
        self.assertContains(response, "data-practice-review-list")
        self.assertContains(response, "data-practice-next")
        self.assertContains(response, "data-practice-back")
        self.assertContains(response, "data-practice-submit")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        for question in self.questions:
            self.assertContains(response, 'name="%s"' % question["id"])
        self.assertEqual(self.post_stage("practice").status_code, 400)
        self.assertFalse(FoundationPracticeAttempt.objects.filter(user=self.user).exists())
        answers = {q["id"]: json.dumps(q["answer"]) if q["kind"] == "output" else q["answer"]
                   for q in self.questions}
        self.assertEqual(self.post_stage("practice", **answers).status_code, 302)
        attempt = FoundationPracticeAttempt.objects.get(user=self.user)
        self.assertEqual(attempt.correct, len(self.questions))
        self.assertEqual(attempt.total, len(self.questions))
        response = self.client.get(self.url, {"stage": "practice"})
        self.assertContains(response, "Review feedback")
        self.assertContains(response, "Recent attempts")
        self.assertContains(response, "Open laboratory")
        response = self.client.get(self.url, {"stage": "lab"})
        self.assertContains(response, "data-fv-draft")
        self.assertContains(response, "data-fv-reference")
        self.assertContains(response, "Save draft")

    def test_unsuccessful_practice_feedback_is_collapsed_after_questions(self):
        from learning.models import FoundationPracticeAttempt
        self.post_stage("learn")
        self.post_stage("demo")
        answers = {q["id"]: "not-a-valid-answer" for q in self.questions}
        self.assertEqual(self.post_stage("practice", **answers).status_code, 302)
        attempt = FoundationPracticeAttempt.objects.get(user=self.user)
        self.assertLess(attempt.correct, attempt.total)
        response = self.client.get(self.url, {"stage": "practice"})
        self.assertContains(response, '<details class="practice-feedback-panel" data-practice-feedback>')
        self.assertNotContains(response, '<details open class="practice-feedback-panel"')
        self.assertContains(response, "Review feedback")
        self.assertContains(response, "Review this question")
        self.assertContains(response, "data-practice-entry-status", count=len(self.questions))
        html = response.content.decode()
        self.assertLess(html.index("data-classroom-practice"), html.index("data-practice-feedback"))

    def test_mastery_display_preserves_completion_after_a_lower_retry(self):
        import json
        self.post_stage("learn")
        self.post_stage("demo")
        initial = self.client.get(self.url, {"stage": "practice"})
        self.assertNotContains(initial, "Want to go again!")
        self.assertNotContains(initial, "practice-mastered-badge")
        answers = {q["id"]: json.dumps(q["answer"]) if q["kind"] == "output" else q["answer"]
                   for q in self.questions}
        self.assertEqual(self.post_stage("practice", **answers).status_code, 302)
        mastered = self.client.get(self.url, {"stage": "practice"})
        self.assertContains(mastered, "Want to go again!")
        self.assertContains(mastered, "practice-mastered-badge")
        self.assertContains(mastered, "practice-score-perfect")
        self.assertContains(mastered, f"<strong>{len(self.questions)}/{len(self.questions)}</strong>", html=True)
        retry = {q["id"]: "not-a-valid-answer" for q in self.questions}
        self.assertEqual(self.post_stage("practice", **retry).status_code, 302)
        after_retry = self.client.get(self.url, {"stage": "practice"})
        self.assertContains(after_retry, "Want to go again!")
        self.assertContains(after_retry, "practice-mastered-badge")
        self.assertNotContains(after_retry, "practice-score-perfect")

    def test_practice_still_requires_csrf(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(self.url, {"version": self.version, "action": "learn"}).status_code, 403)


class AdaptiveLaboratoryWorkspaceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="adaptive-lab-learner")
        User_Registration_Table.objects.create(user=self.user, active_status="approved", study_path="DS")
        self.client.force_login(self.user)
        self.url = reverse("learning:foundation_v3", args=["lab-01"])
        from learning.foundation_v3 import VERSION, curriculum
        self.version = VERSION
        self.questions = curriculum()["labs"][0]["questions"]

    def post_action(self, action, **fields):
        return self.client.post(self.url, {"version": self.version, "action": action, **fields})

    def unlock(self):
        import json
        self.assertEqual(self.post_action("learn").status_code, 302)
        self.assertEqual(self.post_action("demo").status_code, 302)
        answers = {q["id"]: json.dumps(q["answer"]) if q["kind"] == "output" else q["answer"]
                   for q in self.questions}
        self.assertEqual(self.post_action("practice", **answers).status_code, 302)

    def test_lab_workspace_is_gated_and_uses_existing_runtime_and_form(self):
        from django.contrib.staticfiles import finders
        self.assertEqual(self.client.get(self.url, {"stage": "lab"}).status_code, 302)
        self.assertEqual(self.post_action("submit", attempt="1", answer="Premature").status_code, 403)
        self.unlock()
        response = self.client.get(self.url, {"stage": "lab"})
        for marker in ("data-laboratory", "data-lab-form", "data-lab-tabs",
                       "data-lab-lines", "data-lab-sizing", "data-fv-reference",
                       "data-fv-save-status", "data-lab-review", "data-lab-confirm",
                       "data-python-run", "data-python-test", "data-python-stop",
                       "data-python-output", "data-python-input-row", "data-python-package",
                       "Official assessment rubric", "GitHub evidence (optional)"):
            self.assertContains(response, marker)
        self.assertContains(response, 'name="answer"', count=1)
        self.assertContains(response, 'name="evidence_url"', count=1)
        self.assertContains(response, 'name="action" value="submit"', count=1)
        for asset in ("learning/laboratory.css", "learning/laboratory.js"):
            self.assertIsNotNone(finders.find(asset))
            self.assertContains(response, asset)
        self.assertNotContains(self.client.get(self.url, {"stage": "learn"}), "learning/laboratory.js")

    def test_saved_and_submitted_evidence_are_preserved_and_locked(self):
        from learning.models import LessonSubmission
        self.unlock()
        evidence = {"attempt": "1", "answer": "print('My own solution')",
                    "evidence_url": "https://github.com/example/project",
                    "practice_report": "Advisory browser report"}
        response = self.client.post(self.url, {"version": self.version, "action": "draft", **evidence},
                                    HTTP_X_FOUNDATION_AUTOSAVE="1")
        self.assertEqual(response.json(), {"saved": True})
        response = self.client.get(self.url, {"stage": "lab"})
        self.assertContains(response, "My own solution")
        self.assertContains(response, "Draft saved")
        self.assertContains(response, evidence["evidence_url"])
        self.assertEqual(self.post_action("submit", **evidence).status_code, 302)
        response = self.client.get(self.url, {"stage": "lab"})
        self.assertContains(response, "Submitted — locked for review.")
        self.assertContains(response, "My own solution")
        self.assertContains(response, "Advisory browser report")
        self.assertNotContains(response, "data-lab-form")
        self.assertNotContains(response, "data-python-run")
        self.assertEqual(self.post_action("draft", attempt="1", answer="Changed").status_code, 409)
        record = LessonSubmission.objects.get(user=self.user)
        self.assertEqual(record.answer, evidence["answer"])
        self.assertEqual(record.evidence_url, evidence["evidence_url"])
        self.assertEqual(record.practice_report, evidence["practice_report"])

    def test_tool_catalogue_distinguishes_available_and_manual_tools(self):
        url = reverse("learning:engineering_studio")
        response = self.client.get(url)
        self.assertContains(response, "Recommended tools")
        self.assertContains(response, "Browser tool")
        self.assertContains(response, "Manual only")
        self.assertContains(response, "learning/laboratory.css")
        response = self.client.get(url, {"language": "docker"})
        self.assertContains(response, "Native execution not provisioned")
        self.assertNotContains(response, "data-eng-run")
        response = self.client.get(url, {"language": "sql"})
        self.assertContains(response, "data-eng-run")
        response = self.client.get(reverse("learning:python_studio"))
        self.assertContains(response, "data-python-run")
        self.assertContains(response, "Independent browser-based Python workspace")


class IntegratedCompetenceDashboardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="competence-learner")
        self.profile = User_Registration_Table.objects.create(
            user=self.user, active_status="approved", study_path="FRT_DEV", level="BGR")
        self.other = User.objects.create_user(username="competence-other")
        User_Registration_Table.objects.create(user=self.other, active_status="approved", study_path="FRT_DEV")
        self.admin = User.objects.create_superuser(username="competence-assessor")
        self.client.force_login(self.user)
        self.url = reverse("learning:my_submissions")

    def record(self, title, status="submitted", owner=None, **kwargs):
        from learning.models import LessonSubmission
        fields = {"lesson_key": "historical-lesson", "revision": "historical-revision",
                  "activity_key": title.lower().replace(" ", "-"), "activity_title": title,
                  "lesson_title": "Historical lesson", "answer": "Private solution " + title,
                  "status": status}
        fields.update(kwargs)
        return LessonSubmission.objects.create(user=owner or self.user, **fields)

    def grade(self, record, practical, defence, documentation):
        from learning.models import SubmissionGrade
        return SubmissionGrade.objects.create(submission=record, grader=self.admin, practical=practical,
                                              defence=defence, documentation=documentation, feedback="Assessor feedback")

    def test_averages_use_latest_grade_per_submitted_attempt_including_zero(self):
        first = self.record("First assessment")
        self.grade(first, 10, 10, 5)
        latest = self.grade(first, 48, 22, 8)
        zero = self.record("Zero assessment")
        self.grade(zero, 0, 0, 0)
        self.record("Pending assessment")
        draft = self.record("Unfinished draft", status="draft")
        self.grade(draft, 60, 30, 10)  # defensive: grades on drafts must not count
        other = self.record("Other learner secret", owner=self.other)
        self.grade(other, 60, 30, 10)
        response = self.client.get(self.url)
        self.assertEqual(response.context["average"], 39.0)
        self.assertEqual(response.context["counts"], {"draft": 1, "pending": 1, "assessed": 2})
        self.assertEqual([g.total for g in response.context["trend"]], [78, 0])
        self.assertNotContains(response, "Other learner secret")
        self.assertContains(response, "Official results")
        self.assertContains(response, "Mobile workspace navigation")
        self.assertContains(response, "Desktop workspace navigation")
        self.assertContains(response, "learning/competence.css")
        self.assertIn("no-store", response["Cache-Control"])
        result = self.client.get(reverse("learning:grade_results", args=[first.pk]))
        self.assertEqual(result.context["latest"].pk, latest.pk)
        self.assertContains(result, "78/100")
        self.assertContains(result, "25/100")
        self.assertContains(result, "Assessor feedback")
        self.assertEqual(self.client.get(reverse("learning:grade_results", args=[other.pk])).status_code, 404)

    def test_compact_results_preserve_details_and_navigation(self):
        record = self.record("Compact assessment")
        self.grade(record, 40, 20, 5)
        overview = self.client.get(self.url)
        self.assertContains(overview, "<h1>My results</h1>", html=True)
        self.assertContains(overview, "cp-shell cp-compact")
        self.assertContains(overview, "<summary>About these results</summary>", html=True)
        self.assertContains(overview, "Not a course pass.")
        self.assertContains(overview, "65.0%")
        self.assertNotContains(overview, "Private solution Compact assessment")
        skills = self.client.get(self.url, {"view": "skills"})
        self.assertContains(skills, "<summary>Assessor feedback</summary>", html=True)
        self.assertContains(skills, "65/100")
        self.assertContains(skills, "Full assessment")
        evidence = self.client.get(self.url, {"view": "evidence"})
        self.assertContains(evidence, "Private solution Compact assessment")
        self.assertContains(evidence, "Historical source version")
        self.assertContains(evidence, "Search submissions")

    def test_filters_search_and_private_evidence(self):
        self.record("Draft task", status="draft", answer="<script>private content</script>",
                    evidence_url="https://github.com/example/repo")
        pending = self.record("Pending task")
        assessed = self.record("Graded task")
        self.grade(assessed, 40, 20, 5)
        self.record("Other task", owner=self.other, status="draft")
        for key, title in (("draft", "Draft task"), ("pending", "Pending task"), ("assessed", "Graded task")):
            response = self.client.get(self.url, {"view": "evidence", "status": key})
            self.assertEqual([r.activity_title for r in response.context["records"]], [title])
            self.assertContains(response, title)
            self.assertNotContains(response, "Other task")
        response = self.client.get(self.url, {"view": "evidence", "q": "draft"})
        self.assertContains(response, "&lt;script&gt;private content&lt;/script&gt;")
        self.assertContains(response, "https://github.com/example/repo")
        self.assertContains(response, "Historical source version")
        self.assertIsNone(response.context["records"][0].resume_url)
        self.assertEqual(self.client.get(reverse("learning:grade_results", args=[pending.pk])).status_code, 200)
        self.client.force_login(self.admin)
        inbox = self.client.get(reverse("learning:submission_inbox"))
        self.assertNotContains(inbox, "private content")
        self.assertNotContains(inbox, "Draft task")

    def test_empty_states_and_real_foundation_milestones(self):
        response = self.client.get(self.url)
        self.assertIsNone(response.context["average"])
        self.assertContains(response, "No official assessment yet")
        self.assertEqual(response.context["milestones"], [])
        self.assertContains(self.client.get(self.url, {"view": "skills"}), "No assessed evidence yet")
        self.profile.study_path = "DS"
        self.profile.save(update_fields=["study_path"])
        response = self.client.get(self.url, {"view": "journey"})
        self.assertContains(response, "Common Data Foundations")
        self.assertEqual(len(response.context["milestones"]), 7)
        self.assertEqual(response.context["milestones"][0]["state"], "Available")
        self.assertIsNotNone(response.context["milestones"][0]["url"])
        self.assertTrue(all(row["state"] == "Locked" and row["url"] is None
                            for row in response.context["milestones"][1:]))
        self.assertFalse(response.context["foundation_gate"]["passed"])
        self.assertIsNone(response.context["average"])
        self.profile.active_status = "suspended"
        self.profile.save(update_fields=["active_status"])
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_evidence_pagination_and_rubric_observations(self):
        from learning.competence import rubric_dimensions
        for index in range(21):
            self.record("Evidence %02d" % index, status="draft")
        response = self.client.get(self.url, {"view": "evidence", "status": "draft"})
        self.assertEqual(response.context["result_count"], 21)
        self.assertEqual(len(response.context["records"]), 20)
        self.assertIn("page=2", response.context["next_url"])
        response = self.client.get(self.url, {"view": "evidence", "status": "draft", "page": 2})
        self.assertEqual(len(response.context["records"]), 1)
        record = self.record("Rubric result")
        grade = self.grade(record, 48, 15, 8)
        rows = rubric_dimensions(grade)
        self.assertEqual([row["percent"] for row in rows], [80, 50, 80])
        self.assertEqual(rows[1]["observation"], "Review priority")
        self.assertEqual(rows[0]["observation"], "Highest relative score")
        self.assertContains(self.client.get(self.url, {"view": "skills"}), "Review priority")


class SuperadminLearningAccessTests(TestCase):
    def setUp(self):
        self.admin=User.objects.create_superuser(username="all-course-superadmin")
        self.learner=User.objects.create_user(username="restricted-course-learner",is_staff=True)
        User_Registration_Table.objects.create(user=self.learner,active_status="approved",study_path="DS")
        self.revision, items=load_catalog()
        self.data=next(i for i in items if i["available"] and i["path"].startswith("DATA SCIENCE/Data Scientist/"))
        self.web=next(i for i in items if i["available"] and "HTML Foundations" in i["title"])
        for item in (self.data,self.web):
            LessonReview.objects.create(lesson_key=item["key"],revision=self.revision,status="published",quality_checked=True)
        self.client.force_login(self.admin)

    @patch("learning.centre.lesson_markdown",return_value=SAMPLE)
    def test_superadmin_can_open_all_departments_without_profile(self, source):
        from learning.prerequisites import foundation_status
        response=self.client.get(reverse("learning:content_list"))
        self.assertEqual(response.context["department_name"],"All departments")
        self.assertIn("All levels",response.context["level_name"])
        self.assertContains(response,"My Learning")
        self.assertNotContains(response,"Superadmin access · no prerequisites")
        self.assertContains(response,self.web["title"])
        self.assertContains(response,self.data["title"])
        for item in (self.data,self.web):
            self.assertEqual(self.client.get(reverse("learning:lesson",args=[item["key"]])).status_code,200)
        status=foundation_status(self.admin,None)
        self.assertTrue(status["bypass"])
        self.assertFalse(status["passed"])
        self.assertEqual(status["labs_done"],0)

    def test_all_foundation_stages_and_capstone_open_without_false_credit(self):
        from learning.foundation_v3 import VERSION,snapshot
        from learning.models import FoundationPracticeAttempt,LessonSubmission
        for key in ("lab-34","phase-6","capstone"):
            url=reverse("learning:foundation_v3",args=[key])
            self.assertEqual(self.client.get(url,{"stage":"lab"}).status_code,200)
        url=reverse("learning:foundation_v3",args=["lab-34"])
        for stage in ("learn","demo","practice","lab","results"):
            self.assertEqual(self.client.get(url,{"stage":stage}).status_code,200)
        self.assertFalse(FoundationPracticeAttempt.objects.filter(user=self.admin).exists())
        self.assertFalse(LessonSubmission.objects.filter(user=self.admin).exists())
        self.assertTrue(all(r["unlocked"] and r["lab_open"] for r in snapshot(self.admin)))
        self.assertFalse(any(r["complete"] or r["mastered"] for r in snapshot(self.admin)))
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"draft","attempt":"1","answer":"Test draft"}).status_code,302)

    def test_other_users_cannot_bypass_prerequisites_or_department_scope(self):
        from learning.foundation_v3 import VERSION
        self.client.force_login(self.learner)
        self.assertEqual(self.client.get(reverse("learning:lesson",args=[self.data["key"]])).status_code,403)
        self.assertEqual(self.client.get(reverse("learning:lesson",args=[self.web["key"]])).status_code,404)
        url=reverse("learning:foundation_v3",args=["lab-34"])
        self.assertEqual(self.client.get(url,{"stage":"lab"}).status_code,403)
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"submit","attempt":"1","answer":"bypass"}).status_code,403)
        self.assertNotContains(self.client.get(reverse("learning:content_list")),"All levels")
        self.admin.is_active=False
        self.admin.save(update_fields=["is_active"])
        self.client.force_login(self.admin)
        self.assertNotEqual(self.client.get(url).status_code,200)


class MasteryExperienceTests(TestCase):
    def setUp(self):
        self.user=User.objects.create_user(username="mastery-learner")
        User_Registration_Table.objects.create(user=self.user,active_status="approved",study_path="DS")
        self.client.force_login(self.user)
        self.url=reverse("learning:mastery_study",args=["lab-01"])
        from .mastery import VERSION
        self.version=VERSION
        from .models import MasteryContentReview
        MasteryContentReview.objects.create(version=VERSION,unit="lab-01",approved=True,notes="Test fixture only")

    def post_action(self, action, **fields):
        return self.client.post(self.url, {"action":action,"version":self.version,**fields})

    def test_all_topics_have_pinned_content_and_varied_questions(self):
        import ast
        from .foundation_v3 import units, THRESHOLD, PASS_MARK
        from .mastery import content, supplement, bank, public_question, decode_choice
        labs=[u for u in units() if u["kind"]=="lab"]
        self.assertEqual(set(content()),{u["id"] for u in labs})
        self.assertEqual(sum(len(u["questions"]) for u in labs),188)
        self.assertEqual((THRESHOLD,PASS_MARK),(80,65))
        self.assertEqual(len({supplement(u)["objective"] for u in labs}),34)
        total=0
        for unit in labs:
            note=supplement(unit)
            for key in ("prerequisite","explanation","scenario","challenge"):
                self.assertTrue(note[key],unit["key"])
            self.assertEqual(len(note["examples"]),2)
            for example in note["examples"]:
                ast.parse(example["code"])
                self.assertTrue(example["output"])
            questions=bank(unit)
            total+=len(questions)
            self.assertEqual(len(questions),len({q["id"] for q in questions}))
            self.assertEqual({q["level"] for q in questions},{"beginner","intermediate","advanced"})
            for q in questions:
                public=public_question(q)
                self.assertNotIn("answer",public)
                self.assertNotIn("explanation",public)
                if q["kind"]=="choice":
                    self.assertIn(q["answer"],q["choices"])
                    for option in public["options"]:
                        self.assertIn(decode_choice(q,option["value"]),q["choices"])
        self.assertGreaterEqual(total,300)

    def test_study_saves_without_changing_assessment_or_progress(self):
        from .models import MasteryStudyRecord, FoundationUnitProgress, FoundationPracticeAttempt, LessonSubmission
        from .foundation_v3 import snapshot
        self.assertContains(self.client.get(self.url),"Optional formative practice")
        response=self.post_action("answer",question="predict-1",answer="10")
        self.assertEqual(response.status_code,302)
        self.assertContains(self.client.get(response.url),"Correct")
        record=MasteryStudyRecord.objects.get(user=self.user,version=self.version)
        self.assertTrue(record.responses["predict-1"]["correct"])
        self.assertEqual(self.post_action("position",question="term-2").status_code,302)
        self.assertContains(self.client.get(self.url),'value="term-2"')
        self.assertEqual(self.post_action("code",challenge_code="print(2)").status_code,302)
        self.assertEqual(self.post_action("notes",reflection="Private note",feedback="More examples").status_code,302)
        record.refresh_from_db()
        self.assertEqual(record.challenge_code,"print(2)")
        self.assertEqual(record.reflection,"Private note")
        self.assertEqual(record.feedback,"More examples")
        self.assertFalse(FoundationUnitProgress.objects.filter(user=self.user).exists())
        self.assertFalse(FoundationPracticeAttempt.objects.filter(user=self.user).exists())
        self.assertFalse(LessonSubmission.objects.filter(user=self.user).exists())
        self.assertFalse(snapshot(self.user)[0]["lab_open"])
        self.assertEqual(self.client.get(reverse("learning:mastery_study",args=["lab-02"])).status_code,403)

    def test_invalid_requests_and_non_data_learner(self):
        from .models import MasteryStudyRecord
        self.assertEqual(self.post_action("answer",question="invented",answer="10").status_code,400)
        self.assertEqual(self.post_action("answer",question="term-1",answer="invented").status_code,400)
        self.assertEqual(self.client.post(self.url,{"action":"position","version":"obsolete","question":"term-1"}).status_code,400)
        self.assertFalse(MasteryStudyRecord.objects.filter(user=self.user).exists())
        other=User.objects.create_user(username="mastery-frontend")
        User_Registration_Table.objects.create(user=other,active_status="approved",study_path="FRT_DEV")
        self.client.force_login(other)
        self.assertEqual(self.client.get(self.url).status_code,403)

    def test_spaced_review_is_bounded_and_targeted(self):
        from datetime import timedelta
        from types import SimpleNamespace
        from django.utils import timezone
        from .mastery import apply_response, select_question, bank, due
        from .foundation_v3 import units
        questions=bank(units()[0])
        question=next(q for q in questions if q["id"]=="predict-1")
        record=SimpleNamespace(responses={},last_question="")
        now=timezone.now()
        self.assertTrue(apply_response(record,question,"10",now))
        self.assertFalse(due(record,now))
        self.assertTrue(due(record,now+timedelta(days=1)))
        self.assertFalse(apply_response(record,question,"wrong",now))
        self.assertFalse(due(record,now))
        self.assertTrue(due(record,now+timedelta(minutes=10)))
        self.assertEqual(select_question(questions,record,"intermediate","predict-1")["id"],"predict-1")

    def test_study_records_are_private_and_review_authorized(self):
        from .models import MasteryStudyRecord, MasteryContentReview
        self.post_action("notes",reflection="PRIVATE-REFLECTION",feedback="SHARED-FEEDBACK")
        other=User.objects.create_user(username="other-mastery")
        User_Registration_Table.objects.create(user=other,active_status="approved",study_path="DE")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(self.url),"PRIVATE-REFLECTION")
        self.assertNotContains(self.client.get(self.url),"SHARED-FEEDBACK")
        review_url=reverse("learning:mastery_review")
        self.assertEqual(self.client.get(review_url).status_code,403)
        admin=User.objects.create_user(username="mastery-admin",is_superuser=True,is_staff=True)
        self.client.force_login(admin)
        review=self.client.get(review_url,{"unit":"lab-01"})
        self.assertContains(review,"SHARED-FEEDBACK")
        self.assertNotContains(review,"PRIVATE-REFLECTION")
        base={"version":self.version,"unit":"lab-01","approved":"yes","notes":"Checked examples"}
        self.assertEqual(self.client.post(review_url,{**base,"video_id":"invalid","video_start":"1","video_end":"5"}).status_code,400)
        self.assertEqual(self.client.post(review_url,{**base,"video_id":"wUSDVGivd-8","video_start":"20","video_end":"10"}).status_code,400)
        self.assertEqual(self.client.post(review_url,{**base,"video_id":"wUSDVGivd-8","video_start":"10","video_end":"20"}).status_code,302)
        self.assertTrue(MasteryContentReview.objects.get(unit="lab-01",version=self.version).approved)
        self.client.force_login(self.user)
        lesson=self.client.get(reverse("learning:foundation_v3",args=["lab-01"]))
        self.assertContains(lesson,'data-video-start="10" data-video-end="20"')
        self.assertContains(lesson,"Instructor-reviewed segment")
        self.assertTrue(MasteryStudyRecord.objects.filter(user=self.user).exists())

    def test_existing_teaching_and_demo_integration(self):
        from .foundation_v3 import VERSION
        url=reverse("learning:foundation_v3",args=["lab-01"])
        self.assertContains(self.client.get(url),"Additional worked examples")
        self.assertContains(self.client.get(url),"Optional study and revision")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"learn"}).status_code,302)
        self.assertContains(self.client.get(url,{"stage":"demo"}),"data-mastery-demo")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"demo"}).status_code,302)
        self.assertContains(self.client.get(url,{"stage":"practice"}),"Extra practice and revision")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"submit","attempt":"1","answer":"bypass"}).status_code,403)


    def test_delayed_recall_cannot_be_accelerated_by_early_correct_answers(self):
        from datetime import timedelta
        from types import SimpleNamespace
        from django.utils import timezone
        from .mastery import apply_response, bank
        from .foundation_v3 import units
        question=next(q for q in bank(units()[0]) if q["id"]=="predict-1")
        record=SimpleNamespace(responses={},last_question="")
        now=timezone.now()
        apply_response(record,question,"10",now)
        first=record.responses["predict-1"].copy()
        for i in range(1,20):
            apply_response(record,question,"10",now+timedelta(minutes=i))
        last=record.responses["predict-1"]
        self.assertEqual(last["streak"],1)
        self.assertEqual(last["due"],first["due"])
        self.assertFalse(last["delayed"])
        apply_response(record,question,"10",now+timedelta(days=1))
        last=record.responses["predict-1"]
        self.assertEqual(last["streak"],2)
        self.assertTrue(last["delayed"])
        self.assertEqual(last["due"],(now+timedelta(days=4)).isoformat())
        apply_response(record,question,"wrong",now+timedelta(days=1,minutes=1))
        apply_response(record,question,"10",now+timedelta(days=1,minutes=2))
        self.assertEqual(record.responses["predict-1"]["streak"],0)

    def test_equivalent_literals_and_nonexecuting_repairs(self):
        from .mastery import check, bank
        from .foundation_v3 import units
        for expected,answer in [("[2, 3]","[2,3]"),("{'a':1,'b':2}",'{"b":2,"a":1}'),("5.0","5"),("(1,2)","(1, 2)")]:
            self.assertTrue(check({"kind":"text","answer":expected},answer))
        self.assertFalse(check({"kind":"text","answer":"True"},"1"))
        self.assertFalse(check({"kind":"text","answer":"[1,2]"},"(1,2)"))
        self.assertFalse(check({"kind":"text","answer":"5"},"__import__('os').system('echo bad')"))
        q=next(q for q in bank(units()[0]) if q["id"]=="debug")
        self.assertEqual(q["kind"],"repair")
        self.assertTrue(check(q,'print(int("8") + 2) # repaired'))
        self.assertFalse(check(q,q["code"]))
        self.assertFalse(check(q,q["answer"]+"\nprint(123)"))

    def test_shuffled_order_is_bound_to_user_and_unit(self):
        from .mastery import public_question, decode_order, bank, check
        from .foundation_v3 import units
        unit=next(u for u in units() if u["key"]=="lab-04")
        question=next(q for q in bank(unit) if q["kind"]=="order")
        original=[line for _,line in question["lines"]]
        layouts=set()
        for _ in range(40):
            public=public_question(question,user_id=self.user.pk,unit=unit["key"])
            presented=[line for _,line in public["lines"]]
            layouts.add(tuple(presented))
            self.assertNotEqual(presented,original)
            self.assertNotEqual(presented,list(reversed(original)))
            answer=",".join(str(presented.index(line)+1) for line in original)
            normalized=decode_order(question,answer,public["layout"],self.user.pk,unit["key"])
            self.assertTrue(check(question,normalized))
            self.assertIsNone(decode_order(question,answer,public["layout"],self.user.pk+1,unit["key"]))
            self.assertIsNone(decode_order(question,answer,public["layout"],self.user.pk,"lab-03"))
            self.assertIsNone(decode_order(question,"1,1",public["layout"],self.user.pk,unit["key"]))
            self.assertIsNone(decode_order(question,answer,public["layout"]+"x",self.user.pk,unit["key"]))
        self.assertGreater(len(layouts),1)

    def test_history_is_append_only_and_old_versions_are_readable(self):
        from .models import MasteryStudyRecord, MasteryStudyAttempt
        self.post_action("answer",question="predict-1",answer="10")
        self.post_action("answer",question="predict-1",answer="wrong")
        self.assertEqual(MasteryStudyAttempt.objects.filter(record__user=self.user).count(),2)
        self.assertEqual(list(MasteryStudyAttempt.objects.filter(record__user=self.user).values_list("correct",flat=True)),[False,True])
        old=MasteryStudyRecord.objects.create(user=self.user,version="legacy-test-version",unit="lab-01",
            reflection="OLD PRIVATE REFLECTION",responses={"q":{"correct":True,"answer":"old answer"}})
        history=reverse("learning:mastery_history",args=["lab-01"])
        self.assertContains(self.client.get(history),"OLD PRIVATE REFLECTION")
        self.assertContains(self.client.get(history,{"version":old.version}),"Archived version")
        self.assertContains(self.client.get(self.url),"Concept-level learning gaps")
        other=User.objects.create_user(username="history-other")
        User_Registration_Table.objects.create(user=other,active_status="approved",study_path="DE")
        self.client.force_login(other)
        self.assertNotContains(self.client.get(history),"OLD PRIVATE REFLECTION")
        self.assertEqual(self.client.get(history,{"version":old.version}).status_code,404)

    def test_unapproved_supplement_is_withheld_without_blocking_original_course(self):
        from .models import MasteryContentReview, MasteryStudyRecord
        from .foundation_v3 import VERSION
        MasteryContentReview.objects.filter(version=self.version,unit="lab-01").update(approved=False)
        self.assertContains(self.client.get(self.url),"Supplement awaiting instructor review",status_code=403)
        self.assertEqual(self.post_action("answer",question="predict-1",answer="10").status_code,403)
        self.assertFalse(MasteryStudyRecord.objects.filter(user=self.user).exists())
        url=reverse("learning:foundation_v3",args=["lab-01"])
        page=self.client.get(url)
        self.assertContains(page,"Understanding the concept")
        self.assertNotContains(page,"Additional worked examples")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"learn"}).status_code,302)
        demo=self.client.get(url,{"stage":"demo"})
        self.assertContains(demo,"Editable guided example")
        self.assertNotContains(demo,"data-python-trace")
        self.assertEqual(self.client.post(url,{"version":VERSION,"action":"demo"}).status_code,302)
        self.assertContains(self.client.get(url,{"stage":"practice"}),"80%")
        self.assertEqual(self.client.get(reverse("learning:mastery_history",args=["lab-01"])).status_code,200)

    def test_multiple_video_segments_and_real_trace_controls(self):
        from .models import MasteryContentReview
        from .foundation_v3 import VERSION
        admin=User.objects.create_user(username="multi-video-admin",is_superuser=True,is_staff=True)
        self.client.force_login(admin)
        url=reverse("learning:mastery_review")
        base={"version":self.version,"unit":"lab-01","approved":"yes","notes":"Test segments only",
            "video_id":["wUSDVGivd-8","wUSDVGivd-8","b093aqAZiPU"],"video_start":["0","20","5"],"video_end":["10","30","15"]}
        self.assertEqual(self.client.post(url,base).status_code,302)
        review=MasteryContentReview.objects.get(version=self.version,unit="lab-01")
        self.assertEqual(len(review.video_segments["wUSDVGivd-8"]),2)
        self.assertEqual(self.client.post(url,{**base,"video_start":["0","5","5"]}).status_code,400)
        self.client.force_login(self.user)
        lesson=reverse("learning:foundation_v3",args=["lab-01"])
        page=self.client.get(lesson)
        self.assertContains(page,'data-video-start="0" data-video-end="10"')
        self.assertContains(page,'data-video-start="20" data-video-end="30"')
        self.assertContains(page,'data-video-start="5" data-video-end="15"')
        self.client.post(lesson,{"version":VERSION,"action":"learn"})
        page=self.client.get(lesson,{"stage":"demo"})
        self.assertContains(page,"data-python-trace")
        self.assertContains(page,"mastery_trace.js")
        self.assertIn("script-src 'self';",page["Content-Security-Policy"])


    @patch("learning.mastery.schema_ready",return_value=False)
    def test_pre_migration_fallback_preserves_existing_course(self, readiness):
        url=reverse("learning:foundation_v3",args=["lab-01"])
        self.assertNotContains(self.client.get(url),"Additional worked examples")
        self.assertEqual(self.client.get(self.url).status_code,503)
        self.assertEqual(self.post_action("answer",question="predict-1",answer="10").status_code,503)
        self.assertEqual(self.client.get(reverse("learning:mastery_history",args=["lab-01"])).status_code,503)
        admin=User.objects.create_user(username="schema-preflight-admin",is_staff=True,is_superuser=True)
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse("learning:mastery_review")).status_code,503)

    def test_superadmin_study_respects_content_approval_not_prerequisites(self):
        from .models import MasteryContentReview
        admin=User.objects.create_user(username="mastery-superadmin",is_staff=True,is_superuser=True)
        self.client.force_login(admin)
        self.assertEqual(self.client.get(self.url).status_code,200)
        late=reverse("learning:mastery_study",args=["lab-34"])
        self.assertEqual(self.client.get(late).status_code,403)
        MasteryContentReview.objects.create(version=self.version,unit="lab-34",approved=True,notes="Test fixture")
        self.assertEqual(self.client.get(late).status_code,200)


class OfficialDepartmentLibraryTests(TestCase):
    def setUp(self):
        self.url = reverse("learning:content_list")
        self.admin = User.objects.create_superuser(username="department-grid-admin")
        self.client.force_login(self.admin)

    def test_admin_sees_exactly_nine_official_departments(self):
        from .catalog import DEPARTMENTS, PATHS
        response = self.client.get(self.url)
        cards = response.context["department_cards"]
        self.assertEqual(len(cards), 9)
        self.assertEqual({card["code"]: card["label"] for card in cards}, DEPARTMENTS)
        self.assertContains(response, 'class="library-group roadmap-resource-group official-department"', count=9)
        self.assertFalse(response.context["unassigned_sections"])
        visible = {item["key"] for group in response.context["groups"] for item in group["items"]}
        nested = {item["key"] for card in cards for section in card["sections"] for item in section["items"]}
        self.assertEqual(visible, nested)
        for card in cards:
            for section in card["sections"]:
                self.assertTrue(all(item["path"].startswith(PATHS[card["code"]]) for item in section["items"]))
        by_code = {card["code"]: card for card in cards}
        self.assertEqual(by_code["FS_DEV"]["resource_count"],
                         by_code["FRT_DEV"]["resource_count"] + by_code["BCK_DEV"]["resource_count"])

    def test_search_and_shared_scope_do_not_create_false_departments(self):
        response = self.client.get(self.url, {"q": "HTML Foundations"})
        self.assertEqual({card["code"] for card in response.context["department_cards"]},
                         {"FRT_DEV", "FS_DEV"})
        self.assertNotContains(response, 'data-department="CYBER"')
        response = self.client.get(self.url, {"scope": "shared"})
        self.assertEqual(response.context["department_cards"], [])
        self.assertNotContains(response, 'data-department=')

    def test_participant_only_sees_assigned_department(self):
        user = User.objects.create_user(username="department-grid-participant")
        User_Registration_Table.objects.create(user=user, active_status="approved", study_path="FRT_DEV")
        self.client.force_login(user)
        response = self.client.get(self.url)
        self.assertEqual([card["code"] for card in response.context["department_cards"]], ["FRT_DEV"])
        self.assertNotContains(response, 'data-department="BCK_DEV"')
        self.assertNotContains(response, 'data-department="FS_DEV"')
        self.assertNotContains(response, reverse("learning:reviews"))


class FoundationNavigationReadabilityTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(username="foundation-navigation-admin")
        self.client.force_login(self.admin)

    @patch("learning.foundation_expanded.enabled", return_value=True)
    @patch("learning.foundation_expanded.published_lessons")
    def test_module_zero_links_appear_in_both_course_menus(self, published, enabled):
        from .foundation_expanded import UNIT_LESSONS
        from .public_learning import catalogue
        ids = {key for key in UNIT_LESSONS["lab-01"] if key.startswith("v4-00-")}
        published.return_value = [row for row in catalogue()["lessons"] if row["id"] in ids]
        self.assertEqual(len(published.return_value), 3)
        for url in (reverse("learning:content_list"),
                    reverse("learning:foundation_v3", args=["lab-01"])+"?stage=learn"):
            response = self.client.get(url)
            self.assertContains(response, "Module 00 — Introduction to Data")
            for row in published.return_value:
                self.assertContains(response, reverse("learning:foundation_topic", args=[row["id"]]))
        self.assertEqual(len(self.client.get(reverse("learning:content_list")).context["foundation_modules"]), 7)

    def test_capstone_preserves_task_and_rubric_in_readable_layout(self):
        from .foundation_v3 import curriculum, PASS_MARK
        response = self.client.get(reverse("learning:foundation_v3", args=["capstone"]), {"stage":"lab"})
        self.assertContains(response, "capstone-assessment")
        self.assertContains(response, "capstone-requirements")
        self.assertEqual(" ".join(response.context["capstone_task_sections"]), curriculum()["capstone"]["task"])
        self.assertContains(response, "Your investigation and findings")
        self.assertContains(response, "Official assessment rubric")
        self.assertContains(response, "Pass mark: "+str(PASS_MARK)+"%")
        self.assertContains(response, 'name="answer"')
        self.assertContains(response, 'name="evidence_url"')
        self.assertContains(response, 'name="action" value="submit"')
