from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from pages.legal import DOCUMENT_VERSION, TERMS_VERSION

from .models import Profile

User = get_user_model()


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(label='Имя', max_length=60)
    phone = forms.CharField(label='Телефон', max_length=32)
    accept_terms = forms.BooleanField(error_messages={'required': 'Примите пользовательское соглашение.'})
    consent = forms.BooleanField(error_messages={'required': 'Подтвердите согласие на обработку данных.'})

    class Meta:
        model = User
        fields = ('first_name', 'username', 'phone', 'password1', 'password2')

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            profile = user.profile
            profile.phone = self.cleaned_data['phone']
            profile.consent_version = DOCUMENT_VERSION
            profile.terms_version = TERMS_VERSION
            profile.save(update_fields=['phone', 'consent_version', 'terms_version'])
        return user


class ProfileForm(forms.Form):
    first_name = forms.CharField(label='Имя', max_length=60)
    phone = forms.CharField(label='Телефон', max_length=32, required=False)
    email = forms.EmailField(label='Email для чеков', max_length=254, required=False)
    default_address = forms.CharField(label='Адрес по умолчанию', max_length=255, required=False)

    @transaction.atomic
    def save(self, user):
        user.first_name = self.cleaned_data['first_name']
        user.email = self.cleaned_data['email']
        user.save(update_fields=['first_name', 'email'])
        Profile.objects.update_or_create(user=user, defaults={
            'phone': self.cleaned_data['phone'],
            'default_address': self.cleaned_data['default_address'],
        })
