import json

from django import forms
from django.utils.translation import gettext_lazy as _

from core.forms import StyledFormMixin

from .models import SavedWord


class SavedWordForm(StyledFormMixin, forms.ModelForm):
    examples_json = forms.CharField(required=False, widget=forms.HiddenInput)

    class Meta:
        model = SavedWord
        fields = ("language", "word", "transcription", "translation", "part_of_speech", "meaning", "example")
        widgets = {
            "meaning": forms.Textarea(attrs={"rows": 2}),
            "part_of_speech": forms.HiddenInput,
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["language"].empty_label = _("Сөздің тілі")
        self.fields["word"].widget.attrs.update({"placeholder": "travel", "autocomplete": "off"})
        self.fields["transcription"].widget.attrs["placeholder"] = "/ˈtræv.əl/"
        self.fields["translation"].widget.attrs["placeholder"] = _("саяхат")
        self.fields["meaning"].widget.attrs["placeholder"] = _("AI түсіндірмесі осында шығады")
        self.fields["example"].widget.attrs["placeholder"] = "I love to travel."
        if self.instance.pk and self.instance.examples:
            self.initial["examples_json"] = json.dumps(self.instance.examples, ensure_ascii=False)
        # Әдепкі тіл — пайдаланушы үйреніп жүрген бірінші тіл
        if user is not None and not self.is_bound and not self.instance.pk:
            first = user.user_languages.filter(kind="learning").first()
            if first:
                self.initial.setdefault("language", first.language_id)

    def clean_examples_json(self):
        raw = self.cleaned_data.get("examples_json") or ""
        if not raw:
            return None
        try:
            data = json.loads(raw)
        except ValueError:
            return None
        if not isinstance(data, list):
            return None
        cleaned = []
        for item in data[:5]:
            if isinstance(item, dict) and item.get("text"):
                cleaned.append({"text": str(item["text"])[:300], "translation": str(item.get("translation", ""))[:300]})
        return cleaned

    def save(self, commit=True):
        word = super().save(commit=False)
        examples = self.cleaned_data.get("examples_json")
        if examples is not None:
            word.examples = examples
        if commit:
            word.save()
        return word
