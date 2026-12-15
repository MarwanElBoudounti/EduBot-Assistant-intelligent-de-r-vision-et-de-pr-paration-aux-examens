from django import forms

from documents.models import Subject


class ConversationForm(forms.Form):
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all(),
        required=False,
        widget=forms.Select(attrs={"class": "field"}),
        empty_label="Matière facultative",
    )


class RenameForm(forms.Form):
    title = forms.CharField(max_length=140, widget=forms.TextInput(attrs={"class": "field"}))

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("Le titre est obligatoire.")
        return title
