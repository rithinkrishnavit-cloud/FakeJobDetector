from django.db import models
from django.contrib.auth.models import User


class JobCheckHistory(models.Model):
    RESULT_CHOICES = [
        ("Real", "Real"),
        ("Suspicious", "Suspicious"),
        ("Fake", "Fake"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job_text = models.TextField()
    result = models.CharField(max_length=20, choices=RESULT_CHOICES)
    risk_score = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.result} ({self.risk_score})"


class BookmarkedJob(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job_text = models.TextField()
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "job_text"], name="unique_user_job_bookmark"
            )
        ]

    def __str__(self):
        return f"{self.user.username} - bookmark"
