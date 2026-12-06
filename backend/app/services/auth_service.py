import httpx
from pydantic import SecretStr

from app.core.config import settings
from app.exceptions.api import ConflictError, DependencyUnavailableError, UnauthorizedError
from app.schemas.auth import TokenResponse


class AuthService:
    def __init__(self):
        self.base_url = settings.supabase_url.rstrip("/")
        self.timeout = settings.auth_request_timeout_seconds

    def _headers(self, token: str | None = None) -> dict[str, str]:
        key = settings.supabase_anon_key
        headers = {"apikey": key, "Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        return headers

    def login(self, email: str, password: SecretStr) -> TokenResponse:
        if not self.base_url or not settings.supabase_anon_key:
            raise DependencyUnavailableError()
        url = self.base_url + "/auth/v1/token?grant_type=password"
        try:
            response = httpx.post(
                url,
                headers=self._headers(),
                json={"email": email, "password": password.get_secret_value()},
                timeout=self.timeout,
            )
        except Exception as exc:
            raise DependencyUnavailableError() from exc
        if response.status_code != 200:
            raise UnauthorizedError()
        data = response.json()
        if not data.get("access_token"):
            raise UnauthorizedError()
        return TokenResponse(
            access_token=data["access_token"],
            refresh_token=data.get("refresh_token", ""),
            expires_in=int(data.get("expires_in", settings.access_token_expire_minutes * 60)),
        )

    def refresh(self, refresh_token: str) -> TokenResponse:
        if not self.base_url or not settings.supabase_anon_key:
            raise DependencyUnavailableError()
        url = self.base_url + "/auth/v1/token?grant_type=refresh_token"
        try:
            response = httpx.post(
                url,
                headers=self._headers(),
                json={"refresh_token": refresh_token},
                timeout=self.timeout,
            )
        except Exception as exc:
            raise DependencyUnavailableError() from exc
        if response.status_code != 200:
            raise UnauthorizedError()
        data = response.json()
        return TokenResponse(
            access_token=data["access_token"],
            refresh_token=data.get("refresh_token", refresh_token),
            expires_in=int(data.get("expires_in", settings.access_token_expire_minutes * 60)),
        )

    def logout(self, access_token: str) -> None:
        if not self.base_url or not settings.supabase_anon_key:
            raise DependencyUnavailableError()
        url = self.base_url + "/auth/v1/logout"
        try:
            import httpx

            httpx.post(url, headers=self._headers(access_token), timeout=self.timeout)
        except Exception as exc:
            raise DependencyUnavailableError() from exc

    def provision_user(self, email: str, password: SecretStr, full_name: str, phone: str) -> str:
        if not self.base_url or not settings.supabase_service_role_key:
            raise DependencyUnavailableError()
        url = self.base_url + "/auth/v1/admin/users"
        headers = {
            "apikey": settings.supabase_service_role_key,
            "Authorization": "Bearer " + settings.supabase_service_role_key,
            "Content-Type": "application/json",
        }
        try:
            response = httpx.post(
                url,
                headers=headers,
                json={
                    "email": email,
                    "password": password.get_secret_value(),
                    "email_confirm": True,
                    "user_metadata": {"full_name": full_name, "phone": phone},
                },
                timeout=self.timeout,
            )
        except Exception as exc:
            raise DependencyUnavailableError() from exc
        if response.status_code not in (200, 201):
            raise ConflictError()
        user_id = response.json().get("id")
        if not user_id:
            raise DependencyUnavailableError()
        return str(user_id)
