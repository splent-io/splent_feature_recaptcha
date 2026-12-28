from flask import flash, redirect, render_template, request, url_for

from splent_io.splent_feature_recaptcha import recaptcha_bp
from splent_framework.decorators.decorators import role_required
from splent_framework.roles import ADMIN_ROLES
from splent_framework.services.service_locator import service_proxy


@recaptcha_bp.route("/admin/captcha", methods=["GET", "POST"])
@role_required(*ADMIN_ROLES)
def admin_settings():
    """Captcha settings panel for Google reCAPTCHA.

    Edits the site/secret keys and persists them via SettingsService. The
    RecaptchaService reads these keys back, so changes apply immediately.

    The stored secret never goes back to the browser, so its field always
    comes back empty. Sent empty it keeps the stored secret, a value replaces
    it, and only the remove box clears it.
    """
    settings = service_proxy("SettingsService")
    if request.method == "POST":
        site_key = (request.form.get("recaptcha_site_key") or "").strip()
        secret_key = (request.form.get("recaptcha_secret_key") or "").strip()
        values = {"recaptcha_site_key": site_key}
        if secret_key or request.form.get("remove_secret_key"):
            values["recaptcha_secret_key"] = secret_key
        settings.set_many(values)
        flash("Captcha settings updated.", "success")
        return redirect(url_for("recaptcha.admin_settings"))

    return render_template(
        "recaptcha/admin/settings.html",
        secret_stored=bool(settings.get("recaptcha_secret_key")),
    )
