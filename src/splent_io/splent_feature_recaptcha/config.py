"""Google reCAPTCHA v2 configuration (anti-spam CAPTCHA).

[tool.splent.config_schema] in pyproject.toml declares RECAPTCHA_SITE_KEY
and RECAPTCHA_SECRET_KEY, the secret as a secret, and the framework resolves
them into app.config, typed, right after inject_config. The admin panel may
store others, which win. The site key defaults to Google's public test key,
and an empty secret falls back to Google's public test secret in
services.py, so development works out of the box.
"""


def inject_config(app):
    """Nothing to derive: the framework resolves every declared key."""
