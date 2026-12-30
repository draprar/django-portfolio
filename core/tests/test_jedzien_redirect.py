import pytest
from django.test import override_settings

JEDZIEN_HOSTS = ["jedzien.pl", "www.jedzien.pl"]
SITE_HOSTS = [*JEDZIEN_HOSTS, "walery.onrender.com"]
HOST_SETTINGS = {
    "ALLOWED_HOSTS": [*JEDZIEN_HOSTS, "walery.onrender.com", "testserver"],
}


@pytest.mark.django_db
@pytest.mark.parametrize("host", SITE_HOSTS)
@override_settings(**HOST_SETTINGS)
def test_root_serves_hub_without_redirect_on_every_host(client, host):
    response = client.get("/", HTTP_HOST=host)
    assert response.status_code == 200
    assert "Location" not in response
    content = response.content.decode()
    assert "click tudzież swipe" in content
    assert "/gallery/" in content
    assert "/codillin/" in content
    assert 'id="contact-form"' not in content


@pytest.mark.django_db
@pytest.mark.parametrize("host", SITE_HOSTS)
@override_settings(**HOST_SETTINGS)
def test_portfolio_is_available_at_portfolio_path_on_every_host(client, host):
    response = client.get("/portfolio/", HTTP_HOST=host)
    assert response.status_code == 200
    assert "Location" not in response
    content = response.content.decode()
    assert "Dwa sposoby myślenia." in content
    assert 'id="contact-form"' in content
    assert "click tudzież swipe" not in content


@pytest.mark.django_db
@pytest.mark.parametrize("host", SITE_HOSTS)
@override_settings(**HOST_SETTINGS)
def test_wybierz_path_remains_a_hub_alias(client, host):
    response = client.get("/wybierz/", HTTP_HOST=host)
    assert response.status_code == 200
    assert "Location" not in response
    assert "click tudzież swipe" in response.content.decode()


@pytest.mark.parametrize("host", SITE_HOSTS)
@override_settings(**HOST_SETTINGS)
def test_health_check_remains_available_on_every_host(client, host):
    response = client.get("/health/", HTTP_HOST=host)
    assert response.status_code == 200
    assert "Location" not in response
    contact_response = client.get("/contact/", HTTP_HOST=host)
    assert contact_response.status_code == 405
