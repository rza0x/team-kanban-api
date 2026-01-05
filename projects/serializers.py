from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.serializers import UserSerializer
from .models import (
    Team,
    Project,
    BoardColumn,
    Task,
    Comment,
    ActivityLog,
)

User = get_user_model()


class TeamSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)
    members = UserSerializer(many=True, read_only=True)
    members_count = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = (
            "id",
            "name",
            "owner",
            "members",
            "members_count",
            "created_at",
        )
        read_only_fields = (
            "id",
            "owner",
            "members",
            "members_count",
            "created_at",
        )

    def get_members_count(self, obj):
        return obj.members.count()


class TaskSerializer(serializers.ModelSerializer):
    assignee_detail = UserSerializer(source="assignee", read_only=True)
    created_by_detail = UserSerializer(source="created_by", read_only=True)
    comments_count = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = (
            "id",
            "project",
            "column",
            "title",
            "description",
            "priority",
            "due_date",
            "assignee",
            "assignee_detail",
            "created_by",
            "created_by_detail",
            "is_completed",
            "created_at",
            "updated_at",
            "comments_count",
        )
        read_only_fields = (
            "id",
            "project",
            "created_by",
            "created_at",
            "updated_at",
            "comments_count",
            "assignee_detail",
            "created_by_detail",
        )

    def get_comments_count(self, obj):
        return obj.comments.count()

    def create(self, validated_data):
        """
        Ensure created_by is set from request user if not provided explicitly.
        """
        request = self.context.get("request")
        if request and not validated_data.get("created_by"):
            validated_data["created_by"] = request.user
        return super().create(validated_data)


class CommentSerializer(serializers.ModelSerializer):
    author_detail = UserSerializer(source="author", read_only=True)

    class Meta:
        model = Comment
        fields = (
            "id",
            "task",
            "author",
            "author_detail",
            "content",
            "created_at",
        )
        read_only_fields = (
            "id",
            "author",
            "author_detail",
            "created_at",
        )


class ActivityLogSerializer(serializers.ModelSerializer):
    user_detail = UserSerializer(source="user", read_only=True)

    class Meta:
        model = ActivityLog
        fields = (
            "id",
            "project",
            "task",
            "user",
            "user_detail",
            "action",
            "message",
            "created_at",
        )
        read_only_fields = (
            "id",
            "project",
            "task",
            "user",
            "user_detail",
            "action",
            "message",
            "created_at",
        )


class BoardColumnSerializer(serializers.ModelSerializer):
    tasks = TaskSerializer(many=True, read_only=True)

    class Meta:
        model = BoardColumn
        fields = (
            "id",
            "project",
            "name",
            "position",
            "tasks",
        )
        read_only_fields = ("id",)


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = (
            "id",
            "team",
            "name",
            "description",
            "is_archived",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
        )


class ProjectDetailSerializer(ProjectSerializer):
    columns = BoardColumnSerializer(many=True, read_only=True)

    class Meta(ProjectSerializer.Meta):
        fields = ProjectSerializer.Meta.fields + ("columns",)
