from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from django.contrib.auth import get_user_model

from .models import Task, ActivityLog

User = get_user_model()


@shared_task
def send_task_assigned_email(task_id: int) -> None:
    """
    Send an email notification to the assignee when a task is assigned.
    """
    try:
        task = Task.objects.select_related("assignee", "project", "project__team").get(
            id=task_id
        )
    except Task.DoesNotExist:
        return

    if not task.assignee or not task.assignee.email:
        # No assignee or no email set, nothing to do
        return

    subject = f"New task assigned: {task.title}"
    message_lines = [
        f"Hello {task.assignee.username},",
        "",
        f"You have been assigned a new task in project '{task.project.name}'.",
        "",
        f"Title: {task.title}",
        f"Description: {task.description or '-'}",
        f"Priority: {task.priority}",
        f"Due date: {task.due_date or 'N/A'}",
        "",
        f"Team: {task.project.team.name}",
        "",
        "This is an automated message.",
    ]
    message = "\n".join(message_lines)

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [task.assignee.email],
        fail_silently=True,
    )


@shared_task
def check_overdue_tasks() -> None:
    """
    Find tasks that are overdue and not completed,
    send a notification email to the assignee (if any),
    and create an activity log entry.
    """
    now = timezone.now()
    overdue_tasks = Task.objects.filter(
        due_date__lt=now,
        is_completed=False,
    ).select_related("assignee", "project", "project__team")

    for task in overdue_tasks:
        # Send email to assignee if available
        if task.assignee and task.assignee.email:
            subject = f"Task overdue: {task.title}"
            message_lines = [
                f"Hello {task.assignee.username},",
                "",
                "The following task is overdue:",
                "",
                f"Title: {task.title}",
                f"Project: {task.project.name}",
                f"Team: {task.project.team.name}",
                f"Due date: {task.due_date}",
                "",
                "Please review and update the task status.",
            ]
            message = "\n".join(message_lines)

            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [task.assignee.email],
                fail_silently=True,
            )

        # Log activity (only once per task + message)
        ActivityLog.objects.get_or_create(
            project=task.project,
            task=task,
            user=None,
            action=ActivityLog.ActionType.TASK_UPDATED,
            message=f"Task '{task.title}' is overdue.",
        )
