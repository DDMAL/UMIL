from django.test import TestCase
from django.urls import reverse


class CreateInstrumentAuthTests(TestCase):
    def test_anonymous_user_is_redirected_to_login_page(self):
        create_url = reverse("instrument-create")
        response = self.client.get(create_url)
        self.assertRedirects(
            response,
            f"{reverse('main:login')}?next={create_url}",
            fetch_redirect_response=False,
        )
        self.assertEqual(reverse("main:login"), "/accounts/login/")
