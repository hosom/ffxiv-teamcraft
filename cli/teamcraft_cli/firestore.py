"""Firestore client for Teamcraft data sync."""

import time
from typing import Any

import requests

from .auth import get_auth, FIREBASE_CONFIG

# Firestore REST API base URL
FIRESTORE_BASE = f"https://firestore.googleapis.com/v1/projects/{FIREBASE_CONFIG['projectId']}/databases/(default)/documents"


class FirestoreError(Exception):
    """Firestore operation error."""
    pass


class FirestoreClient:
    """Firestore REST API client."""

    def __init__(self):
        self.auth = get_auth()
        self.project_id = FIREBASE_CONFIG["projectId"]

    def _get_headers(self) -> dict:
        """Get request headers with auth token."""
        token = self.auth.get_valid_token()
        if not token:
            raise FirestoreError("Not authenticated. Please login first.")
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    def _parse_value(self, value: dict) -> Any:
        """Parse a Firestore value to Python type."""
        if "stringValue" in value:
            return value["stringValue"]
        elif "integerValue" in value:
            return int(value["integerValue"])
        elif "doubleValue" in value:
            return float(value["doubleValue"])
        elif "booleanValue" in value:
            return value["booleanValue"]
        elif "nullValue" in value:
            return None
        elif "timestampValue" in value:
            return value["timestampValue"]
        elif "arrayValue" in value:
            return [self._parse_value(v) for v in value["arrayValue"].get("values", [])]
        elif "mapValue" in value:
            return self._parse_document(value["mapValue"].get("fields", {}))
        else:
            return value

    def _parse_document(self, fields: dict) -> dict:
        """Parse Firestore document fields to Python dict."""
        return {key: self._parse_value(value) for key, value in fields.items()}

    def _to_firestore_value(self, value: Any) -> dict:
        """Convert Python value to Firestore value format."""
        if value is None:
            return {"nullValue": None}
        elif isinstance(value, bool):
            return {"booleanValue": value}
        elif isinstance(value, int):
            return {"integerValue": str(value)}
        elif isinstance(value, float):
            return {"doubleValue": value}
        elif isinstance(value, str):
            return {"stringValue": value}
        elif isinstance(value, list):
            return {"arrayValue": {"values": [self._to_firestore_value(v) for v in value]}}
        elif isinstance(value, dict):
            return {"mapValue": {"fields": self._to_firestore_fields(value)}}
        else:
            return {"stringValue": str(value)}

    def _to_firestore_fields(self, data: dict) -> dict:
        """Convert Python dict to Firestore fields format."""
        return {key: self._to_firestore_value(value) for key, value in data.items()}

    def get_document(self, collection: str, doc_id: str) -> dict | None:
        """Get a document from Firestore."""
        url = f"{FIRESTORE_BASE}/{collection}/{doc_id}"

        try:
            response = requests.get(url, headers=self._get_headers(), timeout=30)
            if response.status_code == 404:
                return None
            response.raise_for_status()

            data = response.json()
            result = self._parse_document(data.get("fields", {}))
            result["$key"] = doc_id
            return result

        except requests.exceptions.RequestException as e:
            raise FirestoreError(f"Failed to get document: {e}")

    def get_user_lists(self) -> list[dict]:
        """Get all lists owned by the current user."""
        user_id = self.auth.user_id
        if not user_id:
            raise FirestoreError("Not authenticated")

        # Query lists where authorId matches current user
        url = f"{FIRESTORE_BASE}:runQuery"
        query = {
            "structuredQuery": {
                "from": [{"collectionId": "lists"}],
                "where": {
                    "fieldFilter": {
                        "field": {"fieldPath": "authorId"},
                        "op": "EQUAL",
                        "value": {"stringValue": user_id},
                    }
                },
                "orderBy": [
                    {"field": {"fieldPath": "createdAt"}, "direction": "DESCENDING"}
                ],
                "limit": 100,
            }
        }

        try:
            response = requests.post(
                url, headers=self._get_headers(), json=query, timeout=30
            )
            response.raise_for_status()

            results = []
            for item in response.json():
                if "document" in item:
                    doc = item["document"]
                    # Extract document ID from name
                    doc_id = doc["name"].split("/")[-1]
                    parsed = self._parse_document(doc.get("fields", {}))
                    parsed["$key"] = doc_id
                    results.append(parsed)

            return results

        except requests.exceptions.RequestException as e:
            raise FirestoreError(f"Failed to get lists: {e}")

    def create_list(self, list_data: dict) -> str:
        """Create a new list in Firestore. Returns the document ID."""
        user_id = self.auth.user_id
        if not user_id:
            raise FirestoreError("Not authenticated")

        # Add required fields
        list_data["authorId"] = user_id
        list_data["createdAt"] = {"seconds": int(time.time()), "nanoseconds": 0}

        url = f"{FIRESTORE_BASE}/lists"

        try:
            response = requests.post(
                url,
                headers=self._get_headers(),
                json={"fields": self._to_firestore_fields(list_data)},
                timeout=30,
            )
            response.raise_for_status()

            # Extract document ID from response
            doc_name = response.json().get("name", "")
            doc_id = doc_name.split("/")[-1]
            return doc_id

        except requests.exceptions.RequestException as e:
            raise FirestoreError(f"Failed to create list: {e}")

    def update_list(self, list_id: str, list_data: dict) -> None:
        """Update an existing list in Firestore."""
        url = f"{FIRESTORE_BASE}/lists/{list_id}"

        try:
            response = requests.patch(
                url,
                headers=self._get_headers(),
                json={"fields": self._to_firestore_fields(list_data)},
                timeout=30,
            )
            response.raise_for_status()

        except requests.exceptions.RequestException as e:
            raise FirestoreError(f"Failed to update list: {e}")

    def delete_list(self, list_id: str) -> None:
        """Delete a list from Firestore."""
        url = f"{FIRESTORE_BASE}/lists/{list_id}"

        try:
            response = requests.delete(url, headers=self._get_headers(), timeout=30)
            response.raise_for_status()

        except requests.exceptions.RequestException as e:
            raise FirestoreError(f"Failed to delete list: {e}")

    def get_user_profile(self) -> dict | None:
        """Get the current user's Teamcraft profile."""
        user_id = self.auth.user_id
        if not user_id:
            return None

        return self.get_document("users", user_id)


# Global Firestore client instance
_firestore: FirestoreClient | None = None


def get_firestore() -> FirestoreClient:
    """Get the global Firestore client instance."""
    global _firestore
    if _firestore is None:
        _firestore = FirestoreClient()
    return _firestore
