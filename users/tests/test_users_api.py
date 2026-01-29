#!/usr/bin/env python
"""
API Test Script

Tests all authentication endpoints with different scenarios.
Run with: python test_api.py

Make sure the server is running: python manage.py runserver 8000
"""
import requests
import json
import time
import sys

BASE_URL = "http://localhost:8000/api/v1/auth"

# Colors for terminal output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"
BOLD = "\033[1m"


def print_header(text):
    print(f"\n{BOLD}{BLUE}{'='*60}{RESET}")
    print(f"{BOLD}{BLUE}{text}{RESET}")
    print(f"{BOLD}{BLUE}{'='*60}{RESET}\n")


def print_test(name, passed, response=None):
    status = f"{GREEN}PASS{RESET}" if passed else f"{RED}FAIL{RESET}"
    print(f"  [{status}] {name}")
    if response and not passed:
        print(f"       Response: {json.dumps(response, indent=2)[:200]}")


def print_response(response_data):
    print(f"{YELLOW}Response:{RESET}")
    print(json.dumps(response_data, indent=2))
    print()


def check_response_structure(data, is_success=True):
    """Check if response follows our standard structure."""
    required_fields = ["success", "message", "meta"]
    if is_success:
        required_fields.append("data")
    else:
        required_fields.extend(["error_code"])

    for field in required_fields:
        if field not in data:
            return False, f"Missing field: {field}"

    if "meta" in data:
        if "timestamp" not in data["meta"]:
            return False, "Missing timestamp in meta"

    return True, "OK"


class APITester:
    def __init__(self):
        self.access_token = None
        self.refresh_token = None
        self.user_email = f"testuser_{int(time.time())}@example.com"
        self.user_password = "TestPass123!"
        self.results = {"passed": 0, "failed": 0}

    def test(self, name, condition, response=None):
        if condition:
            self.results["passed"] += 1
            print_test(name, True)
        else:
            self.results["failed"] += 1
            print_test(name, False, response)

    def run_all_tests(self):
        print_header("DJANGO API AUTHENTICATION TEST SUITE")

        # 1. Registration Tests
        self.test_registration()

        # 2. Login Tests (before verification)
        self.test_login_unverified()

        # 3. OTP Tests
        self.test_otp_flow()

        # 4. Login Tests (after verification - simulate)
        self.test_login_verified()

        # 5. Token Refresh Tests
        self.test_token_refresh()

        # 6. Profile Tests
        self.test_profile()

        # 7. Password Change Tests
        self.test_password_change()

        # 8. Password Reset Tests
        self.test_password_reset()

        # 9. User List Tests
        self.test_user_list()

        # 10. Logout Tests
        self.test_logout()

        # 11. Response Structure Tests
        self.test_response_structures()

        # Print summary
        self.print_summary()

    def test_registration(self):
        print_header("1. REGISTRATION TESTS")

        # Test 1.1: Successful registration
        response = requests.post(f"{BASE_URL}/register/", json={
            "email": self.user_email,
            "password": self.user_password,
            "password_confirm": self.user_password,
            "first_name": "Test",
            "last_name": "User"
        })
        data = response.json()
        print_response(data)

        self.test("Registration successful",
                  response.status_code == 201 and data.get("success") == True)

        self.test("Response has user data",
                  data.get("data", {}).get("email") == self.user_email)

        valid, msg = check_response_structure(data, is_success=True)
        self.test(f"Response structure valid: {msg}", valid)

        # Test 1.2: Duplicate email registration
        response = requests.post(f"{BASE_URL}/register/", json={
            "email": self.user_email,
            "password": self.user_password,
            "password_confirm": self.user_password
        })
        data = response.json()

        self.test("Duplicate email rejected",
                  response.status_code == 400 and data.get("success") == False)

        # Test 1.3: Password mismatch
        response = requests.post(f"{BASE_URL}/register/", json={
            "email": "another@example.com",
            "password": self.user_password,
            "password_confirm": "DifferentPass123!"
        })
        data = response.json()

        self.test("Password mismatch rejected",
                  response.status_code == 400 and data.get("success") == False)

        # Test 1.4: Weak password
        response = requests.post(f"{BASE_URL}/register/", json={
            "email": "weak@example.com",
            "password": "123",
            "password_confirm": "123"
        })
        data = response.json()

        self.test("Weak password rejected",
                  response.status_code == 400 and data.get("success") == False)

        # Test 1.5: Invalid email
        response = requests.post(f"{BASE_URL}/register/", json={
            "email": "invalid-email",
            "password": self.user_password,
            "password_confirm": self.user_password
        })
        data = response.json()

        self.test("Invalid email rejected",
                  response.status_code == 400 and data.get("success") == False)

    def test_login_unverified(self):
        print_header("2. LOGIN TESTS (Unverified User)")

        # Test 2.1: Login with unverified email (should fail if verification mandatory)
        response = requests.post(f"{BASE_URL}/login/", json={
            "email": self.user_email,
            "password": self.user_password
        })
        data = response.json()
        print_response(data)

        # This depends on ACCOUNT_EMAIL_VERIFICATION setting
        self.test("Login response received", response.status_code in [200, 401, 403])

        valid, msg = check_response_structure(data, is_success=data.get("success", False))
        self.test(f"Response structure valid: {msg}", valid)

        # Test 2.2: Login with wrong password
        response = requests.post(f"{BASE_URL}/login/", json={
            "email": self.user_email,
            "password": "WrongPassword123!"
        })
        data = response.json()

        self.test("Wrong password rejected",
                  response.status_code == 401 and data.get("success") == False)

        self.test("Error code present",
                  data.get("error_code") is not None)

        # Test 2.3: Login with non-existent user
        response = requests.post(f"{BASE_URL}/login/", json={
            "email": "nonexistent@example.com",
            "password": self.user_password
        })
        data = response.json()

        self.test("Non-existent user rejected",
                  response.status_code == 401 and data.get("success") == False)

    def test_otp_flow(self):
        print_header("3. OTP FLOW TESTS")

        # Test 3.1: Request OTP
        response = requests.post(f"{BASE_URL}/otp/request/", json={
            "email": self.user_email
        })
        data = response.json()
        print_response(data)

        self.test("OTP request successful",
                  response.status_code == 200 and data.get("success") == True)

        # Test 3.2: Request OTP for non-existent user
        response = requests.post(f"{BASE_URL}/otp/request/", json={
            "email": "nonexistent@example.com"
        })
        data = response.json()

        self.test("OTP for non-existent user rejected",
                  response.status_code == 404 and data.get("success") == False)

        # Test 3.3: OTP login with invalid code
        response = requests.post(f"{BASE_URL}/otp/login/", json={
            "email": self.user_email,
            "otp": "000000"
        })
        data = response.json()

        self.test("Invalid OTP rejected",
                  response.status_code == 400 and data.get("success") == False)

        self.test("OTP error code present",
                  data.get("error_code") in ["OTP_INVALID", "OTP_EXPIRED", "API_ERROR"])

    def test_login_verified(self):
        print_header("4. LOGIN TESTS (Simulating Verified User)")

        # Manually verify user in database for testing
        import os
        import django
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
        django.setup()

        from users.models import User
        try:
            user = User.objects.get(email=self.user_email)
            user.is_email_verified = True
            user.save()
            print(f"  {YELLOW}User verified in database{RESET}")
        except User.DoesNotExist:
            print(f"  {RED}User not found{RESET}")
            return

        # Test 4.1: Login with verified email
        response = requests.post(f"{BASE_URL}/login/", json={
            "email": self.user_email,
            "password": self.user_password
        })
        data = response.json()
        print_response(data)

        self.test("Login successful after verification",
                  response.status_code == 200 and data.get("success") == True)

        if data.get("success"):
            self.access_token = data.get("data", {}).get("access")
            self.refresh_token = data.get("data", {}).get("refresh")

            self.test("Access token received", self.access_token is not None)
            self.test("Refresh token received", self.refresh_token is not None)
            self.test("User data in response",
                      data.get("data", {}).get("user", {}).get("email") == self.user_email)

    def test_token_refresh(self):
        print_header("5. TOKEN REFRESH TESTS")

        if not self.refresh_token:
            print(f"  {YELLOW}Skipping - no refresh token available{RESET}")
            return

        # Test 5.1: Refresh token
        response = requests.post(f"{BASE_URL}/token/refresh/", json={
            "refresh": self.refresh_token
        })
        data = response.json()
        print_response(data)

        self.test("Token refresh successful",
                  response.status_code == 200 and data.get("success") == True)

        if data.get("success"):
            new_access = data.get("data", {}).get("access")
            self.test("New access token received", new_access is not None)
            if new_access:
                self.access_token = new_access

        # Test 5.2: Refresh with invalid token
        response = requests.post(f"{BASE_URL}/token/refresh/", json={
            "refresh": "invalid-token"
        })
        data = response.json()

        self.test("Invalid refresh token rejected",
                  response.status_code == 401 and data.get("success") == False)

    def test_profile(self):
        print_header("6. PROFILE TESTS")

        if not self.access_token:
            print(f"  {YELLOW}Skipping - no access token available{RESET}")
            return

        headers = {"Authorization": f"Bearer {self.access_token}"}

        # Test 6.1: Get profile
        response = requests.get(f"{BASE_URL}/me/", headers=headers)
        data = response.json()
        print_response(data)

        self.test("Get profile successful",
                  response.status_code == 200 and data.get("success") == True)

        self.test("Profile has user email",
                  data.get("data", {}).get("email") == self.user_email)

        # Test 6.2: Update profile
        response = requests.patch(f"{BASE_URL}/me/",
                                  headers=headers,
                                  json={"first_name": "Updated", "bio": "My bio"})
        data = response.json()

        self.test("Update profile successful",
                  response.status_code == 200 and data.get("success") == True)

        self.test("Profile updated correctly",
                  data.get("data", {}).get("first_name") == "Updated")

        # Test 6.3: Get profile without auth
        response = requests.get(f"{BASE_URL}/me/")
        data = response.json()

        self.test("Profile without auth rejected",
                  response.status_code == 401 and data.get("success") == False)

    def test_password_change(self):
        print_header("7. PASSWORD CHANGE TESTS")

        if not self.access_token:
            print(f"  {YELLOW}Skipping - no access token available{RESET}")
            return

        headers = {"Authorization": f"Bearer {self.access_token}"}

        # Test 7.1: Change password with wrong current password
        response = requests.post(f"{BASE_URL}/password/change/",
                                 headers=headers,
                                 json={
                                     "current_password": "WrongPassword!",
                                     "new_password": "NewTestPass123!",
                                     "new_password_confirm": "NewTestPass123!"
                                 })
        data = response.json()

        self.test("Wrong current password rejected",
                  response.status_code == 400 and data.get("success") == False)

        # Test 7.2: Change password with mismatched new passwords
        response = requests.post(f"{BASE_URL}/password/change/",
                                 headers=headers,
                                 json={
                                     "current_password": self.user_password,
                                     "new_password": "NewTestPass123!",
                                     "new_password_confirm": "DifferentPass123!"
                                 })
        data = response.json()

        self.test("Mismatched new passwords rejected",
                  response.status_code == 400 and data.get("success") == False)

        # Test 7.3: Successful password change
        new_password = "NewTestPass123!"
        response = requests.post(f"{BASE_URL}/password/change/",
                                 headers=headers,
                                 json={
                                     "current_password": self.user_password,
                                     "new_password": new_password,
                                     "new_password_confirm": new_password
                                 })
        data = response.json()
        print_response(data)

        self.test("Password change successful",
                  response.status_code == 200 and data.get("success") == True)

        # Update password for future tests
        if data.get("success"):
            self.user_password = new_password

    def test_password_reset(self):
        print_header("8. PASSWORD RESET TESTS")

        # Test 8.1: Request password reset
        response = requests.post(f"{BASE_URL}/password/reset/", json={
            "email": self.user_email
        })
        data = response.json()
        print_response(data)

        # Always returns success to prevent email enumeration
        self.test("Password reset request successful",
                  response.status_code == 200 and data.get("success") == True)

        # Test 8.2: Request password reset for non-existent email
        response = requests.post(f"{BASE_URL}/password/reset/", json={
            "email": "nonexistent@example.com"
        })
        data = response.json()

        # Should still return success (prevent email enumeration)
        self.test("Non-existent email returns success (security)",
                  response.status_code == 200 and data.get("success") == True)

    def test_user_list(self):
        print_header("9. USER LIST TESTS")

        if not self.access_token:
            print(f"  {YELLOW}Skipping - no access token available{RESET}")
            return

        headers = {"Authorization": f"Bearer {self.access_token}"}

        # Test 9.1: Get user list
        response = requests.get(f"{BASE_URL}/users/", headers=headers)
        data = response.json()
        print_response(data)

        self.test("User list successful",
                  response.status_code == 200 and data.get("success") == True)

        self.test("Pagination present",
                  "pagination" in data)

        if "pagination" in data:
            pagination = data["pagination"]
            self.test("Pagination has count", "count" in pagination)
            self.test("Pagination has page", "page" in pagination)
            self.test("Pagination has page_size", "page_size" in pagination)
            self.test("Pagination has total_pages", "total_pages" in pagination)

        # Test 9.2: User list without auth
        response = requests.get(f"{BASE_URL}/users/")
        data = response.json()

        self.test("User list without auth rejected",
                  response.status_code == 401 and data.get("success") == False)

    def test_logout(self):
        print_header("10. LOGOUT TESTS")

        if not self.access_token:
            print(f"  {YELLOW}Skipping - no access token available{RESET}")
            return

        headers = {"Authorization": f"Bearer {self.access_token}"}

        # Test 10.1: Logout without auth
        response = requests.post(f"{BASE_URL}/logout/", json={})
        data = response.json()

        self.test("Logout without auth rejected",
                  response.status_code == 401 and data.get("success") == False)

        # Test 10.2: Logout with refresh token
        response = requests.post(f"{BASE_URL}/logout/",
                                 headers=headers,
                                 json={"refresh": self.refresh_token})
        data = response.json()
        print_response(data)

        self.test("Logout successful",
                  response.status_code == 200 and data.get("success") == True)

        # Test 10.3: Try to use refresh token after logout (should fail)
        if self.refresh_token:
            response = requests.post(f"{BASE_URL}/token/refresh/", json={
                "refresh": self.refresh_token
            })
            data = response.json()

            self.test("Refresh token blacklisted after logout",
                      response.status_code == 401 and data.get("success") == False)

    def test_response_structures(self):
        print_header("11. RESPONSE STRUCTURE TESTS")

        # Test various endpoints for consistent response structure

        # Success response structure
        response = requests.post(f"{BASE_URL}/password/reset/", json={
            "email": self.user_email
        })
        data = response.json()

        self.test("Success response has 'success' field", "success" in data)
        self.test("Success response has 'message' field", "message" in data)
        self.test("Success response has 'meta' field", "meta" in data)
        self.test("Meta has 'timestamp'", data.get("meta", {}).get("timestamp") is not None)
        self.test("Meta has 'path'", data.get("meta", {}).get("path") is not None)
        self.test("Meta has 'method'", data.get("meta", {}).get("method") is not None)

        # Error response structure
        response = requests.post(f"{BASE_URL}/login/", json={
            "email": "test@example.com",
            "password": "wrong"
        })
        data = response.json()

        self.test("Error response has 'success' field", "success" in data)
        self.test("Error response has 'message' field", "message" in data)
        self.test("Error response has 'error_code' field", "error_code" in data)
        self.test("Error response has 'meta' field", "meta" in data)
        self.test("Error meta has 'status_code'", data.get("meta", {}).get("status_code") is not None)

    def print_summary(self):
        print_header("TEST SUMMARY")

        total = self.results["passed"] + self.results["failed"]

        print(f"  Total Tests: {total}")
        print(f"  {GREEN}Passed: {self.results['passed']}{RESET}")
        print(f"  {RED}Failed: {self.results['failed']}{RESET}")

        if self.results["failed"] == 0:
            print(f"\n  {GREEN}{BOLD}ALL TESTS PASSED!{RESET}")
        else:
            print(f"\n  {RED}{BOLD}SOME TESTS FAILED{RESET}")

        print()


def main():
    print(f"\n{BOLD}Make sure the server is running: python manage.py runserver 8000{RESET}\n")

    # Check if server is running
    try:
        response = requests.get(f"{BASE_URL}/register/", timeout=2)
    except requests.exceptions.ConnectionError:
        print(f"{RED}Error: Cannot connect to server at {BASE_URL}{RESET}")
        print(f"Please start the server with: python manage.py runserver 8000")
        sys.exit(1)

    tester = APITester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()
