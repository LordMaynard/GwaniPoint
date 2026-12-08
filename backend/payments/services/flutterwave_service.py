
"""
Flutterwave gateway communication for GWANI POINT.

This module handles authenticated HTTP communication with
Flutterwave. Payment business rules remain in separate services.
"""

import httpx

from django.conf import settings


REQUEST_TIMEOUT_SECONDS = 30.0


class FlutterwaveError(Exception):
    """Base exception for Flutterwave integration errors."""


class FlutterwaveConfigurationError(FlutterwaveError):
    """Raised when Flutterwave credentials are not configured."""


class FlutterwaveAPIError(FlutterwaveError):
    """Raised when Flutterwave returns an unsuccessful response."""


def get_flutterwave_configuration():
    """Return the configured Flutterwave API settings."""

    secret_key = settings.FLUTTERWAVE_SECRET_KEY
    base_url = settings.FLUTTERWAVE_BASE_URL

    if not secret_key:
        raise FlutterwaveConfigurationError(
            "Flutterwave secret key is not configured."
        )

    if not base_url:
        raise FlutterwaveConfigurationError(
            "Flutterwave API base URL is not configured."
        )

    return {
        "secret_key": secret_key,
        "base_url": base_url.rstrip("/"),
    }


def flutterwave_request(
    *,
    method,
    endpoint,
    payload=None,
    params=None,
):
    """
    Send an authenticated request to Flutterwave.

    Args:
        method: HTTP method, such as GET or POST.
        endpoint: API endpoint relative to the configured base URL.
        payload: Optional JSON request body.
        params: Optional URL query parameters.

    Returns:
        The decoded JSON response from Flutterwave.
    """

    configuration = get_flutterwave_configuration()

    url = (
        f"{configuration['base_url']}/"
        f"{endpoint.lstrip('/')}"
    )

    headers = {
        "Authorization": (
            f"Bearer {configuration['secret_key']}"
        ),
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    try:
        response = httpx.request(
            method=method.upper(),
            url=url,
            headers=headers,
            json=payload,
            params=params,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

        response.raise_for_status()

    except httpx.TimeoutException as exc:
        raise FlutterwaveAPIError(
            "Flutterwave request timed out."
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise FlutterwaveAPIError(
            f"Flutterwave returned HTTP {exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise FlutterwaveAPIError(
            "Could not connect to Flutterwave."
        ) from exc

    try:
        data = response.json()

    except ValueError as exc:
        raise FlutterwaveAPIError(
            "Flutterwave returned an invalid JSON response."
        ) from exc

    if not isinstance(data, dict):
        raise FlutterwaveAPIError(
            "Flutterwave returned an unexpected response format."
        )

    if data.get("status") != "success":
        message = data.get(
            "message",
            "Flutterwave could not complete the request.",
        )

        raise FlutterwaveAPIError(str(message))

    return data
