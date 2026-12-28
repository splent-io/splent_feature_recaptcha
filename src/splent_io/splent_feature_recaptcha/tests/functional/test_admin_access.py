"""Only the panel's accounts manage the captcha keys.

The admin screens only asked for a login, so any registered account could
change the captcha keys, and the sidebar offered the link to everyone.
"""

from splent_io.splent_feature_auth.repositories import UserRepository


def _account(test_client, email, role):
    with test_client.application.app_context():
        user = UserRepository().create(
            email=email, password="analytical", active=True, role=role
        )
        return user.id


def _sign_in(test_client, email, role):
    user_id = _account(test_client, email, role)
    with test_client.session_transaction() as session:
        session["_user_id"] = str(user_id)
        session["_fresh"] = True


def test_anonymous_is_sent_to_log_in(test_client):
    response = test_client.get("/admin/captcha")
    assert response.status_code == 302


def test_a_plain_account_is_refused(test_client):
    _sign_in(test_client, "user-recaptcha@example.com", "user")
    assert test_client.get("/admin/captcha").status_code == 403


def test_an_admin_gets_in(test_client):
    _sign_in(test_client, "admin-recaptcha@example.com", "admin")
    assert test_client.get("/admin/captcha").status_code == 200


def test_the_sidebar_link_is_only_for_admins(test_client):
    from splent_io.splent_feature_recaptcha.hooks import recaptcha_admin_link

    user_id = _account(test_client, "other-recaptcha@example.com", "user")
    with test_client.application.test_request_context():
        from flask_login import login_user
        from splent_framework.db import db
        from splent_io.splent_feature_auth.models import User

        login_user(db.session.get(User, user_id))
        assert recaptcha_admin_link() == ""


def _stored(test_client):
    from splent_framework.services.service_locator import service_proxy

    with test_client.application.app_context():
        return service_proxy("SettingsService").get("recaptcha_secret_key")


def test_the_stored_secret_is_never_in_the_page(test_client):
    _sign_in(test_client, "admin-recaptcha@example.com", "admin")
    keys = {"recaptcha_site_key": "site-1", "recaptcha_secret_key": "hidden-1"}
    page = test_client.post("/admin/captcha", data=keys, follow_redirects=True)

    assert _stored(test_client) == "hidden-1"
    assert "site-1" in page.text
    assert "hidden-1" not in page.text
    assert "A secret key is stored" in page.text


def test_saving_without_a_secret_keeps_the_stored_one(test_client):
    _sign_in(test_client, "admin-recaptcha@example.com", "admin")
    test_client.post("/admin/captcha", data={"recaptcha_secret_key": "hidden-1"})

    test_client.post("/admin/captcha", data={"recaptcha_site_key": "site-2"})
    assert _stored(test_client) == "hidden-1"

    test_client.post("/admin/captcha", data={"recaptcha_secret_key": "hidden-2"})
    assert _stored(test_client) == "hidden-2"

    test_client.post("/admin/captcha", data={"remove_secret_key": "1"})
    assert not _stored(test_client)
