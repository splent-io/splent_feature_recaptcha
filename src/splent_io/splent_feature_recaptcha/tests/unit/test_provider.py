"""recaptcha is a provider of captcha.

It used to register CaptchaService, connect its own checks and give
templates their helpers, all on its own. Now it implements captcha's
interface and registers through captcha, which does the rest once for
every provider.
"""

import pytest
from flask import Flask

from splent_framework.services.service_locator import get_service_class
from splent_io.splent_feature_captcha.services import CaptchaService
from splent_io.splent_feature_recaptcha import init_feature, inject_context_vars
from splent_io.splent_feature_recaptcha.services import (
    TEST_SECRET_KEY,
    RecaptchaService,
)

SITE_KEY = "a-site-key"


@pytest.fixture
def app(monkeypatch):
    # No SettingsService: the keys come from the config alone.
    monkeypatch.setattr(RecaptchaService, "_setting", lambda self, key: None)
    app = Flask(__name__)
    app.config.update(RECAPTCHA_SITE_KEY=SITE_KEY, RECAPTCHA_SECRET_KEY="a-secret")
    with app.test_request_context():
        yield app


def test_it_implements_captchas_interface():
    assert issubclass(RecaptchaService, CaptchaService)


def test_it_registers_as_the_captcha_service(app):
    init_feature(app)

    assert get_service_class(app, "CaptchaService") is RecaptchaService


def test_it_leaves_the_template_helpers_to_captcha(app):
    assert inject_context_vars(app) == {}


def test_the_answer_is_the_token_googles_widget_posts(app):
    form = {"g-recaptcha-response": "a-token", "captcha": "other"}

    assert RecaptchaService().token_from(form) == "a-token"


def test_the_widget_carries_the_site_key(app):
    assert f'data-sitekey="{SITE_KEY}"' in str(RecaptchaService().widget())


def test_the_script_is_googles(app):
    assert "www.google.com/recaptcha/api.js" in str(RecaptchaService().script_tag())


def test_without_a_site_key_nothing_is_drawn(app):
    app.config["RECAPTCHA_SITE_KEY"] = ""

    assert str(RecaptchaService().widget()) == ""
    assert str(RecaptchaService().script_tag()) == ""


def test_without_a_secret_googles_test_secret_is_used(app):
    """The secret has no default in a committed file; development still
    works on Google's public test pair."""
    app.config["RECAPTCHA_SECRET_KEY"] = ""

    assert RecaptchaService().secret_key() == TEST_SECRET_KEY


def test_without_a_token_the_answer_is_refused(app):
    assert RecaptchaService().verify(None) is False


def test_the_script_carries_the_pages_nonce(app):
    """A Content-Security-Policy that is enforced runs it only with it."""
    from splent_framework.managers.security_headers_manager import csp_nonce

    with app.test_request_context():
        assert f'nonce="{csp_nonce()}"' in str(RecaptchaService().script_tag())


def test_it_asks_the_policy_for_what_its_widget_loads(app):
    from splent_framework.managers import csp

    csp.clear_asked()
    init_feature(app)
    asked = csp.asked_by("recaptcha", app)
    csp.clear_asked()
    assert "https://www.google.com/recaptcha/" in asked["script-src"]
    assert "https://www.google.com/recaptcha/" in asked["frame-src"]
