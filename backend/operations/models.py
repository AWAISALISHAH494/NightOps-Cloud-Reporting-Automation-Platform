from django.db import models


class ExecutionHistory(models.Model):
    """
    Read-only Django representation of the existing
    PostgreSQL execution_history table.
    """

    class Status(models.TextChoices):
        RUNNING = "RUNNING", "Running"
        SUCCESS = "SUCCESS", "Success"
        FAILED = "FAILED", "Failed"

    id = models.BigAutoField(primary_key=True)
    report_date = models.DateField()
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices)
    attempts = models.PositiveIntegerField(default=0)
    duration_seconds = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        null=True,
        blank=True,
    )
    error_message = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        managed = False
        db_table = "execution_history"
        ordering = ["-started_at"]

    def __str__(self):
        return f"Execution #{self.pk} - {self.status}"