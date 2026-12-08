from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from pages.legal import DOCUMENT_VERSION, TERMS_VERSION


class RegistrationDocumentsTests(TestCase):
    def test_both_documents_must_be_accepted_and_versions_are_saved(self):
        url = reverse('accounts:register')
        data = {
            'first_name': 'Покупатель',
            'username': 'buyer',
            'phone': '+79000000000',
            'password1': 'R4ndom-registration-password',
            'password2': 'R4ndom-registration-password',
        }
        users = get_user_model().objects

        for accepted, missing in [('accept_terms', 'consent'), ('consent', 'accept_terms')]:
            with self.subTest(missing=missing):
                response = self.client.post(url, {**data, accepted: 'on'})
                self.assertIn(missing, response.context['form'].errors)
                self.assertFalse(users.filter(username='buyer').exists())

        response = self.client.post(url, {**data, 'accept_terms': 'on', 'consent': 'on'})
        self.assertRedirects(response, reverse('accounts:profile'))
        profile = users.get(username='buyer').profile
        self.assertEqual(profile.consent_version, DOCUMENT_VERSION)
        self.assertEqual(profile.terms_version, TERMS_VERSION)
