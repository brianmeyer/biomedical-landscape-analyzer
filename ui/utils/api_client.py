"""Shared API client for all UI components.

Provides centralized API communication with:
- Consistent error handling
- Automatic retries
- Response parsing
- Session management
"""

import streamlit as st
import requests
from typing import Dict, Any, Optional, List
from datetime import datetime
import time


class APIClient:
    """Centralized API client for FastAPI backend."""

    def __init__(self, base_url: str = "http://localhost:8000"):
        """Initialize API client.

        Args:
            base_url: Base URL for API endpoints
        """
        self.base_url = base_url
        self.timeout = 30
        self.max_retries = 3
        self.retry_delay = 1

    def _make_request(
        self,
        endpoint: str,
        method: str = "GET",
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        show_error: bool = True
    ) -> Optional[Dict[str, Any]]:
        """Make HTTP request with error handling and retries.

        Args:
            endpoint: API endpoint (e.g., "/api/research/sessions")
            method: HTTP method (GET, POST, PUT, DELETE)
            data: Request body for POST/PUT
            params: Query parameters
            show_error: Whether to show error in UI

        Returns:
            Response JSON or None if error
        """
        url = f"{self.base_url}{endpoint}"

        for attempt in range(self.max_retries):
            try:
                if method == "GET":
                    response = requests.get(url, params=params, timeout=self.timeout)
                elif method == "POST":
                    response = requests.post(url, json=data, params=params, timeout=self.timeout)
                elif method == "PUT":
                    response = requests.put(url, json=data, params=params, timeout=self.timeout)
                elif method == "DELETE":
                    response = requests.delete(url, params=params, timeout=self.timeout)
                else:
                    if show_error:
                        st.error(f"Unsupported HTTP method: {method}")
                    return None

                # Success
                if response.status_code == 200:
                    return response.json()

                # Client/Server error
                if show_error:
                    st.error(f"API error ({response.status_code}): {response.text}")
                return None

            except requests.exceptions.ConnectionError:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue

                if show_error:
                    st.error("❌ Cannot connect to API. Is the server running?")
                return None

            except requests.exceptions.Timeout:
                if show_error:
                    st.error("⏱️ Request timed out. Please try again.")
                return None

            except Exception as e:
                if show_error:
                    st.error(f"Unexpected error: {str(e)}")
                return None

        return None

    # Session Management
    def create_session(self, title: str, description: str = "") -> Optional[Dict[str, Any]]:
        """Create new research session."""
        return self._make_request(
            "/api/research/sessions",
            method="POST",
            data={"title": title, "description": description}
        )

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session details."""
        return self._make_request(f"/api/research/sessions/{session_id}")

    def update_session(self, session_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update session data."""
        return self._make_request(
            f"/api/research/sessions/{session_id}",
            method="PUT",
            data=data
        )

    def delete_session(self, session_id: str) -> bool:
        """Delete session."""
        result = self._make_request(
            f"/api/research/sessions/{session_id}",
            method="DELETE"
        )
        return result is not None

    # Requirements Refinement
    def start_refinement(
        self,
        session_id: str,
        initial_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Start expert advisory refinement."""
        return self._make_request(
            f"/api/research/sessions/{session_id}/refine-requirements",
            method="POST",
            data=initial_data
        )

    def continue_refinement(
        self,
        session_id: str,
        user_response: str
    ) -> Optional[Dict[str, Any]]:
        """Continue refinement conversation."""
        return self._make_request(
            f"/api/research/sessions/{session_id}/refine-requirements",
            method="POST",
            data={"user_response": user_response}
        )

    def finalize_requirements(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Finalize research requirements."""
        return self._make_request(
            f"/api/research/sessions/{session_id}/finalize-requirements",
            method="POST"
        )

    # Literature Search
    def search_pubmed(
        self,
        session_id: str,
        criteria: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Execute PubMed search."""
        return self._make_request(
            "/api/search/pubmed",
            method="POST",
            data={
                "session_id": session_id,
                "criteria": criteria
            }
        )

    def get_search_results(
        self,
        session_id: str,
        limit: int = 100
    ) -> Optional[List[Dict[str, Any]]]:
        """Get search results for session."""
        result = self._make_request(
            f"/api/search/results/{session_id}",
            params={"limit": limit}
        )
        return result.get("results", []) if result else []

    def get_papers(self, session_id: str) -> Optional[List[Dict[str, Any]]]:
        """Get all papers for session."""
        result = self._make_request(f"/api/research/sessions/{session_id}/papers")
        return result.get("papers", []) if result else []

    # Chat
    def send_message(
        self,
        session_id: str,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """Send chat message to orchestrator."""
        response = self._make_request(
            f"/chat/{session_id}",
            method="POST",
            data={
                "message": message,
                "context": context or {}
            }
        )
        return response.get("response") if response else None

    def get_chat_history(
        self,
        session_id: str,
        limit: int = 50
    ) -> Optional[List[Dict[str, Any]]]:
        """Get chat message history."""
        result = self._make_request(
            f"/api/chat/sessions/{session_id}/messages",
            params={"limit": limit}
        )
        return result.get("messages", []) if result else []

    # Health Check
    def health_check(self) -> bool:
        """Check if API is healthy."""
        result = self._make_request("/health", show_error=False)
        return result is not None

    def get_status(self) -> Optional[Dict[str, Any]]:
        """Get system status."""
        return self._make_request("/status")


# Global singleton instance
_api_client: Optional[APIClient] = None


def get_api_client() -> APIClient:
    """Get or create global API client instance."""
    global _api_client
    if _api_client is None:
        _api_client = APIClient()
    return _api_client
