from django.conf import settings
from django.db import models


class LessonReview(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        PUBLISHED = "published", "Published in learning centre"
        LINK_ONLY = "link_only", "Original source link only"
        BLOCKED = "blocked", "Withheld"

    lesson_key = models.CharField(max_length=64)
    revision = models.CharField(max_length=40)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    rights_basis = models.TextField(blank=True, max_length=2000)
    quality_checked = models.BooleanField(default=False)
    allow_video = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="lesson_reviews")
    reviewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["lesson_key", "revision"], name="unique_lesson_review_version")]


class PersonalLesson(models.Model):
    class Progress(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Self-reported complete"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="personal_lessons")
    lesson_key = models.CharField(max_length=64)
    revision = models.CharField(max_length=40)
    bookmarked = models.BooleanField(default=False)
    notes = models.TextField(blank=True, max_length=4000)
    progress = models.CharField(max_length=16, choices=Progress.choices, default=Progress.NOT_STARTED)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "lesson_key", "revision"], name="unique_personal_lesson_version")]


class LessonChecklist(models.Model):
    """One checked item; absence means unchecked. Never a competence score."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lesson_checks")
    lesson_key = models.CharField(max_length=64)
    revision = models.CharField(max_length=40)
    activity_key = models.CharField(max_length=64)
    checked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "lesson_key", "revision", "activity_key"], name="unique_lesson_check")]


class LessonSubmission(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted — awaiting review"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lesson_submissions")
    lesson_key = models.CharField(max_length=64)
    revision = models.CharField(max_length=40)
    activity_key = models.CharField(max_length=64)
    activity_title = models.CharField(max_length=200)
    lesson_title = models.CharField(max_length=200)
    answer = models.TextField(blank=True, max_length=16000)
    evidence_url = models.URLField(blank=True, max_length=500)
    python_exercise = models.ForeignKey("PythonExercise", null=True, blank=True, on_delete=models.PROTECT, related_name="submissions")
    practice_report = models.TextField(blank=True, max_length=4000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    submitted_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "lesson_key", "revision", "activity_key"], name="unique_lesson_submission")]
        indexes = [models.Index(fields=["status", "-submitted_at"], name="lesson_submitted_queue_idx")]


class PythonExercise(models.Model):
    language = models.CharField(max_length=20, default="python")
    lesson_key = models.CharField(max_length=64)
    revision = models.CharField(max_length=40)
    activity_key = models.CharField(max_length=64)
    starter = models.TextField(blank=True, max_length=16000)
    public_tests = models.JSONField(default=list)
    assessor_tests = models.JSONField(default=list)
    rubric = models.TextField(max_length=4000)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["lesson_key", "revision", "activity_key", "-id"], name="python_exercise_lookup")]


class SubmissionGrade(models.Model):
    submission = models.ForeignKey(LessonSubmission, on_delete=models.CASCADE, related_name="grades")
    exercise = models.ForeignKey(PythonExercise, null=True, blank=True, on_delete=models.PROTECT)
    grader = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    practical = models.PositiveSmallIntegerField()
    defence = models.PositiveSmallIntegerField()
    documentation = models.PositiveSmallIntegerField()
    feedback = models.TextField(max_length=4000)
    test_evidence = models.TextField(blank=True, max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def total(self):
        return self.practical + self.defence + self.documentation

    class Meta:
        ordering = ["-id"]
        constraints = [models.CheckConstraint(condition=models.Q(practical__lte=60, defence__lte=30, documentation__lte=10), name="valid_submission_grade")]


class FoundationUnitProgress(models.Model):
    """V3 learning events; no automatic competence marks."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    version = models.CharField(max_length=40)
    unit = models.CharField(max_length=16)
    learned = models.BooleanField(default=False)
    demonstrated = models.BooleanField(default=False)
    last_stage = models.CharField(max_length=16, default="learn")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user","version","unit"], name="unique_foundation_v3_unit")]


class FoundationPracticeAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    version = models.CharField(max_length=40)
    unit = models.CharField(max_length=16)
    answers = models.JSONField(default=dict)
    correct = models.PositiveSmallIntegerField()
    total = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["user","version","unit","-id"], name="foundation_v3_attempt_idx")]


class MasteryStudyRecord(models.Model):
    """Optional formative study. Never used for official grades or progression."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    version = models.CharField(max_length=40)
    unit = models.CharField(max_length=16)
    responses = models.JSONField(default=dict)
    last_question = models.CharField(max_length=40, blank=True)
    challenge_code = models.TextField(blank=True, max_length=16000)
    reflection = models.TextField(blank=True, max_length=2000)
    feedback = models.TextField(blank=True, max_length=1000)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "version", "unit"], name="unique_mastery_study_unit")]


class MasteryContentReview(models.Model):
    """Human quality review of a pinned supplement, separate from assessment."""
    version = models.CharField(max_length=40)
    unit = models.CharField(max_length=16)
    approved = models.BooleanField(default=False)
    video_segments = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True, max_length=2000)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    reviewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["version", "unit"], name="unique_mastery_content_review")]


class MasteryStudyAttempt(models.Model):
    """Append-only formative event, including the original question and feedback."""
    record = models.ForeignKey(MasteryStudyRecord, on_delete=models.CASCADE, related_name="attempt_history")
    question = models.CharField(max_length=40)
    concept = models.CharField(max_length=100)
    prompt = models.TextField()
    expected = models.TextField()
    answer = models.TextField(max_length=1500)
    explanation = models.TextField()
    correct = models.BooleanField()
    delayed = models.BooleanField(default=False)
    next_due = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["record", "-id"], name="mastery_history_record_idx")]


class GatewayTheoryAttempt(models.Model):
    """One issued Section A snapshot per learner/version. No legacy grade writes."""
    import uuid
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gateway_theory_attempts")
    version = models.CharField(max_length=40)
    questions = models.JSONField()
    reviewer_rubric = models.JSONField()
    answers = models.JSONField(default=dict)
    started_at = models.DateTimeField()
    deadline = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, default="open")
    revision = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "version"], name="gateway_theory_one_attempt"),
            models.CheckConstraint(condition=models.Q(deadline__gt=models.F("started_at")), name="gateway_theory_valid_deadline"),
            models.CheckConstraint(condition=(
                models.Q(status="open", submitted_at__isnull=True) |
                models.Q(status__in=["submitted", "expired"], submitted_at__isnull=False)
            ), name="gateway_theory_valid_state"),
        ]


class GatewayTheoryGrade(models.Model):
    """Independent review; one immutable result for the pilot attempt."""
    attempt = models.OneToOneField(GatewayTheoryAttempt, on_delete=models.PROTECT, related_name="official_grade")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    marks = models.JSONField()
    total = models.PositiveSmallIntegerField()
    feedback = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(total__lte=15), name="gateway_theory_grade_max")]


class GatewayPracticalAttempt(models.Model):
    """One issued Section B snapshot per learner/version. No legacy grade writes."""
    import uuid
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gateway_practical_attempts")
    version = models.CharField(max_length=40)
    questions = models.JSONField()
    reviewer_rubric = models.JSONField()
    answers = models.JSONField(default=dict)
    started_at = models.DateTimeField()
    deadline = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, default="open")
    revision = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "version"], name="gateway_practical_one_attempt"),
            models.CheckConstraint(condition=models.Q(deadline__gt=models.F("started_at")), name="gateway_practical_valid_deadline"),
            models.CheckConstraint(condition=(
                models.Q(status="open", submitted_at__isnull=True) |
                models.Q(status__in=["submitted", "expired"], submitted_at__isnull=False)
            ), name="gateway_practical_valid_state"),
        ]


class GatewayPracticalGrade(models.Model):
    """Independent review; one immutable result for the pilot attempt."""
    attempt = models.OneToOneField(GatewayPracticalAttempt, on_delete=models.PROTECT, related_name="official_grade")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    marks = models.JSONField()
    total = models.PositiveSmallIntegerField()
    feedback = models.TextField(max_length=4000)
    verification = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(total__lte=20), name="gateway_practical_grade_max")]


class GatewayProjectAttempt(models.Model):
    """Pinned seven-day Section C attempt, independent of legacy coursework."""
    import uuid
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gateway_project_attempts")
    version = models.CharField(max_length=40)
    rubric = models.JSONField()
    answers = models.JSONField(default=dict)
    started_at = models.DateTimeField()
    deadline = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, default="open")
    revision = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "version"], name="gateway_project_one_attempt"),
            models.CheckConstraint(condition=models.Q(deadline__gt=models.F("started_at")), name="gateway_project_valid_deadline"),
            models.CheckConstraint(condition=(
                models.Q(status="open", submitted_at__isnull=True) |
                models.Q(status__in=["submitted", "expired"], submitted_at__isnull=False)
            ), name="gateway_project_valid_state"),
        ]


class GatewayProjectDataset(models.Model):
    """Exact issued bytes and independent private verification fixture."""
    attempt = models.OneToOneField(GatewayProjectAttempt, on_delete=models.PROTECT, related_name="dataset")
    generator_version = models.CharField(max_length=40)
    learner_archive = models.BinaryField(editable=False)
    archive_sha256 = models.CharField(max_length=64)
    reviewer_evidence = models.JSONField()
    novel_archive = models.BinaryField(editable=False)
    novel_sha256 = models.CharField(max_length=64)
    novel_evidence = models.JSONField()


class GatewayProjectGrade(models.Model):
    """One independent result per pilot attempt; no automatic credential."""
    attempt = models.OneToOneField(GatewayProjectAttempt, on_delete=models.PROTECT, related_name="official_grade")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    marks = models.JSONField()
    verification = models.JSONField()
    total = models.PositiveSmallIntegerField()
    repository_verified = models.BooleanField(default=False)
    feedback = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(total__lte=40), name="gateway_project_grade_max"),
            models.CheckConstraint(condition=models.Q(repository_verified=True) | models.Q(total=0),
                                   name="gateway_project_verified_marks"),
        ]


class GatewaySupervisedSession(models.Model):
    """One assigned D/E pilot session per verified project. No legacy grade writes."""
    import uuid
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.OneToOneField(GatewayProjectAttempt, on_delete=models.PROTECT, related_name="supervised_session")
    assessor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gateway_supervised_assignments")
    scheduled_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gateway_supervised_schedules")
    version = models.CharField(max_length=40)
    scheduled_at = models.DateTimeField()
    meeting_url = models.CharField(max_length=180, blank=True)
    phase = models.CharField(max_length=16, default="scheduled")
    defence_questions = models.JSONField()
    challenge = models.JSONField()
    private_control = models.JSONField()
    defence_started_at = models.DateTimeField(null=True, blank=True)
    defence_deadline = models.DateTimeField(null=True, blank=True)
    coding_started_at = models.DateTimeField(null=True, blank=True)
    coding_deadline = models.DateTimeField(null=True, blank=True)
    coding_submitted_at = models.DateTimeField(null=True, blank=True)
    coding_answers = models.JSONField(default=dict)
    revision = models.PositiveIntegerField(default=0)
    schedule_history = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(phase__in=["scheduled","defence","defence_done","coding","coding_done"]), name="gateway_supervised_valid_phase"),
            models.CheckConstraint(condition=models.Q(defence_deadline__isnull=True) | models.Q(defence_deadline__gt=models.F("defence_started_at")), name="gateway_supervised_d_deadline"),
            models.CheckConstraint(condition=models.Q(coding_deadline__isnull=True) | models.Q(coding_deadline__gt=models.F("coding_started_at")), name="gateway_supervised_e_deadline"),
        ]


class GatewayDefenceGrade(models.Model):
    session = models.OneToOneField(GatewaySupervisedSession, on_delete=models.PROTECT, related_name="defence_grade")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gateway_defence_reviews")
    marks = models.JSONField()
    verification = models.JSONField()
    total = models.PositiveSmallIntegerField()
    feedback = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(total__lte=15), name="gateway_defence_grade_max")]


class GatewayLiveCodingGrade(models.Model):
    session = models.OneToOneField(GatewaySupervisedSession, on_delete=models.PROTECT, related_name="coding_grade")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gateway_coding_reviews")
    marks = models.JSONField()
    verification = models.JSONField()
    total = models.PositiveSmallIntegerField()
    feedback = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(total__lte=10), name="gateway_coding_grade_max")]


class CDFGatewayTheoryAttempt(models.Model):
    """One issued Section A snapshot per learner/version. No legacy grade writes."""
    import uuid
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cdf_theory_attempts")
    version = models.CharField(max_length=40)
    questions = models.JSONField()
    reviewer_rubric = models.JSONField()
    answers = models.JSONField(default=dict)
    started_at = models.DateTimeField()
    deadline = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, default="open")
    revision = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "version"], name="cdf_gateway_theory_one_attempt"),
            models.CheckConstraint(condition=models.Q(deadline__gt=models.F("started_at")), name="cdf_gateway_theory_valid_deadline"),
            models.CheckConstraint(condition=(
                models.Q(status="open", submitted_at__isnull=True) |
                models.Q(status__in=["submitted", "expired"], submitted_at__isnull=False)
            ), name="cdf_gateway_theory_valid_state"),
        ]


class CDFGatewayTheoryGrade(models.Model):
    """Independent review; one immutable result for the pilot attempt."""
    attempt = models.OneToOneField(CDFGatewayTheoryAttempt, on_delete=models.PROTECT, related_name="official_grade")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    marks = models.JSONField()
    total = models.PositiveSmallIntegerField()
    feedback = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(total__lte=20), name="cdf_gateway_theory_grade_max")]

class CDFGatewaySectionAttempt(models.Model):
    """Version-pinned B/C/D assessment, separate from legacy and DS101."""
    import uuid
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cdf_section_attempts")
    version = models.CharField(max_length=40)
    section = models.CharField(max_length=1)
    issued = models.JSONField(default=dict)
    private_control = models.JSONField(default=dict)
    answers = models.JSONField(default=dict)
    status = models.CharField(max_length=12, default="open")
    revision = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    supervisor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="cdf_supervised_attempts")
    scheduled_at = models.DateTimeField(null=True, blank=True)
    released_at = models.DateTimeField(null=True, blank=True)
    oral_evidence = models.TextField(blank=True, max_length=4000)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "version", "section"], name="cdf_section_one_attempt"),
            models.CheckConstraint(condition=models.Q(section__in=["B","C","D"]), name="cdf_section_valid_key"),
            models.CheckConstraint(condition=models.Q(status="scheduled", started_at__isnull=True, deadline__isnull=True, submitted_at__isnull=True, section="D") | (models.Q(started_at__isnull=False, deadline__gt=models.F("started_at")) & (models.Q(status="open", submitted_at__isnull=True) | models.Q(status__in=["submitted","expired"], submitted_at__isnull=False))), name="cdf_section_valid_state"),
            models.CheckConstraint(condition=models.Q(section="D", supervisor__isnull=False, scheduled_at__isnull=False) | models.Q(section__in=["B","C"], supervisor__isnull=True, scheduled_at__isnull=True, released_at__isnull=True), name="cdf_section_supervision"),
        ]


class CDFGatewaySectionGrade(models.Model):
    attempt = models.OneToOneField(CDFGatewaySectionAttempt, on_delete=models.PROTECT, related_name="official_grade")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="cdf_section_reviews")
    marks = models.JSONField()
    verification = models.JSONField()
    total = models.PositiveSmallIntegerField()
    feedback = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(total__lte=35), name="cdf_section_grade_max")]


class DS201LabAttempt(models.Model):
    """One version-pinned, learner-owned practice record. No grading fields."""
    import uuid
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             related_name="ds201_lab_attempts")
    lab_id = models.CharField(max_length=20)
    version = models.CharField(max_length=12)
    snapshot = models.JSONField()
    code = models.TextField(max_length=12000, blank=True)
    explanation = models.TextField(max_length=8000, blank=True)
    evidence = models.TextField(max_length=8000, blank=True)
    status = models.CharField(max_length=12, default="draft")
    revision = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "lab_id", "version"],
                                    name="ds201_lab_one_attempt"),
            models.CheckConstraint(condition=(
                models.Q(status="draft", submitted_at__isnull=True) |
                models.Q(status="submitted", submitted_at__isnull=False)
            ), name="ds201_lab_valid_state"),
        ]


class GatewayFinalResult(models.Model):
    """Append-only moderated examination record; no credential or legacy grade."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gateway_final_results")
    version = models.CharField(max_length=40)
    theory = models.OneToOneField(GatewayTheoryGrade, on_delete=models.PROTECT)
    practical = models.OneToOneField(GatewayPracticalGrade, on_delete=models.PROTECT)
    project = models.OneToOneField(GatewayProjectGrade, on_delete=models.PROTECT)
    defence = models.OneToOneField(GatewayDefenceGrade, on_delete=models.PROTECT)
    coding = models.OneToOneField(GatewayLiveCodingGrade, on_delete=models.PROTECT)
    snapshot = models.JSONField()
    total = models.PositiveSmallIntegerField()
    competent = models.BooleanField()
    moderator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="gateway_moderations")
    moderation_note = models.TextField(max_length=4000)
    approved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "version"], name="gateway_final_one_result"),
            models.CheckConstraint(condition=models.Q(total__lte=100), name="gateway_final_total_max"),
            models.CheckConstraint(condition=models.Q(competent=False) | models.Q(total__gte=75), name="gateway_final_pass_total"),
        ]
