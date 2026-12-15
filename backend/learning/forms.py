from django import forms

from documents.models import Subject
from learning.models import Difficulty


class QuizForm(forms.Form):
    subject = forms.ModelChoiceField(queryset=Subject.objects.all(), widget=forms.Select(attrs={"class": "field"}))
    difficulty = forms.ChoiceField(choices=Difficulty.choices, widget=forms.Select(attrs={"class": "field"}))
    question_count = forms.IntegerField(min_value=1, max_value=20, initial=5, widget=forms.NumberInput(attrs={"class": "field"}))
    request_human_review = forms.BooleanField(required=False)
    mock_scenario = forms.CharField(required=False, widget=forms.HiddenInput)


class ExamForm(forms.Form):
    subjects = forms.ModelMultipleChoiceField(
        queryset=Subject.objects.all(),
        widget=forms.SelectMultiple(attrs={"class": "field", "size": 6}),
    )
    difficulty = forms.ChoiceField(choices=Difficulty.choices, widget=forms.Select(attrs={"class": "field"}))
    duration_minutes = forms.IntegerField(min_value=5, max_value=180, initial=30, widget=forms.NumberInput(attrs={"class": "field"}))
    question_count = forms.IntegerField(min_value=1, max_value=30, initial=5, widget=forms.NumberInput(attrs={"class": "field"}))
    request_human_review = forms.BooleanField(required=False)


class SheetForm(forms.Form):
    subject = forms.ModelChoiceField(queryset=Subject.objects.all(), widget=forms.Select(attrs={"class": "field"}))
    request_human_review = forms.BooleanField(required=False)


class PlanForm(forms.Form):
    title = forms.CharField(max_length=180, widget=forms.TextInput(attrs={"class": "field"}))
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all(),
        required=False,
        widget=forms.Select(attrs={"class": "field"}),
    )
    exam_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"class": "field", "type": "date"}),
    )
    priority = forms.ChoiceField(
        choices=(("low", "Basse"), ("medium", "Normale"), ("high", "Haute")),
        widget=forms.Select(attrs={"class": "field"}),
    )
    availability = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "field", "rows": 4}),
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "field", "rows": 4}),
    )


class ExerciseForm(forms.Form):
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all(),
        required=False,
        widget=forms.Select(attrs={"class": "field"}),
    )
    level = forms.ChoiceField(choices=Difficulty.choices, widget=forms.Select(attrs={"class": "field"}))
    statement = forms.CharField(max_length=5000, widget=forms.Textarea(attrs={"class": "field", "rows": 6}))
    request_human_review = forms.BooleanField(required=False)
