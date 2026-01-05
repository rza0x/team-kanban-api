from django.contrib import admin

from .models import (
    Team,
    Project,
    BoardColumn,
    Task,
    Comment,
    ActivityLog,
)


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "owner", "created_at")
    search_fields = ("name", "owner__username")
    list_filter = ("created_at",)
    filter_horizontal = ("members",)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "team", "is_archived", "created_at")
    search_fields = ("name", "team__name")
    list_filter = ("is_archived", "created_at")


@admin.register(BoardColumn)
class BoardColumnAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "project", "position")
    list_editable = ("position",)
    list_filter = ("project",)
    search_fields = ("name", "project__name")


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "project",
        "column",
        "priority",
        "assignee",
        "due_date",
        "is_completed",
    )
    list_filter = ("project", "priority", "is_completed", "column")
    search_fields = ("title", "description", "assignee__username")
    autocomplete_fields = ("assignee", "created_by", "project", "column")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("id", "task", "author", "created_at")
    search_fields = ("task__title", "author__username", "content")


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("id", "project", "task", "user", "action", "created_at")
    list_filter = ("action", "created_at", "project")
    search_fields = ("message", "project__name", "task__title", "user__username")
