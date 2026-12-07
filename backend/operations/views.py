import json
import logging
import os
from datetime import date
from json import JSONDecodeError
from pathlib import Path

from django.db import DatabaseError, connection
from django.db.models import Avg, Count, Q
from rest_framework import generics
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ExecutionHistory
from .serializers import ExecutionHistorySerializer

logger = logging.getLogger(__name__)

# In Docker this comes from the REPORT_DIR environment variable.
# Locally it resolves to the project's reports/daily directory.
REPORT_DIR = Path(
    os.getenv(
        "REPORT_DIR",
        Path(__file__).resolve().parents[2] / "reports" / "daily",
    )
)


class DatabaseHealthView(APIView):
    """
    Check that Django can execute a query against PostgreSQL.
    """


    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()

            return Response({
                "status": "healthy",
                "database": "connected",
            })

        except DatabaseError:
            logger.exception("NightOps database health check failed")

            return Response(
                {
                    "status": "unhealthy",
                    "database": "unavailable",
                },
                status=503,
            )


class ReportListView(APIView):
    """
    Return the dates for which JSON reports are available.
    """


    def get(self, request):
        reports = []

        if REPORT_DIR.exists():
            for report_file in REPORT_DIR.glob("*/report_*.json"):
                report_date = report_file.parent.name

                try:
                    parsed_date = date.fromisoformat(report_date)
                except ValueError:
                    continue

                expected_name = f"report_{parsed_date.isoformat()}.json"

                if report_file.name != expected_name:
                    continue

                reports.append({
                    "report_date": parsed_date.isoformat(),
                    "url": f"/api/v1/reports/{parsed_date.isoformat()}/",
                })

        reports.sort(
            key=lambda item: item["report_date"],
            reverse=True,
        )

        return Response({
            "count": len(reports),
            "reports": reports,
        })


class ReportDetailView(APIView):
    """
    Return the generated JSON report for a specific date.
    """


    def get(self, request, report_date):
        try:
            parsed_date = date.fromisoformat(report_date)
        except ValueError:
            return Response(
                {"error": "Invalid date. Use YYYY-MM-DD."},
                status=400,
            )

        if parsed_date.isoformat() != report_date:
            return Response(
                {"error": "Invalid date. Use YYYY-MM-DD."},
                status=400,
            )

        report_file = (
            REPORT_DIR
            / parsed_date.isoformat()
            / f"report_{parsed_date.isoformat()}.json"
        )

        if not report_file.is_file():
            return Response(
                {"error": "Report not found."},
                status=404,
            )

        try:
            with report_file.open("r", encoding="utf-8") as file:
                report_data = json.load(file)

        except (JSONDecodeError, UnicodeDecodeError):
            logger.exception(
                "Invalid JSON report for date %s",
                parsed_date,
            )
            return Response(
                {"error": "The report file is invalid."},
                status=500,
            )

        except OSError:
            logger.exception(
                "Unable to read report for date %s",
                parsed_date,
            )
            return Response(
                {"error": "Unable to read the report."},
                status=500,
            )

        return Response(report_data)


class ExecutionPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100

    def paginate_queryset(self, queryset, request, view=None):
        raw_page_size = request.query_params.get("page_size")

        if raw_page_size is not None:
            try:
                requested_size = int(raw_page_size)
            except (TypeError, ValueError):
                raise ValidationError({
                    "page_size": "Must be a whole number between 1 and 100."
                })

            if not 1 <= requested_size <= self.max_page_size:
                raise ValidationError({
                    "page_size": "Must be between 1 and 100."
                })

        return super().paginate_queryset(queryset, request, view)


class ExecutionHistoryListView(generics.ListAPIView):
    serializer_class = ExecutionHistorySerializer
    pagination_class = ExecutionPagination

    def get_queryset(self):
        queryset = ExecutionHistory.objects.all()

        status = self.request.query_params.get("status")
        report_date = self.request.query_params.get("report_date")

        allowed_statuses = {
            choice for choice, label in ExecutionHistory.Status.choices
        }

        if status:
            normalized_status = status.upper()

            if normalized_status not in allowed_statuses:
                raise ValidationError({
                    "status": (
                        "Must be one of: "
                        + ", ".join(sorted(allowed_statuses))
                    )
                })

            queryset = queryset.filter(status=normalized_status)

        if report_date:
            try:
                parsed_date = date.fromisoformat(report_date)
            except ValueError:
                raise ValidationError({
                    "report_date": "Use a valid date in YYYY-MM-DD format."
                })

            if parsed_date.isoformat() != report_date:
                raise ValidationError({
                    "report_date": "Use a valid date in YYYY-MM-DD format."
                })

            queryset = queryset.filter(report_date=parsed_date)

        return queryset


class ExecutionHistoryDetailView(generics.RetrieveAPIView):
    queryset = ExecutionHistory.objects.all()
    serializer_class = ExecutionHistorySerializer


class DashboardOverviewView(APIView):

    def get(self, request):
        metrics = ExecutionHistory.objects.aggregate(
            total=Count("id"),
            successful=Count("id", filter=Q(status="SUCCESS")),
            failed=Count("id", filter=Q(status="FAILED")),
            running=Count("id", filter=Q(status="RUNNING")),
            average_duration=Avg("duration_seconds"),
        )

        completed = metrics["successful"] + metrics["failed"]

        success_rate = (
            round((metrics["successful"] / completed) * 100, 2)
            if completed
            else 0.0
        )

        average_duration = metrics["average_duration"]
        recent_executions = ExecutionHistory.objects.all()[:5]

        return Response({
            "total_executions": metrics["total"],
            "successful_executions": metrics["successful"],
            "failed_executions": metrics["failed"],
            "running_executions": metrics["running"],
            "completed_executions": completed,
            "success_rate": success_rate,
            "average_duration_seconds": (
                round(float(average_duration), 3)
                if average_duration is not None
                else None
            ),
            "recent_executions": ExecutionHistorySerializer(
                recent_executions,
                many=True,
            ).data,
        })
