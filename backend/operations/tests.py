import json
import shutil
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth.models import User
from django.db import connection
from django.test import TestCase
from django.utils import timezone

from .models import ExecutionHistory


class ExecutionAPITests(TestCase):
    """
    API tests using a temporary execution_history table
    in Django's isolated test database.
    """

    @classmethod
    def setUpClass(cls):
        with connection.schema_editor() as schema_editor:
            schema_editor.create_model(ExecutionHistory)

        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()

        with connection.schema_editor() as schema_editor:
            schema_editor.delete_model(ExecutionHistory)

    @classmethod
    def setUpTestData(cls):
        now = timezone.now()
        report_date = date(2026, 12, 6)

        cls.successful = ExecutionHistory.objects.create(
            report_date=report_date,
            started_at=now,
            finished_at=now,
            status="SUCCESS",
            attempts=1,
            duration_seconds=Decimal("2.500"),
            created_at=now,
        )

        cls.failed = ExecutionHistory.objects.create(
            report_date=report_date,
            started_at=now,
            finished_at=now,
            status="FAILED",
            attempts=3,
            duration_seconds=Decimal("1.250"),
            error_message="Test failure",
            created_at=now,
        )

        cls.running = ExecutionHistory.objects.create(
            report_date=report_date,
            started_at=now,
            finished_at=None,
            status="RUNNING",
            attempts=0,
            duration_seconds=None,
            created_at=now,
        )

        cls.test_username = "nightops-test-admin"
        cls.test_password = "NightOps-Test-Password-2026!"
        cls.test_user = User.objects.create_user(
            username=cls.test_username,
            password=cls.test_password,
            is_staff=True,
        )

    def setUp(self):
        self.client.force_login(self.test_user)

        self.report_dir = Path(tempfile.mkdtemp(prefix="nightops-test-reports-"))
        self.addCleanup(shutil.rmtree, self.report_dir, ignore_errors=True)

        report_dir_patcher = patch(
            "operations.views.REPORT_DIR",
            self.report_dir,
        )
        report_dir_patcher.start()
        self.addCleanup(report_dir_patcher.stop)

    def test_database_health(self):
        response = self.client.get("/api/v1/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "healthy")
        self.assertEqual(response.json()["database"], "connected")

    def test_dashboard_overview(self):
        response = self.client.get("/api/v1/dashboard/overview/")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["total_executions"], 3)
        self.assertEqual(data["successful_executions"], 1)
        self.assertEqual(data["failed_executions"], 1)
        self.assertEqual(data["running_executions"], 1)
        self.assertEqual(data["success_rate"], 50.0)
        self.assertEqual(data["average_duration_seconds"], 1.875)

    def test_execution_list(self):
        response = self.client.get("/api/v1/executions/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 3)

    def test_execution_detail(self):
        response = self.client.get(
            f"/api/v1/executions/{self.successful.pk}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "SUCCESS")

    def test_execution_filtering(self):
        response = self.client.get(
            "/api/v1/executions/",
            {
                "status": "FAILED",
                "report_date": "2026-12-06",
            },
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["count"], 1)
        self.assertEqual(data["results"][0]["status"], "FAILED")

    def test_execution_pagination(self):
        response = self.client.get(
            "/api/v1/executions/?page_size=2"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["count"], 3)
        self.assertEqual(len(data["results"]), 2)
        self.assertIsNotNone(data["next"])

    def test_execution_rejects_invalid_status(self):
        response = self.client.get(
            "/api/v1/executions/?status=UNKNOWN"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("status", response.json())

    def test_execution_rejects_invalid_report_date(self):
        response = self.client.get(
            "/api/v1/executions/?report_date=not-a-date"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("report_date", response.json())

    def test_execution_rejects_invalid_page_sizes(self):
        invalid_sizes = ["abc", "0", "-1", "101"]

        for size in invalid_sizes:
            with self.subTest(page_size=size):
                response = self.client.get(
                    f"/api/v1/executions/?page_size={size}"
                )

                self.assertEqual(response.status_code, 400)
                self.assertIn("page_size", response.json())

    def test_report_list(self):
        report_date = "2026-12-06"
        report_path = self.report_dir / report_date
        report_path.mkdir(parents=True)

        (report_path / f"report_{report_date}.json").write_text(
            json.dumps({"report_date": report_date}),
            encoding="utf-8",
        )

        response = self.client.get("/api/v1/reports/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertEqual(
            response.json()["reports"][0]["report_date"],
            report_date,
        )

    def test_report_detail(self):
        report_date = "2026-12-06"
        report_path = self.report_dir / report_date
        report_path.mkdir(parents=True)

        expected_report = {
            "report_date": report_date,
            "total_transactions": 10,
            "net_revenue": 2800.0,
            "top_products": {"Keyboard": 3},
        }

        (report_path / f"report_{report_date}.json").write_text(
            json.dumps(expected_report),
            encoding="utf-8",
        )

        response = self.client.get(
            f"/api/v1/reports/{report_date}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected_report)

    def test_report_detail_rejects_invalid_date(self):
        response = self.client.get("/api/v1/reports/not-a-date/")

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())

    def test_report_detail_returns_404_when_missing(self):
        response = self.client.get("/api/v1/reports/2026-12-07/")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"], "Report not found.")

    def test_anonymous_users_cannot_access_protected_endpoints(self):
        self.client.logout()

        protected_urls = [
            "/api/v1/auth/me/",
            "/api/v1/health/",
            "/api/v1/dashboard/overview/",
            "/api/v1/executions/",
            "/api/v1/reports/",
        ]

        for url in protected_urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertIn(response.status_code, (401, 403))

    def test_current_user_returns_authenticated_user(self):
        response = self.client.get("/api/v1/auth/me/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], self.test_user.pk)
        self.assertEqual(
            response.json()["username"],
            self.test_username,
        )
        self.assertTrue(response.json()["is_staff"])
        self.assertFalse(response.json()["is_superuser"])

    def test_current_user_rejects_anonymous_user(self):
        self.client.logout()

        response = self.client.get("/api/v1/auth/me/")

        self.assertIn(response.status_code, (401, 403))

    def test_login_rejects_invalid_credentials(self):
        response = self.client.post(
            "/api/v1/auth/login/",
            data=json.dumps({
                "username": self.test_username,
                "password": "incorrect-password",
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertIn("error", response.json())

    def test_login_requires_csrf_token(self):
        from django.test import Client

        csrf_client = Client(enforce_csrf_checks=True)

        response = csrf_client.post(
            "/api/v1/auth/login/",
            data=json.dumps({
                "username": self.test_username,
                "password": self.test_password,
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_login_with_valid_credentials(self):
        from django.test import Client

        login_client = Client(enforce_csrf_checks=True)

        csrf_response = login_client.get("/api/v1/auth/csrf/")
        self.assertEqual(csrf_response.status_code, 200)

        csrf_token = login_client.cookies["csrftoken"].value

        response = login_client.post(
            "/api/v1/auth/login/",
            data=json.dumps({
                "username": self.test_username,
                "password": self.test_password,
            }),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["detail"], "Login successful.")
        self.assertEqual(
            response.json()["user"]["username"],
            self.test_username,
        )

    def test_logout(self):
        response = self.client.post("/api/v1/auth/logout/")

        self.assertEqual(response.status_code, 200)

        protected_response = self.client.get(
            "/api/v1/dashboard/overview/"
        )

        self.assertIn(protected_response.status_code, (401, 403))
