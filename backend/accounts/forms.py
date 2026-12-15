from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm

from accounts.models import UserProfile
from core.access import ROLE_CHOICES

User = get_user_model()


class RegisterForm(UserCreationForm):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": "field"}))
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "field"}))
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "field"}))

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name")
        widgets = {name: forms.TextInput(attrs={"class": "field"}) for name in fields}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("password1", "password2"):
            self.fields[name].widget.attrs["class"] = "field"

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs["class"] = "field"
        self.fields["password"].widget.attrs["class"] = "field"


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "field"}))
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={"class": "field"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"class": "field"}))

    preferred_language = forms.ChoiceField(
        choices=[("fr", "Français"), ("en", "English"), ("ar", "العربية")],
        widget=forms.Select(attrs={"class": "field"}),
    )

    class Meta:
        model = UserProfile
        fields = ("preferred_language", "theme", "bio")
        widgets = {
            "theme": forms.Select(attrs={"class": "field"}),
            "bio": forms.Textarea(attrs={"class": "field", "rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.fields["email"].initial = user.email

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            profile.save()
        return profile


class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "field"


class RoleForm(forms.Form):
    role = forms.ChoiceField(choices=ROLE_CHOICES, widget=forms.Select(attrs={"class": "field"}))
    is_active = forms.BooleanField(required=False)
