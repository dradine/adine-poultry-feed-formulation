#!/usr/bin/env python3
"""Real JWT + PostgREST + Storage API smoke test for a clean local Supabase stack.

Creates disposable users/tenants/lots, exercises actual HTTP authorization, then
removes every fixture. No production credentials or network services are used.
"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


def local_supabase_env() -> dict[str, str]:
    output = subprocess.check_output(
        ["supabase", "status", "-o", "env"], text=True
    )
    values = dict(os.environ)
    for line in output.splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        key, raw = line.split("=", 1)
        parsed = shlex.split(raw)
        if parsed:
            values[key.strip()] = parsed[0]
    required = ("API_URL", "ANON_KEY", "SERVICE_ROLE_KEY")
    missing = [key for key in required if not values.get(key)]
    if missing:
        raise RuntimeError(f"Missing local Supabase status values: {missing}")
    return values


ENV = local_supabase_env()
BASE = ENV["API_URL"].rstrip("/")
ANON = ENV["ANON_KEY"]
SERVICE = ENV["SERVICE_ROLE_KEY"]
RUN = uuid.uuid4().hex[:10]
PDF = b"%PDF-1.4\n% Adineh Stage 6 disposable HTTP test\n%%EOF\n"


def http(method: str, path: str, *, key: str, token: str | None = None,
         body=None, raw: bytes | None = None, headers: dict | None = None):
    url = BASE + path
    request_headers = {"apikey": key, "Authorization": f"Bearer {token or key}"}
    data = raw
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    if headers:
        request_headers.update(headers)
    req = Request(url, data=data, headers=request_headers, method=method)
    try:
        with urlopen(req, timeout=20) as response:
            payload = response.read()
            return response.status, payload
    except HTTPError as exc:
        return exc.code, exc.read()
    except URLError as exc:
        raise RuntimeError(f"Local Supabase HTTP request failed: {method} {path}: {exc}") from exc


def decode(payload: bytes):
    if not payload:
        return None
    try:
        return json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return payload


def expect_ok(result, label: str, accepted=(200, 201, 204)):
    status, payload = result
    if status not in accepted:
        raise AssertionError(f"{label}: expected {accepted}, got {status}: {payload[:800]!r}")
    return decode(payload)


def expect_denied(result, label: str):
    status, payload = result
    if status < 400 or status >= 500:
        raise AssertionError(f"{label}: expected a 4xx denial, got {status}: {payload[:800]!r}")


def create_user(email: str, password: str) -> str:
    result = http(
        "POST", "/auth/v1/admin/users", key=SERVICE,
        body={"email": email, "password": password, "email_confirm": True,
              "user_metadata": {"purpose": "disposable-stage6-e2e"}},
    )
    user = expect_ok(result, "create auth user")
    return user["id"]


def sign_in(email: str, password: str) -> str:
    result = http(
        "POST", "/auth/v1/token?grant_type=password", key=ANON,
        body={"email": email, "password": password},
    )
    session = expect_ok(result, "password sign-in")
    if not session.get("access_token"):
        raise AssertionError("Auth response did not contain an access_token")
    return session["access_token"]


def rest_insert(table: str, value: dict):
    result = http(
        "POST", f"/rest/v1/{table}", key=SERVICE, body=value,
        headers={"Prefer": "return=representation"},
    )
    rows = expect_ok(result, f"insert {table}")
    if not isinstance(rows, list) or not rows:
        raise AssertionError(f"insert {table} did not return a row: {rows!r}")
    return rows[0]


def rest_delete(table: str, filter_query: str):
    return http("DELETE", f"/rest/v1/{table}?{filter_query}", key=SERVICE)


def main():
    users: list[str] = []
    tenants: list[str] = []
    object_paths: list[str] = []
    service_token = SERVICE
    try:
        accounts = []
        for role in ("owner_a", "viewer_a", "owner_b"):
            email = f"stage6-{role}-{RUN}@example.invalid"
            password = f"QA-{uuid.uuid4().hex}-{uuid.uuid4().hex}!"
            user_id = create_user(email, password)
            users.append(user_id)
            token = sign_in(email, password)
            accounts.append({"role": role, "id": user_id, "token": token})

        owner_a, viewer_a, owner_b = accounts
        tenant_a = rest_insert("tenants", {"tenant_name": f"Stage6 HTTP A {RUN}"})["tenant_id"]
        tenants.append(tenant_a)
        tenant_b = rest_insert("tenants", {"tenant_name": f"Stage6 HTTP B {RUN}"})["tenant_id"]
        tenants.append(tenant_b)

        for tenant_id, account, role in (
            (tenant_a, owner_a, "owner"),
            (tenant_a, viewer_a, "viewer"),
            (tenant_b, owner_b, "owner"),
        ):
            rest_insert("tenant_memberships", {
                "tenant_id": tenant_id, "user_id": account["id"],
                "role": role, "is_active": True,
            })

        lot_a = rest_insert("ingredient_lots", {
            "tenant_id": tenant_a, "ingredient_id": "MAIZE_GRAIN",
            "lot_code": f"STAGE6-A-{RUN}", "status": "unverified",
        })["lot_id"]
        lot_b = rest_insert("ingredient_lots", {
            "tenant_id": tenant_b, "ingredient_id": "MAIZE_GRAIN",
            "lot_code": f"STAGE6-B-{RUN}", "status": "unverified",
        })["lot_id"]

        # Actual signed JWTs must only see their own tenant's lot.
        for account, expected_tenant, expected_lot in (
            (owner_a, tenant_a, lot_a), (owner_b, tenant_b, lot_b)
        ):
            status, payload = http(
                "GET", "/rest/v1/ingredient_lots?select=tenant_id,lot_id,lot_code",
                key=ANON, token=account["token"],
            )
            rows = expect_ok((status, payload), "tenant-scoped lot read")
            if {row["tenant_id"] for row in rows} != {expected_tenant}:
                raise AssertionError(f"{account['role']} saw another tenant's rows: {rows!r}")
            if {row["lot_id"] for row in rows} != {expected_lot}:
                raise AssertionError(f"{account['role']} did not see exactly its own lot: {rows!r}")

        # A real user JWT from tenant A cannot create or mutate tenant B records.
        expect_denied(http(
            "POST", "/rest/v1/ingredient_lots", key=ANON, token=owner_a["token"],
            body={"tenant_id": tenant_b, "ingredient_id": "MAIZE_GRAIN",
                  "lot_code": f"FORBIDDEN-{RUN}", "status": "unverified"},
        ), "cross-tenant lot insert")
        patch = http(
            "PATCH", f"/rest/v1/ingredient_lots?lot_id=eq.{lot_b}",
            key=ANON, token=owner_a["token"],
            body={"supplier_name": "unauthorized-cross-tenant-update"},
            headers={"Prefer": "return=representation"},
        )
        status, payload = patch
        # Direct authenticated table UPDATE is intentionally not granted: lot writes
        # are backend-only. A privilege-denied 403 is therefore a secure expected
        # outcome; if a future policy grants UPDATE, RLS must still filter cross-tenant
        # rows and return no representation.
        if status == 403:
            denied = decode(payload)
            if not isinstance(denied, dict) or denied.get("code") != "42501":
                raise AssertionError(f"cross-tenant lot update failed for an unexpected reason: {status} {payload[:800]!r}")
        elif status not in (200, 204) or decode(payload) not in ([], None):
            raise AssertionError(f"cross-tenant lot update was not filtered: {status} {payload[:800]!r}")

        # Private Storage API: owner upload, member read, and cross-tenant/role denials.
        path_a = f"{tenant_a}/{lot_a}/owner-{RUN}.pdf"
        path_b = f"{tenant_b}/{lot_b}/owner-{RUN}.pdf"
        object_paths.extend((path_a, path_b))
        expect_ok(http(
            "POST", f"/storage/v1/object/ingredient-coa/{path_a}",
            key=ANON, token=owner_a["token"], raw=PDF,
            headers={"Content-Type": "application/pdf", "x-upsert": "false"},
        ), "owner A COA upload")
        expect_ok(http(
            "POST", f"/storage/v1/object/ingredient-coa/{path_b}",
            key=ANON, token=owner_b["token"], raw=PDF,
            headers={"Content-Type": "application/pdf", "x-upsert": "false"},
        ), "owner B COA upload")

        expect_denied(http(
            "POST", f"/storage/v1/object/ingredient-coa/{tenant_a}/{lot_a}/viewer-{RUN}.pdf",
            key=ANON, token=viewer_a["token"], raw=PDF,
            headers={"Content-Type": "application/pdf", "x-upsert": "false"},
        ), "viewer COA upload")
        expect_denied(http(
            "POST", f"/storage/v1/object/ingredient-coa/{tenant_b}/{lot_b}/cross-{RUN}.pdf",
            key=ANON, token=owner_a["token"], raw=PDF,
            headers={"Content-Type": "application/pdf", "x-upsert": "false"},
        ), "cross-tenant COA upload")

        expect_ok(http(
            "GET", f"/storage/v1/object/authenticated/ingredient-coa/{path_a}",
            key=ANON, token=viewer_a["token"],
        ), "same-tenant member COA download")
        expect_ok(http(
            "GET", f"/storage/v1/object/authenticated/ingredient-coa/{path_b}",
            key=ANON, token=owner_b["token"],
        ), "tenant B COA download")
        expect_denied(http(
            "GET", f"/storage/v1/object/authenticated/ingredient-coa/{path_a}",
            key=ANON, token=owner_b["token"],
        ), "cross-tenant COA download")

        print("PASS: three real local Auth users and JWTs created and signed in")
        print("PASS: PostgREST lot reads and writes remained tenant-scoped")
        print("PASS: private Storage API upload/download and role/tenant denials")
    finally:
        # Cleanup uses the service key and Storage API, never direct SQL DELETE on storage.objects.
        if object_paths:
            http(
                "DELETE", "/storage/v1/object/ingredient-coa", key=SERVICE,
                body={"prefixes": object_paths},
            )
        for tenant_id in tenants:
            rest_delete("ingredient_lots", f"tenant_id=eq.{tenant_id}")
            rest_delete("tenant_memberships", f"tenant_id=eq.{tenant_id}")
            rest_delete("tenants", f"tenant_id=eq.{tenant_id}")
        for user_id in users:
            http("DELETE", f"/auth/v1/admin/users/{user_id}", key=SERVICE)


if __name__ == "__main__":
    main()
