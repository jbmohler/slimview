#!/usr/bin/env python3
"""Test script for SlimView server (stdlib only)."""

import json
import sys
import urllib.error
import urllib.request

BASE_URL = "http://localhost:8080"


def test_endpoint(path: str, expected_status: int = 200) -> bool:
    """Test an endpoint, return True if status matches expected."""
    url = f"{BASE_URL}{path}"
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            status = response.status
            body = response.read().decode("utf-8")

            if status == expected_status:
                print(f"  [OK] {path} -> {status}")
                return True, body
            else:
                print(f"  [FAIL] {path} -> {status} (expected {expected_status})")
                return False, body

    except urllib.error.HTTPError as e:
        if e.code == expected_status:
            print(f"  [OK] {path} -> {e.code}")
            return True, ""
        print(f"  [FAIL] {path} -> {e.code} (expected {expected_status})")
        return False, ""
    except urllib.error.URLError as e:
        print(f"  [FAIL] {path} -> Connection failed: {e.reason}")
        return False, ""


def main():
    print(f"Testing SlimView at {BASE_URL}\n")

    all_passed = True

    # Test health endpoint
    print("Health check:")
    ok, body = test_endpoint("/health")
    all_passed &= ok
    if ok:
        data = json.loads(body)
        print(f"         Response: {data}")

    # Test index page
    print("\nIndex page:")
    ok, body = test_endpoint("/")
    all_passed &= ok
    if ok and "SlimView" in body:
        print("         Contains 'SlimView' - good")

    # Test debug config
    print("\nDebug config:")
    ok, body = test_endpoint("/debug/config")
    all_passed &= ok
    if ok:
        data = json.loads(body)
        print(f"         photos_root: {data.get('photos_root')}")
        print(f"         cache_dir: {data.get('cache_dir')}")

    # Test static file
    print("\nStatic files:")
    ok, _ = test_endpoint("/static/css/reset.css")
    all_passed &= ok

    # Summary
    print("\n" + "=" * 40)
    if all_passed:
        print("All tests passed!")
        return 0
    else:
        print("Some tests failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
