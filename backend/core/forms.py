from django import forms

from core.models import SiteSetting


class SiteSettingForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        fields = ("site_name", "support_note")
        widgets = {
            "site_name": forms.TextInput(attrs={"class": "field"}),
            "support_note": forms.Textarea(attrs={"class": "field", "rows": 4}),
        }
