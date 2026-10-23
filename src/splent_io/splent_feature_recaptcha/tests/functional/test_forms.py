"""reCAPTCHA on the forms captcha protects.

captcha draws recaptcha's widget and script in the sign-up's slot and asks
it to verify the token on submit. Google is never called here: a test that
needs a verdict gives one.
"""

import pytest

from splent_framework.services.service_locator import get_service_class
from splent_io.splent_feature_recaptcha.services import RecaptchaService


@pytest.fixture
def signup_protected(test_app, monkeypatch):
    if "signup" not in test_app.blueprints:
        pytest.skip("the product does not install signup")
    monkeypatch.setitem(test_app.config, "CAPTCHA_PROTECTED_FORMS", ["signup"])


def test_it_is_the_products_captcha(test_app):
    assert get_service_class(test_app, "CaptchaService") is RecaptchaService


def test_the_sign_up_draws_googles_widget_and_script(test_client, signup_protected):
    html = test_client.get("/signup/").get_data(as_text=True)

    assert "www.google.com/recaptcha/api.js" in html
    assert 'class="g-recaptcha"' in html
    assert html.index('class="g-recaptcha"') < html.index('name="submit"')


def test_a_sign_up_left_out_draws_nothing_of_google(
    test_client, test_app, monkeypatch, signup_protected
):
    monkeypatch.setitem(test_app.config, "CAPTCHA_PROTECTED_FORMS", ["contact"])

    html = test_client.get("/signup/").get_data(as_text=True)

    assert "g-recaptcha" not in html
    assert "www.google.com/recaptcha" not in html


def test_the_check_asks_google_for_the_posted_token(
    test_client, monkeypatch, signup_protected
):
    from splent_io.splent_feature_captcha.signals import check_signup

    asked = []
    monkeypatch.setattr(
        RecaptchaService,
        "verify",
        lambda self, token, remoteip=None: asked.append(token) or False,
    )

    with test_client.application.test_request_context():
        verdict = check_signup(None, form={"g-recaptcha-response": "a-token"})

    assert verdict is False
    assert asked == ["a-token"]
