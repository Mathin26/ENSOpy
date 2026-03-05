from django import forms
from django.contrib.auth import get_user_model

User = get_user_model()


class LoginForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput)
    remember_me = forms.BooleanField(required=False)


class RegisterForm(forms.ModelForm):
    password = forms.CharField(min_length=8, widget=forms.PasswordInput)
    password2 = forms.CharField(widget=forms.PasswordInput, label="Confirm Password")
    openweather_api_key = forms.CharField(
        required=False, max_length=256,
        label="OpenWeatherMap API Key (optional)",
    )

    class Meta:
        model = User
        fields = ["username", "email", "first_name", "last_name", "organization", "purpose"]

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password"), cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords do not match.")
        return cleaned

    def clean_username(self):
        username = self.cleaned_data.get("username")
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("That username is already taken.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get("email")
        if email and User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class APIKeyForm(forms.Form):
    PROVIDER_CHOICES = [
        ("openweathermap", "OpenWeatherMap"),
        ("noaa", "NOAA Climate Data Online"),
    ]
    provider = forms.ChoiceField(choices=PROVIDER_CHOICES)
    label = forms.CharField(max_length=80, initial="My API Key")
    key_value = forms.CharField(max_length=256, label="API Key")

    def clean_key_value(self):
        key = self.cleaned_data.get("key_value", "").strip()
        if len(key) < 8:
            raise forms.ValidationError("API key is too short — please check and try again.")
        return key
