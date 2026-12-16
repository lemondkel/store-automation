#!/usr/bin/env python3
"""Register an iOS bundle ID and, when the key allows it, an App Store Connect app.

The Apple key stays at ~/.config/store-automation/AuthKey_2DY7HLKLA7.p8.
This script prints ids and API errors only.
"""

from __future__ import annotations

import argparse
import base64
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

KEY_ID = "2DY7HLKLA7"
ISSUER_ID = "de53aed9-b8f2-4e2b-86d0-6655030e9182"
KEY_PATH = Path.home() / ".config/store-automation/AuthKey_2DY7HLKLA7.p8"
API = "https://api.appstoreconnect.apple.com"


def b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def apple_token(key) -> str:
    now = int(time.time())
    header = {"alg": "ES256", "kid": KEY_ID, "typ": "JWT"}
    payload = {
        "iss": ISSUER_ID,
        "iat": now,
        "exp": now + 600,
        "aud": "appstoreconnect-v1",
    }
    signing = (
        b64(json.dumps(header, separators=(",", ":")).encode())
        + "."
        + b64(json.dumps(payload, separators=(",", ":")).encode())
    )
    der = key.sign(signing.encode(), ec.ECDSA(hashes.SHA256()))
    r_value, s_value = decode_dss_signature(der)
    return signing + "." + b64(r_value.to_bytes(32, "big") + s_value.to_bytes(32, "big"))


class Apple:
    def __init__(self, key):
        self.key = key

    def call(self, method: str, path: str, body: dict | None = None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(API + path, data=data, method=method)
        request.add_header("Authorization", "Bearer " + apple_token(self.key))
        if body is not None:
            request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=40) as response:
                raw = response.read().decode()
                return response.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as error:
            raw = error.read().decode()
            details = []
            try:
                for item in json.loads(raw).get("errors") or []:
                    details.append(
                        f"{item.get('status')} {item.get('code')} {item.get('detail')}"
                    )
            except json.JSONDecodeError:
                details.append(raw[:400])
            return error.code, details


def ensure_bundle(apple: Apple, bundle_id: str, bundle_name: str) -> str:
    query = urllib.parse.urlencode({"filter[identifier]": bundle_id})
    status, payload = apple.call("GET", f"/v1/bundleIds?{query}")
    if status != 200 or not isinstance(payload, dict):
        raise SystemExit(f"bundle lookup failed: {payload}")
    rows = payload.get("data") or []
    if rows:
        print(f"bundle_exists {rows[0]['id']} {bundle_id}")
        return rows[0]["id"]
    status, created = apple.call(
        "POST",
        "/v1/bundleIds",
        {
            "data": {
                "type": "bundleIds",
                "attributes": {
                    "identifier": bundle_id,
                    "name": bundle_name,
                    "platform": "IOS",
                },
            }
        },
    )
    if status != 201 or not isinstance(created, dict):
        raise SystemExit(f"bundle create failed: {created}")
    print(f"bundle_created {created['data']['id']} {bundle_id}")
    return created["data"]["id"]


def ensure_app(apple: Apple, bundle_id: str, name: str, sku: str, locale: str):
    query = urllib.parse.urlencode({"filter[bundleId]": bundle_id})
    status, payload = apple.call("GET", f"/v1/apps?{query}")
    if status != 200 or not isinstance(payload, dict):
        raise SystemExit(f"app lookup failed: {payload}")
    rows = payload.get("data") or []
    if rows:
        app = rows[0]
        print(f"app_exists {app['id']} {app['attributes'].get('name')}")
        return app
    status, created = apple.call(
        "POST",
        "/v1/apps",
        {
            "data": {
                "type": "apps",
                "attributes": {
                    "bundleId": bundle_id,
                    "name": name,
                    "primaryLocale": locale,
                    "sku": sku,
                },
            }
        },
    )
    if status == 403:
        print("app_create_forbidden")
        print("This API key can register bundle IDs and update apps. It cannot create an App Store Connect app record.")
        return None
    if status != 201 or not isinstance(created, dict):
        raise SystemExit(f"app create failed: {created}")
    app = created["data"]
    print(f"app_created {app['id']} {app['attributes'].get('name')}")
    return app


def set_privacy(apple: Apple, app_id: str, locale: str, privacy_url: str) -> None:
    status, infos = apple.call("GET", f"/v1/apps/{app_id}/appInfos")
    if status != 200 or not isinstance(infos, dict):
        raise SystemExit(f"app info lookup failed: {infos}")
    for info in infos.get("data") or []:
        status, locs = apple.call(
            "GET", f"/v1/appInfos/{info['id']}/appInfoLocalizations"
        )
        if status != 200 or not isinstance(locs, dict):
            raise SystemExit(f"localization lookup failed: {locs}")
        for loc in locs.get("data") or []:
            if (loc.get("attributes") or {}).get("locale") != locale:
                continue
            status, patched = apple.call(
                "PATCH",
                f"/v1/appInfoLocalizations/{loc['id']}",
                {
                    "data": {
                        "type": "appInfoLocalizations",
                        "id": loc["id"],
                        "attributes": {"privacyPolicyUrl": privacy_url},
                    }
                },
            )
            if status not in (200, 201) or not isinstance(patched, dict):
                raise SystemExit(f"privacy update failed: {patched}")
            print(f"privacy_set {privacy_url}")
            return
    print(f"privacy_locale_missing {locale}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--bundle-id", required=True)
    parser.add_argument("--bundle-name", required=True, help="ASCII name for the identifier record")
    parser.add_argument("--sku", required=True)
    parser.add_argument("--privacy-url", required=True)
    parser.add_argument("--locale", default="ko")
    args = parser.parse_args()
    if not args.bundle_name.isascii():
        raise SystemExit("bundle-name must be ASCII. The store name can be Korean.")
    if not KEY_PATH.is_file():
        raise SystemExit(f"missing Apple key at {KEY_PATH}")
    key = serialization.load_pem_private_key(KEY_PATH.read_bytes(), password=None)
    apple = Apple(key)
    ensure_bundle(apple, args.bundle_id, args.bundle_name)
    app = ensure_app(apple, args.bundle_id, args.name, args.sku, args.locale)
    if app is None:
        return
    set_privacy(apple, app["id"], args.locale, args.privacy_url)


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
