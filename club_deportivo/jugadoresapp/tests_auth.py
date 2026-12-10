import json
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.utils import timezone
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from .models import SesionUsuario


class AuthTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        get_user_model().objects.create_user(
            username="prueba", password="ClavePrueba123!"
        )

    def login_api(self):
        return self.client.post(
            "/api/login/",
            json.dumps({"username": "prueba", "password": "ClavePrueba123!"}),
            content_type="application/json",
        )

    def test_anonymous_cannot_access_html_views(self):
        protected_urls = [
            "/",
            "/jugadores/",
            "/jugadores/nuevo/",
            "/jugadores/1/",
            "/jugadores/1/editar/",
            "/jugadores/1/eliminar/",
        ]
        for url in protected_urls:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.url.startswith("/login/?next="))

    def test_web_session_persists_and_logout_revokes_it(self):
        response = self.client.post(
            "/login/",
            {"username": "prueba", "password": "ClavePrueba123!"},
        )
        self.assertRedirects(response, "/")
        cookie = self.client.cookies[settings.SESSION_COOKIE_NAME]
        self.assertEqual(int(cookie["max-age"]), settings.SESSION_COOKIE_AGE)
        self.assertGreaterEqual(settings.SESSION_COOKIE_AGE, 15 * 60)
        self.assertEqual(settings.WEB_SESSION_IDLE_TIMEOUT, 15 * 60)

        session = SesionUsuario.objects.get(
            usuario__username="prueba", tipo=SesionUsuario.Tipo.WEB
        )
        self.assertEqual(session.clave_sesion_web, cookie.value)

        # Simula volver a abrir el navegador conservando su cookie persistente.
        reopened_browser = Client()
        reopened_browser.cookies[settings.SESSION_COOKIE_NAME] = cookie.value
        self.assertEqual(reopened_browser.get("/jugadores/").status_code, 200)

        self.assertEqual(self.client.post("/logout/").status_code, 302)
        session.refresh_from_db()
        self.assertIsNotNone(session.revocada_en)
        self.assertEqual(self.client.get("/jugadores/").status_code, 302)

    def test_login_errors_and_csrf_protection(self):
        self.assertEqual(self.client.get("/login/").status_code, 200)
        bad_login = self.client.post(
            "/login/", {"username": "prueba", "password": "Incorrecta123!"}
        )
        self.assertEqual(bad_login.status_code, 200)
        self.assertContains(bad_login, "incorrectos")

        weak_password = self.client.post(
            "/login/", {"username": "prueba", "password": "corta"}
        )
        self.assertContains(weak_password, "al menos 8 caracteres")

        csrf_client = Client(enforce_csrf_checks=True)
        self.assertEqual(csrf_client.post("/login/", {}).status_code, 403)

    def test_three_failed_web_logins_block_for_fifteen_minutes(self):
        for attempt in range(3):
            response = self.client.post(
                "/login/", {"username": "prueba", "password": "Incorrecta123!"}
            )
            self.assertEqual(response.status_code, 200)
            if attempt == 2:
                self.assertContains(response, "máximo de 3 intentos")

        blocked = self.client.post(
            "/login/", {"username": "prueba", "password": "ClavePrueba123!"}
        )
        self.assertContains(blocked, "15 minutos")

    def test_web_session_expires_when_inactivity_deadline_passes(self):
        self.client.post(
            "/login/", {"username": "prueba", "password": "ClavePrueba123!"}
        )
        session = SesionUsuario.objects.get(
            usuario__username="prueba", tipo=SesionUsuario.Tipo.WEB
        )
        session.expira_en = timezone.now() - timedelta(seconds=1)
        session.save(update_fields=["expira_en"])

        response = self.client.get("/jugadores/")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith("/login/?next="))

    def test_api_login_locks_after_three_failures(self):
        payload = json.dumps(
            {"username": "prueba", "password": "Incorrecta123!"}
        )
        responses = [
            self.client.post(
                "/api/login/", payload, content_type="application/json"
            )
            for _ in range(3)
        ]
        self.assertEqual([r.status_code for r in responses], [401, 401, 429])

        valid_attempt = self.login_api()
        self.assertEqual(valid_attempt.status_code, 429)

    def test_api_issues_rotates_and_revokes_jwts(self):
        response = self.login_api()
        self.assertEqual(response.status_code, 200)
        original = response.json()
        self.assertIn("access", original)
        self.assertIn("refresh", original)

        session = SesionUsuario.objects.get(tipo=SesionUsuario.Tipo.API)
        access = AccessToken(original["access"])
        refresh = RefreshToken(original["refresh"])
        self.assertEqual(access["sid"], str(session.pk))
        self.assertEqual(refresh["sid"], str(session.pk))

        self.client.defaults["HTTP_AUTHORIZATION"] = "Bearer " + original["access"]
        self.assertEqual(self.client.get("/api/jugadores/").status_code, 200)

        renewed = self.client.post(
            "/api/refresh/",
            json.dumps({"refresh": original["refresh"]}),
            content_type="application/json",
        )
        self.assertEqual(renewed.status_code, 200)
        rotated = renewed.json()
        self.assertNotEqual(rotated["access"], original["access"])
        self.assertNotEqual(rotated["refresh"], original["refresh"])

        self.assertEqual(self.client.get("/api/jugadores/").status_code, 401)
        self.client.defaults["HTTP_AUTHORIZATION"] = "Bearer " + rotated["access"]
        self.assertEqual(self.client.get("/api/jugadores/").status_code, 200)
        old_refresh = self.client.post(
            "/api/refresh/",
            json.dumps({"refresh": original["refresh"]}),
            content_type="application/json",
        )
        self.assertEqual(old_refresh.status_code, 401)

        self.assertEqual(self.client.post("/api/logout/").status_code, 204)
        session.refresh_from_db()
        self.assertIsNotNone(session.revocada_en)
        self.assertEqual(self.client.get("/api/jugadores/").status_code, 401)
        revoked_refresh = self.client.post(
            "/api/refresh/",
            json.dumps({"refresh": rotated["refresh"]}),
            content_type="application/json",
        )
        self.assertEqual(revoked_refresh.status_code, 401)

    def test_api_rejects_bad_credentials_and_expired_tokens(self):
        bad = self.client.post(
            "/api/login/",
            json.dumps({"username": "prueba", "password": "incorrecta"}),
            content_type="application/json",
        )
        self.assertEqual(bad.status_code, 401)

        pair = self.login_api().json()
        expired_access = AccessToken(pair["access"])
        expired_access.set_exp(lifetime=timedelta(seconds=-1))
        self.client.defaults["HTTP_AUTHORIZATION"] = "Bearer " + str(expired_access)
        self.assertEqual(self.client.get("/api/jugadores/").status_code, 401)

        expired_refresh = RefreshToken(pair["refresh"])
        expired_refresh.set_exp(lifetime=timedelta(seconds=-1))
        response = self.client.post(
            "/api/refresh/",
            json.dumps({"refresh": str(expired_refresh)}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_swagger_pages_are_available(self):
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)
        self.assertEqual(self.client.get("/api/schema.json").status_code, 200)
