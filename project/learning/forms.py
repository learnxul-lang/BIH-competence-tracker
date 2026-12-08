from django import forms
from .models import LessonReview, PersonalLesson


class LessonReviewForm(forms.ModelForm):
    confirm_rights = forms.BooleanField(required=False, label="I verified the republication basis for the lesson text and permitted media.")
    confirm_video = forms.BooleanField(required=False, label="I reviewed the linked videos for legitimate sources and will rely only on permitted official embedding.")

    class Meta:
        model = LessonReview
        fields = ("status", "rights_basis", "quality_checked", "allow_video")
        labels = {"rights_basis": "Rights / license / permission evidence",
                  "quality_checked": "Educational accuracy, accessibility and content suitability reviewed",
                  "allow_video": "Permit click-to-load official YouTube players"}
        widgets = {"rights_basis": forms.Textarea(attrs={"rows": 4, "maxlength": 2000})}

    def clean(self):
        data = super().clean()
        if data.get("status") == LessonReview.Status.PUBLISHED:
            if not data.get("rights_basis", "").strip() or not data.get("confirm_rights"):
                self.add_error("confirm_rights", "Record and confirm the rights basis before publication.")
            if not data.get("quality_checked"):
                self.add_error("quality_checked", "Content quality review is required.")
            if data.get("allow_video") and not data.get("confirm_video"):
                self.add_error("confirm_video", "Confirm the video review before enabling embeds.")
        else:
            data["allow_video"] = False
        return data


class PersonalLessonForm(forms.ModelForm):
    activity_confirmed = forms.BooleanField(required=False, label="I completed the BIH learning activities and practical work (self-reported, not competence credit).")

    class Meta:
        model = PersonalLesson
        fields = ("bookmarked", "notes", "progress")
        widgets = {"notes": forms.Textarea(attrs={"rows": 5, "maxlength": 4000, "placeholder": "Record your own observations and questions. Do not enter credentials."})}

    def clean(self):
        data = super().clean()
        if data.get("progress") == PersonalLesson.Progress.COMPLETED and not data.get("activity_confirmed"):
            self.add_error("activity_confirmed", "Confirm your BIH activities before marking the lesson complete.")
        return data
