"""
jevguard.providers - Provider definitions and wire adapters for Decision APIs.
Supports TypeSafe AI (Jev), Google Gemini Decisions API, and SubQ Snap.
"""

import os
import urllib.parse
from dataclasses import dataclass
from typing import Any, Dict, Tuple


@dataclass(frozen=True)
class ProviderSpec:
    name: str
    default_endpoint: str
    default_model: str
    env_vars: Tuple[str, ...]
    auth_header: str
    auth_prefix: str
    context_field: str


PROVIDERS: Dict[str, ProviderSpec] = {
    "typesafe": ProviderSpec(
        name="typesafe",
        default_endpoint="https://api.typesafe.ai/v1/systemone",
        default_model="jev-latest",
        env_vars=("TYPESAFE_API_KEY", "JEVGUARD_API_KEY"),
        auth_header="Authorization",
        auth_prefix="Bearer ",
        context_field="state",
    ),
    "gemini": ProviderSpec(
        name="gemini",
        default_endpoint="https://generativelanguage.googleapis.com/v1beta/decisions",
        default_model="gemini-decision-1",
        env_vars=("GEMINI_API_KEY", "GOOGLE_API_KEY", "JEVGUARD_API_KEY"),
        auth_header="x-goog-api-key",
        auth_prefix="",
        context_field="input",
    ),
    "subq": ProviderSpec(
        name="subq",
        default_endpoint="https://api.subq.ai/v1/systemone",
        default_model="subq-snap-1.3",
        env_vars=("SUBQ_API_KEY", "JEVGUARD_API_KEY"),
        auth_header="Authorization",
        auth_prefix="Bearer ",
        context_field="state",
    ),
}

AUTHORIZED_HOSTNAMES = {
    "api.typesafe.ai",
    "typesafe.ai",
    "generativelanguage.googleapis.com",
    "api.subq.ai",
    "subq.ai",
    "openrouter.ai",
}


def detect_provider(
    provider: str = "auto",
    model: str = "",
    endpoint: str = "",
) -> ProviderSpec:
    """Resolves the target ProviderSpec from an explicit provider name, model prefix, or endpoint host."""
    norm_provider = (provider or "auto").strip().lower()
    if norm_provider != "auto":
        if norm_provider not in PROVIDERS:
            raise ValueError(
                f"Unsupported provider '{provider}'. Expected one of: auto, {', '.join(PROVIDERS.keys())}."
            )
        return PROVIDERS[norm_provider]

    host = ""
    if endpoint:
        try:
            host = (urllib.parse.urlsplit(endpoint.strip()).hostname or "").lower()
        except Exception:
            host = ""

    if host == "generativelanguage.googleapis.com":
        return PROVIDERS["gemini"]
    if host in ("api.subq.ai", "subq.ai"):
        return PROVIDERS["subq"]
    if host in ("api.typesafe.ai", "typesafe.ai"):
        return PROVIDERS["typesafe"]

    norm_model = (model or "").strip().lower()
    if norm_model.startswith("gemini-"):
        return PROVIDERS["gemini"]
    if norm_model.startswith("subq-"):
        return PROVIDERS["subq"]

    return PROVIDERS["typesafe"]


def resolve_api_key(spec: ProviderSpec, explicit_key: str = "") -> str:
    """Returns explicit API key or resolves it from provider-specific environment variables."""
    if explicit_key and explicit_key.strip():
        return explicit_key.strip()
    for var in spec.env_vars:
        val = os.environ.get(var, "").strip()
        if val:
            return val
    return ""


def build_wire_request(
    spec: ProviderSpec,
    canonical_payload: Dict[str, Any],
    api_key: str,
    user_agent: str = "JevGuard-Runtime/2.0",
) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """Adapts canonical payload and auth headers to the target provider's wire format."""
    wire_body: Dict[str, Any] = {
        "model": canonical_payload["model"],
        spec.context_field: canonical_payload.get("state"),
        "questions": canonical_payload["questions"],
    }
    headers = {
        spec.auth_header: f"{spec.auth_prefix}{api_key}",
        "Content-Type": "application/json; charset=utf-8",
        "User-Agent": user_agent,
    }
    return wire_body, headers
