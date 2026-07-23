import io
import time
import zipfile

import requests

BASE = "http://localhost:8000"


def step(n, label):
    print(f"\n{'='*60}")
    print(f"  STEP {n}: {label}")
    print(f"{'='*60}")


def upload_minimal_feature(thread_id: str, headers: dict) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "FEATURE_NOTES.md",
            "# Feature complete\nImplemented UI + data-testid from package.\n",
        )
    buf.seek(0)
    files = {"file": ("feature-complete.zip", buf.getvalue(), "application/zip")}
    # Drop Content-Type so requests sets multipart boundary
    upload_headers = {k: v for k, v in headers.items() if k.lower() != "content-type"}
    r = requests.post(
        f"{BASE}/api/workflows/{thread_id}/upload-feature",
        headers=upload_headers,
        files=files,
    )
    r.raise_for_status()
    print(f"  Uploaded: {r.json()}")


def main():
    step(1, "Login as admin")
    r = requests.post(f"{BASE}/auth/login", data={
        "username": "admin@shiftleft.qa",
        "password": "Admin@123",
    })
    r.raise_for_status()
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    print(f"  Token: {token[:40]}...")

    step(2, "Verify /users/me")
    me = requests.get(f"{BASE}/users/me", headers=headers).json()
    print(f"  User: {me['username']} ({me['email']}) - Role: {me['role']}")

    step(3, "Start QA Workflow for SCRUM-5")
    start_time = time.time()
    r = requests.post(f"{BASE}/api/workflows/start", headers=headers, json={
        "jira_key": "SCRUM-5",
        "project_key": "SCRUM",
        "user_prompt": "",
    })
    elapsed = time.time() - start_time
    print(f"  Response ({elapsed:.1f}s): {r.status_code}")
    if r.status_code >= 400:
        print(f"  Error: {r.text[:500]}")
        return
    start_data = r.json()
    thread_id = start_data["thread_id"]
    print(f"  Thread ID: {thread_id}")
    print(f"  Status: {start_data['status']}")

    step(4, "Check pending reviews")
    reviews = requests.get(f"{BASE}/api/pending-reviews", headers=headers).json()
    print(f"  Pending reviews: {len(reviews)}")
    for rv in reviews:
        print(f"    - {rv.get('jira_key')} | gate={rv.get('gate')} | status={rv.get('status')}")

    step(5, "Get review detail (QA Approval gate)")
    r5 = requests.get(f"{BASE}/api/pending-reviews/{thread_id}", headers=headers)
    if r5.status_code >= 400:
        print(f"  Review detail error: {r5.status_code} {r5.text[:300]}")
        print("  Note: MemorySaver state may have been lost if server reloaded.")
        return
    detail = r5.json()
    print(f"  Gate: {detail.get('gate', 'N/A')}")
    print(f"  Status: {detail.get('status', 'N/A')}")
    print(f"  Has context_analysis: {detail.get('context_analysis') is not None}")
    print(f"  Has locator_contract: {detail.get('locator_contract') is not None}")
    print(f"  Has test_plan: {detail.get('test_plan') is not None}")

    step(6, "Approve QA review (HITL #1)")
    r = requests.post(f"{BASE}/api/approve-review/{thread_id}", headers=headers, json={
        "feedback": "Looks good, proceed with development.",
    })
    print(f"  Response: {r.status_code}")
    if r.status_code >= 400:
        print(f"  Error: {r.text[:500]}")
        return
    approve_data = r.json()
    print(f"  Status after approve: {approve_data['status']}")

    final_status = approve_data["status"]

    if approve_data["status"] == "AWAITING_FEATURE_DEV":
        step(7, "Download Dev package + upload feature (HITL #2)")
        detail2 = requests.get(f"{BASE}/api/pending-reviews/{thread_id}", headers=headers).json()
        print(f"  Gate: {detail2['gate']}")
        print(f"  Has dev_guidelines: {detail2.get('dev_guidelines') is not None}")

        pkg = requests.get(
            f"{BASE}/api/workflows/{thread_id}/dev-package",
            headers=headers,
        )
        print(f"  Dev package download: {pkg.status_code} ({len(pkg.content)} bytes)")
        if pkg.status_code >= 400:
            print(f"  Error: {pkg.text[:500]}")
            return

        upload_minimal_feature(thread_id, headers)

        r = requests.post(f"{BASE}/api/confirm-feature-dev/{thread_id}", headers=headers, json={
            "feedback": "Feature implemented with all data-testid attributes.",
        })
        print(f"  Confirm feature: {r.status_code}")
        if r.status_code >= 400:
            print(f"  Error: {r.text[:500]}")
            return
        dev_data = r.json()
        print(f"  Status after feature dev confirm: {dev_data['status']}")
        final_status = dev_data["status"]

        if final_status == "AWAITING_AUTOMATION_REVIEW":
            step(8, "Approve automation (HITL #3)")
            detail3 = requests.get(
                f"{BASE}/api/pending-reviews/{thread_id}", headers=headers
            ).json()
            print(f"  Gate: {detail3['gate']}")
            print(f"  Has automation_code: {detail3.get('automation_code') is not None}")

            r = requests.post(
                f"{BASE}/api/approve-automation/{thread_id}",
                headers=headers,
                json={"feedback": "Automation looks good, proceed to validation."},
            )
            print(f"  Response: {r.status_code}")
            if r.status_code >= 400:
                print(f"  Error: {r.text[:500]}")
                return
            auto_data = r.json()
            print(f"  Status after automation approve: {auto_data['status']}")
            final_status = auto_data["status"]

        if final_status == "AWAITING_BUG_FIX":
            step("8b", "Confirm bug fix")
            detail4 = requests.get(
                f"{BASE}/api/pending-reviews/{thread_id}", headers=headers
            ).json()
            print(f"  Gate: {detail4['gate']}")
            print(f"  Has failure_analysis: {detail4.get('failure_analysis') is not None}")

            r = requests.post(f"{BASE}/api/confirm-bug-fix/{thread_id}", headers=headers, json={
                "feedback": "Bug fixed, all locators added.",
            })
            print(f"  Response: {r.status_code}")
            if r.status_code >= 400:
                print(f"  Error: {r.text[:500]}")
                return
            bugfix_data = r.json()
            print(f"  Status after bug fix confirm: {bugfix_data['status']}")
            final_status = bugfix_data["status"]

            loop_count = 0
            while final_status in (
                "AWAITING_BUG_FIX",
                "AWAITING_FEATURE_DEV",
                "AWAITING_AUTOMATION_REVIEW",
            ) and loop_count < 3:
                loop_count += 1
                step(f"8b-{loop_count}", f"Additional HITL gate: {final_status}")

                if final_status == "AWAITING_FEATURE_DEV":
                    upload_minimal_feature(thread_id, headers)
                    r = requests.post(
                        f"{BASE}/api/confirm-feature-dev/{thread_id}",
                        headers=headers,
                        json={"feedback": f"Retry {loop_count}: Feature re-implemented."},
                    )
                elif final_status == "AWAITING_AUTOMATION_REVIEW":
                    r = requests.post(
                        f"{BASE}/api/approve-automation/{thread_id}",
                        headers=headers,
                        json={"feedback": f"Retry {loop_count}: Automation approved."},
                    )
                else:
                    r = requests.post(
                        f"{BASE}/api/confirm-bug-fix/{thread_id}",
                        headers=headers,
                        json={"feedback": f"Retry {loop_count}: Bug fixed."},
                    )
                if r.status_code >= 400:
                    print(f"  Error: {r.text[:500]}")
                    break
                final_status = r.json()["status"]
                print(f"  Status: {final_status}")

    step(9, "Get final workflow result")
    result = requests.get(f"{BASE}/api/workflows/{thread_id}/result", headers=headers).json()
    print(f"  Final status: {result['status']}")
    print(f"  Has automation_code: {result.get('automation_code') is not None}")
    print(f"  Has validation_report: {result.get('validation_report') is not None}")
    print(f"  Has dev_guidelines: {result.get('dev_guidelines') is not None}")

    vr = result.get("validation_report")
    if vr:
        print(f"  Validation passed: {vr.get('passed')}")
        print(f"  Checks: {vr.get('passed_checks')}/{vr.get('total_checks')}")
        print(f"  Locator coverage: {vr.get('locator_coverage_percent')}%")
        print(f"  BDD coverage: {vr.get('bdd_coverage_percent')}%")

    if result.get("failure_analysis"):
        print("  Has failure_analysis: True")

    print(f"\n{'='*60}")
    print("  HAPPY FLOW TEST COMPLETE")
    print(f"  Final Status: {result['status']}")
    passed = result["status"] in ("COMPLETED", "FAILED")
    print(f"  Workflow reached terminal state: {passed}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
