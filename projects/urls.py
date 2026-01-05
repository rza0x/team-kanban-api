from rest_framework.routers import DefaultRouter

from .views import (
    TeamViewSet,
    ProjectViewSet,
    BoardColumnViewSet,
    TaskViewSet,
    CommentViewSet,
    ActivityLogViewSet,
)

router = DefaultRouter()
router.register("teams", TeamViewSet, basename="team")
router.register("projects", ProjectViewSet, basename="project")
router.register("columns", BoardColumnViewSet, basename="column")
router.register("tasks", TaskViewSet, basename="task")
router.register("comments", CommentViewSet, basename="comment")
router.register("activity-logs", ActivityLogViewSet, basename="activity-log")

urlpatterns = router.urls
