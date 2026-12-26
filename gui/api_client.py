"""Reusable HTTP client for the Complaint Management System REST API.

All communication with the backend goes through ApiClient. The client:
- sends JSON requests to the REST API,
- attaches the Bearer token on protected endpoints,
- turns HTTP errors, invalid responses and connection problems
  into a single ApiError exception with a readable message.
"""

import requests

from config import BASE_URL, REQUEST_TIMEOUT


class ApiError(Exception):
    """Raised whenever an API call fails.

    status is the HTTP status code, or None when the server
    could not be reached at all.
    """

    def __init__(self, message, status=None):
        super().__init__(message)
        self.message = message
        self.status = status


class ApiClient:
    """Thin wrapper around `requests` that handles JSON and auth tokens."""

    def __init__(self, base_url=BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.token = None

    def set_token(self, token):
        self.token = token

    def clear_token(self):
        self.token = None

    def get(self, path, params=None):
        return self._request("GET", path, params=params)

    def post(self, path, json_body=None):
        return self._request("POST", path, json_body=json_body)

    def put(self, path, json_body=None):
        return self._request("PUT", path, json_body=json_body)

    def patch(self, path, json_body=None):
        return self._request("PATCH", path, json_body=json_body)

    def _headers(self):
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(self, method, path, params=None, json_body=None):
        url = self.base_url + path

        try:
            response = requests.request(
                method,
                url,
                params=params,
                json=json_body,
                headers=self._headers(),
                timeout=REQUEST_TIMEOUT,
            )
        except requests.exceptions.Timeout:
            raise ApiError(  "The request to {url} timed out." .format(url=url))
        except requests.exceptions.RequestException:
            raise ApiError(
                  "Cannot connect to the server at {url}. " .format(url=self.base_url)
                +   "Make sure the backend is running (python src/main.py)." 
            )

        # 204 No Content has no body.
        if response.status_code == 204:
            return None

        # Success and error bodies are both JSON in normal operation.
        try:
            data = response.json()
        except ValueError:
            data = None

        if not response.ok:
            message = None
            if isinstance(data, dict):
                message = data.get("message") or data.get("error")
            raise ApiError(
                message or   "Request failed with HTTP {code}." .format(
                        code=response.status_code),
                status=response.status_code,
            )

        if data is None:
            raise ApiError(  "The server returned an invalid response." )

        return data
