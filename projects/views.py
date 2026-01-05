from django.db.models import Q
from rest_framework import viewsets, permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.decorators import action
from .tasks import send_task_assigned_email

from .models import (
    Team,
    Project,
    BoardColumn,
    Task,
    Comment,
    ActivityLog,
)
from .serializers import (
    TeamSerializer,
    ProjectSerializer,
    ProjectDetailSerializer,
    BoardColumnSerializer,
    TaskSerializer,
    CommentSerializer,
    ActivityLogSerializer,
)


def user_in_team(user, team):
    """
    Helper to check if a user belongs to a given team.
    """
    if not user.is_authenticated:
        return False
    if team.owner_id == user.id:
        return True
    return team.members.filter(id=user.id).exists()


class TeamViewSet(viewsets.ModelViewSet):
    """
    CRUD for teams that the authenticated user owns or is a member of.
    """

    serializer_class = TeamSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return Team.objects.filter(Q(owner=user) | Q(members=user)).distinct()

    def perform_create(self, serializer):
        team = serializer.save(owner=self.request.user)
        # Ensure owner is also in members list
        team.members.add(self.request.user)


class ProjectViewSet(viewsets.ModelViewSet):
    """
    CRUD for projects belonging to teams of the authenticated user.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return Project.objects.filter(
            Q(team__owner=user) | Q(team__members=user)
        ).distinct()

    def get_serializer_class(self):
        if self.action == "retrieve":
            # For project detail we include columns and tasks
            return ProjectDetailSerializer
        return ProjectSerializer

    def perform_create(self, serializer):
        team = serializer.validated_data.get("team")
        if not user_in_team(self.request.user, team):
            raise PermissionDenied("You are not a member of this team.")
        serializer.save()

    def perform_update(self, serializer):
        team = serializer.validated_data.get("team") or self.get_object().team
        if not user_in_team(self.request.user, team):
            raise PermissionDenied("You are not a member of this team.")
        serializer.save()


class BoardColumnViewSet(viewsets.ModelViewSet):
    """
    CRUD for board columns (Kanban lanes) for projects of the user.
    """

    serializer_class = BoardColumnSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return BoardColumn.objects.filter(
            Q(project__team__owner=user) | Q(project__team__members=user)
        ).distinct()

    def perform_create(self, serializer):
        project = serializer.validated_data.get("project")
        if not user_in_team(self.request.user, project.team):
            raise PermissionDenied("You are not a member of this team.")
        serializer.save()

    def perform_update(self, serializer):
        project = serializer.validated_data.get("project") or self.get_object().project
        if not user_in_team(self.request.user, project.team):
            raise PermissionDenied("You are not a member of this team.")
        serializer.save()


class TaskViewSet(viewsets.ModelViewSet):
    """
    CRUD for tasks with filtering, searching, and ordering.
    """

    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = (
        "project",
        "column",
        "priority",
        "assignee",
        "is_completed",
    )
    search_fields = ("title", "description")
    ordering_fields = ("created_at", "updated_at", "due_date", "priority")

    def get_queryset(self):
        user = self.request.user
        return (
            Task.objects.filter(
                Q(project__team__owner=user) | Q(project__team__members=user)
            )
            .select_related("project", "column", "assignee", "created_by")
            .prefetch_related("comments")
        )

    def perform_create(self, serializer):
        column = serializer.validated_data.get("column")
        if column is None:
            raise PermissionDenied("Column is required.")
        if not user_in_team(self.request.user, column.project.team):
            raise PermissionDenied("You are not a member of this team.")

        task = serializer.save(
            created_by=self.request.user,
            project=column.project,
        )

        ActivityLog.objects.create(
            project=task.project,
            task=task,
            user=self.request.user,
            action=ActivityLog.ActionType.TASK_CREATED,
            message=f"Task '{task.title}' created in column '{task.column.name}'.",
        )

        # Trigger async email notification if the task has an assignee
        if task.assignee:
            send_task_assigned_email.delay(task.id)

    def perform_update(self, serializer):
        instance = self.get_object()
        old_column = instance.column
        old_assignee = instance.assignee
        user = self.request.user

        # Ensure user has access
        if not user_in_team(user, instance.project.team):
            raise PermissionDenied("You are not a member of this team.")

        task = serializer.save()
        action = ActivityLog.ActionType.TASK_UPDATED
        message = "Task updated."

        if old_column != task.column:
            action = ActivityLog.ActionType.TASK_MOVED
            message = (
                f"Task moved from '{old_column.name}' " f"to '{task.column.name}'."
            )

        ActivityLog.objects.create(
            project=task.project,
            task=task,
            user=user,
            action=action,
            message=message,
        )

        # If assignee changed and is not null, send async notification
        if task.assignee and task.assignee != old_assignee:
            send_task_assigned_email.delay(task.id)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """
        Custom action to mark a task as completed.
        """
        task = self.get_object()
        if not user_in_team(request.user, task.project.team):
            raise PermissionDenied("You are not a member of this team.")

        task.is_completed = True
        task.save(update_fields=["is_completed", "updated_at"])

        ActivityLog.objects.create(
            project=task.project,
            task=task,
            user=request.user,
            action=ActivityLog.ActionType.TASK_UPDATED,
            message=f"Task '{task.title}' marked as completed.",
        )

        serializer = self.get_serializer(task)
        return Response(serializer.data)


class CommentViewSet(viewsets.ModelViewSet):
    """
    CRUD for comments on tasks.
    """

    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return Comment.objects.filter(
            Q(task__project__team__owner=user) | Q(task__project__team__members=user)
        ).select_related("task", "author")

    def perform_create(self, serializer):
        task = serializer.validated_data.get("task")
        if not user_in_team(self.request.user, task.project.team):
            raise PermissionDenied("You are not a member of this team.")

        comment = serializer.save(author=self.request.user)

        ActivityLog.objects.create(
            project=comment.task.project,
            task=comment.task,
            user=self.request.user,
            action=ActivityLog.ActionType.COMMENT_ADDED,
            message=f"Comment added on task '{comment.task.title}'.",
        )


class ActivityLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only viewset for activity logs.
    """

    serializer_class = ActivityLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = ActivityLog.objects.filter(
            Q(project__team__owner=user) | Q(project__team__members=user)
        ).select_related("project", "task", "user")

        project_id = self.request.query_params.get("project")
        if project_id:
            qs = qs.filter(project_id=project_id)

        return qs
