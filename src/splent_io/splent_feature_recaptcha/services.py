import requests
from flask import current_app
from markupsafe import Markup

from splent_framework.assets.feature_assets import mark_painted
from splent_framework.managers.security_headers_manager import csp_nonce
from splent_framework.services.service_locator import service_proxy
from splent_io.splent_feature_captcha import CaptchaService

VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"

#: Google's documented reCAPTCHA v2 test secret, the pair of the test site
#: key RECAPTCHA_SITE_KEY defaults to: every answer passes, so it suits
#: development only. Used while neither the panel nor the deployment gives
#: a secret.
TEST_SECRET_KEY = "6LeIxAcTAAAAAGG-vFI1TnRWxMZNFuojJ4WifJWe"

#: What Google's widget loads, for the page's Content-Security-Policy
#: (csp.ask in init_feature; the product approves it in [tool.splent.csp]).
CSP_SOURCES = {
    "script-src": [
        "https://www.google.com/recaptcha/",
        "https://www.gstatic.com/recaptcha/",
    ],
    "frame-src": [
        "https://www.google.com/recaptcha/",
        "https://recaptcha.google.com/recaptcha/",
    ],
}


class RecaptchaService(CaptchaService):
    """Google reCAPTCHA v2, a CAPTCHA that protects forms from spam.

    A utility service with no DB model. It implements captcha's
    CaptchaService and registers through captcha, which draws the widget on
    the forms it protects and asks verify() for their answers, as it does
    with cloudflare and captcha_image.

    Keys are read from runtime SettingsService first (admin panel), then fall
    back to the product config (RECAPTCHA_SITE_KEY / RECAPTCHA_SECRET_KEY).
    """

    # Where Google's widget posts its token.
    field_name = "g-recaptcha-response"

    def _setting(self, key):
        try:
            return service_proxy("SettingsService").get(key, None)
        except Exception:
            return None

    def site_key(self):
        value = self._setting("recaptcha_site_key")
        if value:
            return value
        return current_app.config.get("RECAPTCHA_SITE_KEY", "")

    def secret_key(self):
        value = self._setting("recaptcha_secret_key")
        if value:
            return value
        return current_app.config.get("RECAPTCHA_SECRET_KEY") or TEST_SECRET_KEY

    def enabled(self):
        return bool(self.site_key())

    def widget(self):
        key = self.site_key()
        if not key:
            return Markup("")
        return Markup('<div class="g-recaptcha" data-sitekey="{}"></div>').format(key)

    def script_tag(self):
        if not self.enabled():
            return Markup("")
        # captcha draws it in the form's page: the page gets the sources.
        mark_painted("recaptcha")
        return Markup(
            '<script src="https://www.google.com/recaptcha/api.js" nonce="{}"'
            " async defer></script>"
        ).format(csp_nonce())

    def verify(self, token, remoteip=None):
        secret = self.secret_key()
        if not secret:
            return True
        if not token:
            return False
        try:
            data = {"secret": secret, "response": token}
            if remoteip:
                data["remoteip"] = remoteip
            resp = requests.post(VERIFY_URL, data=data, timeout=10)
            return bool(resp.json().get("success"))
        except Exception:
            return False
