"""Firebase authentication module for Teamcraft CLI."""

import json
import time
from pathlib import Path
from typing import Any

import keyring
import requests

from .config import get_config

# Firebase configuration (same as Teamcraft web app)
FIREBASE_CONFIG = {
    "apiKey": "AIzaSyDZPSJj-nXHLIATOz3IBESUTFk8zvFaUc0",
    "authDomain": "ffxivteamcraft.firebaseapp.com",
    "databaseURL": "https://ffxivteamcraft.firebaseio.com",
    "projectId": "ffxivteamcraft",
    "storageBucket": "ffxivteamcraft.appspot.com",
    "messagingSenderId": "1082504004791",
    "appId": "1:1082504004791:web:78e7872c937b2ce56df932",
}

KEYRING_SERVICE = "teamcraft-cli"
KEYRING_USERNAME = "firebase_auth"

# Firebase Auth REST API endpoints
FIREBASE_AUTH_BASE = "https://identitytoolkit.googleapis.com/v1"
FIREBASE_REFRESH_URL = "https://securetoken.googleapis.com/v1/token"


class AuthError(Exception):
    """Authentication error."""

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.code = code


class AuthTokens:
    """Container for Firebase auth tokens."""

    def __init__(
        self,
        id_token: str,
        refresh_token: str,
        user_id: str,
        email: str,
        expires_at: float,
    ):
        self.id_token = id_token
        self.refresh_token = refresh_token
        self.user_id = user_id
        self.email = email
        self.expires_at = expires_at

    @property
    def is_expired(self) -> bool:
        """Check if the token is expired (with 5 min buffer)."""
        return time.time() > (self.expires_at - 300)

    def to_dict(self) -> dict:
        return {
            "id_token": self.id_token,
            "refresh_token": self.refresh_token,
            "user_id": self.user_id,
            "email": self.email,
            "expires_at": self.expires_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AuthTokens":
        return cls(
            id_token=data["id_token"],
            refresh_token=data["refresh_token"],
            user_id=data["user_id"],
            email=data["email"],
            expires_at=data["expires_at"],
        )


class FirebaseAuth:
    """Firebase Authentication client for CLI."""

    def __init__(self):
        self.api_key = FIREBASE_CONFIG["apiKey"]
        self._tokens: AuthTokens | None = None
        self._load_stored_tokens()

    def _load_stored_tokens(self) -> None:
        """Load tokens from secure storage."""
        try:
            stored = keyring.get_password(KEYRING_SERVICE, KEYRING_USERNAME)
            if stored:
                data = json.loads(stored)
                self._tokens = AuthTokens.from_dict(data)
        except Exception:
            self._tokens = None

    def _save_tokens(self, tokens: AuthTokens) -> None:
        """Save tokens to secure storage."""
        try:
            keyring.set_password(
                KEYRING_SERVICE, KEYRING_USERNAME, json.dumps(tokens.to_dict())
            )
        except Exception as e:
            # Fall back to file-based storage if keyring fails
            self._save_tokens_to_file(tokens)

    def _save_tokens_to_file(self, tokens: AuthTokens) -> None:
        """Fallback: save tokens to config directory."""
        config = get_config()
        token_file = config.config_dir / ".auth_tokens"
        config.config_dir.mkdir(parents=True, exist_ok=True)
        token_file.write_text(json.dumps(tokens.to_dict()))
        # Set restrictive permissions
        token_file.chmod(0o600)

    def _clear_tokens(self) -> None:
        """Clear stored tokens."""
        self._tokens = None
        try:
            keyring.delete_password(KEYRING_SERVICE, KEYRING_USERNAME)
        except Exception:
            pass
        # Also clear file-based tokens
        config = get_config()
        token_file = config.config_dir / ".auth_tokens"
        if token_file.exists():
            token_file.unlink()

    def _firebase_request(self, endpoint: str, data: dict) -> dict:
        """Make a request to Firebase Auth REST API."""
        url = f"{FIREBASE_AUTH_BASE}/{endpoint}?key={self.api_key}"
        response = requests.post(url, json=data, timeout=30)

        if response.status_code != 200:
            error_data = response.json().get("error", {})
            message = error_data.get("message", "Authentication failed")
            raise AuthError(message, error_data.get("code"))

        return response.json()

    def login(self, email: str, password: str) -> AuthTokens:
        """Login with email and password."""
        try:
            result = self._firebase_request(
                "accounts:signInWithPassword",
                {
                    "email": email,
                    "password": password,
                    "returnSecureToken": True,
                },
            )

            expires_in = int(result.get("expiresIn", 3600))
            tokens = AuthTokens(
                id_token=result["idToken"],
                refresh_token=result["refreshToken"],
                user_id=result["localId"],
                email=result["email"],
                expires_at=time.time() + expires_in,
            )

            self._tokens = tokens
            self._save_tokens(tokens)
            return tokens

        except requests.exceptions.RequestException as e:
            raise AuthError(f"Network error: {e}")

    def logout(self) -> None:
        """Logout and clear stored tokens."""
        self._clear_tokens()

    def refresh_token(self) -> AuthTokens | None:
        """Refresh the ID token using the refresh token."""
        if not self._tokens or not self._tokens.refresh_token:
            return None

        try:
            url = f"{FIREBASE_REFRESH_URL}?key={self.api_key}"
            response = requests.post(
                url,
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": self._tokens.refresh_token,
                },
                timeout=30,
            )

            if response.status_code != 200:
                self._clear_tokens()
                return None

            result = response.json()
            expires_in = int(result.get("expires_in", 3600))

            tokens = AuthTokens(
                id_token=result["id_token"],
                refresh_token=result["refresh_token"],
                user_id=result["user_id"],
                email=self._tokens.email,
                expires_at=time.time() + expires_in,
            )

            self._tokens = tokens
            self._save_tokens(tokens)
            return tokens

        except requests.exceptions.RequestException:
            return None

    def get_valid_token(self) -> str | None:
        """Get a valid ID token, refreshing if necessary."""
        if not self._tokens:
            return None

        if self._tokens.is_expired:
            refreshed = self.refresh_token()
            if not refreshed:
                return None
            return refreshed.id_token

        return self._tokens.id_token

    @property
    def is_logged_in(self) -> bool:
        """Check if user is logged in with valid tokens."""
        return self.get_valid_token() is not None

    @property
    def current_user(self) -> dict | None:
        """Get current user info."""
        if not self._tokens:
            return None
        return {
            "user_id": self._tokens.user_id,
            "email": self._tokens.email,
        }

    @property
    def user_id(self) -> str | None:
        """Get current user ID."""
        return self._tokens.user_id if self._tokens else None

    def register(self, email: str, password: str) -> AuthTokens:
        """Register a new account with email and password."""
        try:
            result = self._firebase_request(
                "accounts:signUp",
                {
                    "email": email,
                    "password": password,
                    "returnSecureToken": True,
                },
            )

            expires_in = int(result.get("expiresIn", 3600))
            tokens = AuthTokens(
                id_token=result["idToken"],
                refresh_token=result["refreshToken"],
                user_id=result["localId"],
                email=result["email"],
                expires_at=time.time() + expires_in,
            )

            self._tokens = tokens
            self._save_tokens(tokens)
            return tokens

        except requests.exceptions.RequestException as e:
            raise AuthError(f"Network error: {e}")

    def send_password_reset(self, email: str) -> None:
        """Send a password reset email."""
        try:
            self._firebase_request(
                "accounts:sendOobCode",
                {
                    "requestType": "PASSWORD_RESET",
                    "email": email,
                },
            )
        except requests.exceptions.RequestException as e:
            raise AuthError(f"Network error: {e}")


# Global auth instance
_auth: FirebaseAuth | None = None


def get_auth() -> FirebaseAuth:
    """Get the global Firebase auth instance."""
    global _auth
    if _auth is None:
        _auth = FirebaseAuth()
    return _auth
