from django import forms

from documents.models import Subject


class UploadForm(forms.Form):
    subject = forms.ModelChoiceField(queryset=Subject.objects.all(), widget=forms.Select(attrs={"class": "field"}))
    pdf = forms.FileField(widget=forms.ClearableFileInput(attrs={"class": "field", "accept": "application/pdf,.pdf"}))


class AssignmentForm(forms.Form):
    teacher = forms.ModelChoiceField(queryset=None, widget=forms.Select(attrs={"class": "field"}))
    subjects = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.all(),
        widget=forms.SelectMultiple(attrs={"class": "field", "size": 8}),
    )

    def __init__(self, *args, **kwargs):
        from django.contrib.auth import get_user_model

        super().__init__(*args, **kwargs)
        self.fields["teacher"].queryset = get_user_model().objects.filter(profile__role="teacher").order_by("username")
