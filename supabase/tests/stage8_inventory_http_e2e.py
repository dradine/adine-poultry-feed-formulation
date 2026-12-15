#!/usr/bin/env python3
"""Real Supabase JWT + FastAPI inventory API end-to-end test on a disposable local stack."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
import os
import shlex
import subprocess
import sys
import time
import threading
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[2]


def local_supabase_env() -> dict[str, str]:
    output = subprocess.check_output(["supabase", "status", "-o", "env"], text=True)
    values = dict(os.environ)
    for line in output.splitlines():
        if "=" not in line or line.lstrip().startswith("#"):
            continue
        key, raw = line.split("=", 1)
        parsed = shlex.split(raw)
        if parsed:
            values[key.strip()] = parsed[0]
    required = ("API_URL", "ANON_KEY", "SERVICE_ROLE_KEY", "JWT_SECRET")
    missing = [key for key in required if not values.get(key)]
    if missing:
        raise RuntimeError(f"Missing local Supabase status values: {missing}")
    return values


ENV = local_supabase_env()
SUPABASE_URL = ENV["API_URL"].rstrip("/")
ANON = ENV["ANON_KEY"]
SERVICE = ENV["SERVICE_ROLE_KEY"]
RUN = uuid.uuid4().hex[:10]
API_BASE = "http://127.0.0.1:8000"


def request(method: str, url: str, *, key: str, token: str | None = None,
            body=None, headers: dict | None = None):
    request_headers = {"apikey": key, "Authorization": f"Bearer {token or key}"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        request_headers["Content-Type"] = "application/json"
    if headers:
        request_headers.update(headers)
    req = Request(url, data=data, headers=request_headers, method=method)
    try:
        with urlopen(req, timeout=25) as response:
            return response.status, response.read()
    except HTTPError as exc:
        return exc.code, exc.read()
    except URLError as exc:
        raise RuntimeError(f"HTTP request failed: {method} {url}: {exc}") from exc


def decode(payload: bytes):
    if not payload:
        return None
    return json.loads(payload.decode("utf-8"))


def expect(result, expected: int, label: str):
    status, payload = result
    if status != expected:
        raise AssertionError(f"{label}: expected HTTP {expected}, got {status}: {payload[:1000]!r}")
    decoded = decode(payload)
    if isinstance(decoded, list) and len(decoded) == 1:
        return decoded[0]
    return decoded


def supabase(method: str, path: str, body=None):
    return request(method, SUPABASE_URL + path, key=SERVICE, body=body,
                   headers={"Prefer": "return=representation"})


def create_user(role: str):
    email = f"stage8-{role}-{RUN}@example.invalid"
    password = f"QA-{uuid.uuid4().hex}-{uuid.uuid4().hex}!"
    user = expect(supabase("POST", "/auth/v1/admin/users", {
        "email": email, "password": password, "email_confirm": True,
        "user_metadata": {"purpose": "disposable-stage8-inventory-e2e"},
    }), 200, f"create {role} user")
    session = expect(request(
        "POST", SUPABASE_URL + "/auth/v1/token?grant_type=password",
        key=ANON, body={"email": email, "password": password},
    ), 200, f"sign in {role}")
    return {"id": user["id"], "token": session["access_token"], "role": role}


def create_tenant(name: str, account: dict, role: str):
    row = expect(supabase("POST", "/rest/v1/tenants", {"tenant_name": name}), 201, "create tenant")
    tenant_id = row["tenant_id"]
    expect(supabase("POST", "/rest/v1/tenant_memberships", {
        "tenant_id": tenant_id, "user_id": account["id"],
        "role": role, "is_active": True,
    }), 201, "create tenant membership")
    return tenant_id


def api(method: str, path: str, account: dict, tenant_id: str, body=None):
    return request(
        method, API_BASE + path, key=ANON, token=account["token"], body=body,
        headers={"X-Tenant-ID": tenant_id},
    )


def main():
    owner_a = create_user("owner-a")
    viewer_a = create_user("viewer-a")
    owner_b = create_user("owner-b")
    tenant_a = create_tenant(f"Stage8 Inventory A {RUN}", owner_a, "owner")
    tenant_b = create_tenant(f"Stage8 Inventory B {RUN}", owner_b, "owner")
    expect(supabase("POST", "/rest/v1/tenant_memberships", {
        "tenant_id": tenant_a, "user_id": viewer_a["id"],
        "role": "viewer", "is_active": True,
    }), 201, "create viewer membership")

    # Fixture lots are isolated to the ephemeral CI database and are never production data.
    lot_a = expect(supabase("POST", "/rest/v1/ingredient_lots", {
        "tenant_id": tenant_a, "ingredient_id": "MAIZE_GRAIN",
        "lot_code": f"STAGE8-A-{RUN}", "status": "verified",
        "coa_review_status": "approved",
        "expiry_date": "2099-12-31",
    }), 201, "create approved lot A")["lot_id"]
    lot_b = expect(supabase("POST", "/rest/v1/ingredient_lots", {
        "tenant_id": tenant_b, "ingredient_id": "MAIZE_GRAIN",
        "lot_code": f"STAGE8-B-{RUN}", "status": "verified",
        "coa_review_status": "approved",
        "expiry_date": "2099-12-31",
    }), 201, "create approved lot B")["lot_id"]

    backend_env = dict(ENV)
    backend_env.update({
        "APP_ENV": "production",
        "SUPABASE_URL": SUPABASE_URL,
        "SUPABASE_PUBLISHABLE_KEY": ANON,
        "SUPABASE_SERVICE_ROLE_KEY": SERVICE,
        "SUPABASE_JWT_SECRET": ENV["JWT_SECRET"],
        "CORS_ORIGINS": "http://127.0.0.1:5173",
    })
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "adineh.main:app",
         "--host", "127.0.0.1", "--port", "8000"],
        cwd=ROOT / "backend", env=backend_env,
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
    )
    try:
        for attempt in range(60):
            if server.poll() is not None:
                stderr = server.stderr.read() if server.stderr else ""
                raise RuntimeError(f"FastAPI process exited before health check: {stderr[-4000:]}")
            try:
                with urlopen(API_BASE + "/health", timeout=2) as response:
                    if response.status == 200:
                        break
            except Exception:
                time.sleep(1)
        else:
            raise RuntimeError("FastAPI did not become healthy within 60 seconds")

        site_a = expect(api("POST", "/v1/inventory/sites", owner_a, tenant_a, {
            "operation_id": str(uuid.uuid4()), "site_code": "MAIN",
            "site_name": "Main warehouse A",
        }), 200, "create inventory site A")
        site_a_id = site_a["site_id"]

        expect(api("POST", "/v1/inventory/movements", owner_a, tenant_a, {
            "operation_id": str(uuid.uuid4()), "site_id": site_a_id,
            "lot_id": lot_a, "movement_type": "receipt", "quantity_kg": 0.0000001,
        }), 422, "reject quantity precision beyond six decimal places")

        receipt_operation = str(uuid.uuid4())
        receipt_payload = {
            "operation_id": receipt_operation, "site_id": site_a_id,
            "lot_id": lot_a, "movement_type": "receipt", "quantity_kg": 100,
        }
        receipt = expect(api("POST", "/v1/inventory/movements", owner_a, tenant_a, receipt_payload),
                         200, "record receipt")
        replay = expect(api("POST", "/v1/inventory/movements", owner_a, tenant_a, receipt_payload),
                        200, "idempotent receipt replay")
        if replay["movement_id"] != receipt["movement_id"]:
            raise AssertionError("Receipt replay did not return the original movement")
        changed_receipt = dict(receipt_payload, quantity_kg=99)
        expect(api("POST", "/v1/inventory/movements", owner_a, tenant_a, changed_receipt),
               409, "reject changed payload under same operation id")

        race_barrier = threading.Barrier(2)
        reserve_payloads = [
            {
                "operation_id": str(uuid.uuid4()), "site_id": site_a_id,
                "lot_id": lot_a, "quantity_kg": 60,
            },
            {
                "operation_id": str(uuid.uuid4()), "site_id": site_a_id,
                "lot_id": lot_a, "quantity_kg": 60,
            },
        ]

        def concurrent_reserve(payload):
            race_barrier.wait(timeout=10)
            return api("POST", "/v1/inventory/reservations", owner_a, tenant_a, payload)

        with ThreadPoolExecutor(max_workers=2) as pool:
            race_results = list(pool.map(concurrent_reserve, reserve_payloads))
        statuses = sorted(status for status, _ in race_results)
        if statuses != [200, 409]:
            raise AssertionError(f"Concurrent 60 kg reservations against 100 kg must yield one success and one conflict, got {statuses}")
        winner_index = next(i for i, (status, _) in enumerate(race_results) if status == 200)
        reserve_payload = reserve_payloads[winner_index]
        reservation = expect(race_results[winner_index], 200, "one concurrent 60 kg reservation wins")
        replayed_reservation = expect(api("POST", "/v1/inventory/reservations", owner_a, tenant_a, reserve_payload),
                                      200, "idempotent reservation replay")
        if replayed_reservation["reservation_id"] != reservation["reservation_id"]:
            raise AssertionError("Reservation replay did not return the original reservation")
        expect(api("POST", "/v1/inventory/reservations", owner_a, tenant_a,
                   dict(reserve_payload, quantity_kg=59)),
               409, "reject changed reservation payload under same operation id")

        expect(api("POST", "/v1/inventory/reservations", owner_a, tenant_a, {
            "operation_id": str(uuid.uuid4()), "site_id": site_a_id,
            "lot_id": lot_a, "quantity_kg": 50,
        }), 409, "reject reservation exceeding free stock")
        expect(api("POST", "/v1/inventory/movements", owner_a, tenant_a, {
            "operation_id": str(uuid.uuid4()), "site_id": site_a_id,
            "lot_id": lot_a, "movement_type": "adjustment_out", "quantity_kg": 50,
        }), 409, "reject adjustment consuming reserved stock")

        expect(api("POST", f"/v1/inventory/reservations/{reservation['reservation_id']}/release",
                   owner_a, tenant_a, {"operation_id": str(uuid.uuid4())}),
               200, "release reservation")
        expect(api("POST", "/v1/inventory/movements", owner_a, tenant_a, {
            "operation_id": str(uuid.uuid4()), "site_id": site_a_id,
            "lot_id": lot_a, "movement_type": "adjustment_out", "quantity_kg": 50,
        }), 200, "adjust free stock after release")

        final_reservation = expect(api("POST", "/v1/inventory/reservations", owner_a, tenant_a, {
            "operation_id": str(uuid.uuid4()), "site_id": site_a_id,
            "lot_id": lot_a, "quantity_kg": 20,
        }), 200, "reserve final 20 kg")
        consumed = expect(api(
            "POST", f"/v1/inventory/reservations/{final_reservation['reservation_id']}/consume",
            owner_a, tenant_a, {"operation_id": str(uuid.uuid4())},
        ), 200, "consume reservation")
        if consumed["movement"]["movement_type"] != "consumption":
            raise AssertionError("Reservation consumption did not create a consumption movement")

        snapshot_a = expect(api("GET", "/v1/inventory/snapshot", owner_a, tenant_a),
                            200, "read tenant A inventory snapshot")
        balance_a = next(row for row in snapshot_a["balances"] if row["lot_id"] == lot_a)
        if float(balance_a["on_hand_kg"]) != 30 or float(balance_a["available_kg"]) != 30:
            raise AssertionError(f"Unexpected tenant A inventory balance: {balance_a!r}")

        expect(api("POST", "/v1/inventory/sites", viewer_a, tenant_a, {
            "operation_id": str(uuid.uuid4()), "site_code": "VIEWER",
            "site_name": "Viewer must not create",
        }), 403, "viewer cannot create inventory site")
        expect(api("GET", "/v1/inventory/snapshot", owner_a, tenant_b),
               403, "tenant A user cannot read tenant B inventory")

        site_b = expect(api("POST", "/v1/inventory/sites", owner_b, tenant_b, {
            "operation_id": str(uuid.uuid4()), "site_code": "MAIN",
            "site_name": "Main warehouse B",
        }), 200, "create inventory site B")
        expect(api("POST", "/v1/inventory/movements", owner_b, tenant_b, {
            "operation_id": str(uuid.uuid4()), "site_id": site_b["site_id"],
            "lot_id": lot_b, "movement_type": "receipt", "quantity_kg": 5.123456,
        }), 200, "record tenant B receipt")
        snapshot_b = expect(api("GET", "/v1/inventory/snapshot", owner_b, tenant_b),
                            200, "read tenant B inventory snapshot")
        if {row["lot_id"] for row in snapshot_b["balances"]} != {lot_b}:
            raise AssertionError("Tenant B inventory snapshot included another tenant's lot")
        balance_b = next(row for row in snapshot_b["balances"] if row["lot_id"] == lot_b)
        if round(float(balance_b["on_hand_kg"]), 6) != 5.123456:
            raise AssertionError(f"Six-decimal inventory quantity was rounded or corrupted: {balance_b!r}")

        print("PASS: real JWT authentication and tenant membership on FastAPI inventory routes")
        print("PASS: receipt/reservation idempotency, changed-payload conflicts and six-decimal precision")
        print("PASS: concurrent reservation race, insufficient-stock, reserved-stock and consumption controls")
        print("PASS: tenant isolation, viewer write denial and live inventory balance projection")
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


if __name__ == "__main__":
    main()
