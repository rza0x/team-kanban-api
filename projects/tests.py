from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Team, Project, BoardColumn, Task, ActivityLog


User = get_user_model()


class ProjectFlowTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="kanbanuser",
            email="kanban@example.com",
            password="strongpassword123",
        )
        # Force authentication without going through JWT for these tests
        self.client.force_authenticate(user=self.user)

        self.teams_url = "/api/teams/"
        self.projects_url = "/api/projects/"
        self.columns_url = "/api/columns/"
        self.tasks_url = "/api/tasks/"

    def test_create_team_and_owner_is_member(self):
        payload = {"name": "Dev Team"}
        response = self.client.post(self.teams_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        team_id = response.data["id"]
        team = Team.objects.get(id=team_id)

        self.assertEqual(team.owner, self.user)
        self.assertIn(self.user, team.members.all())

    def test_create_project_for_team(self):
        team = Team.objects.create(name="Backend Team", owner=self.user)
        team.members.add(self.user)

        payload = {
            "team": team.id,
            "name": "Kanban API",
            "description": "Main project",
        }
        response = self.client.post(self.projects_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        project_id = response.data["id"]
        project = Project.objects.get(id=project_id)
        self.assertEqual(project.team, team)
        self.assertEqual(project.name, "Kanban API")

    def test_user_cannot_create_project_for_foreign_team(self):
        other_owner = User.objects.create_user(
            username="otherowner",
            email="other@example.com",
            password="strongpassword123",
        )
        foreign_team = Team.objects.create(name="Other Team", owner=other_owner)

        payload = {
            "team": foreign_team.id,
            "name": "Forbidden Project",
            "description": "Should not be allowed",
        }
        response = self.client.post(self.projects_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_column_and_task_and_activity_log(self):
        # Prepare team and project
        team = Team.objects.create(name="Test Team", owner=self.user)
        team.members.add(self.user)

        project = Project.objects.create(
            team=team,
            name="Test Project",
            description="Project for testing",
        )

        # Create column
        column_payload = {
            "project": project.id,
            "name": "TODO",
            "position": 1,
        }
        column_response = self.client.post(
            self.columns_url, column_payload, format="json"
        )
        self.assertEqual(column_response.status_code, status.HTTP_201_CREATED)
        column_id = column_response.data["id"]
        column = BoardColumn.objects.get(id=column_id)

        # Create task
        task_payload = {
            "project": project.id,  # will be aligned with column.project in model save
            "column": column.id,
            "title": "Implement API tests",
            "description": "Write tests for Kanban API",
            "priority": "high",
        }
        task_response = self.client.post(self.tasks_url, task_payload, format="json")
        self.assertEqual(task_response.status_code, status.HTTP_201_CREATED)

        task_id = task_response.data["id"]
        task = Task.objects.get(id=task_id)

        self.assertEqual(task.project, project)
        self.assertEqual(task.column, column)
        self.assertEqual(task.created_by, self.user)

        # Check that an activity log entry was created
        logs = ActivityLog.objects.filter(
            project=project,
            task=task,
            action=ActivityLog.ActionType.TASK_CREATED,
        )
        self.assertTrue(logs.exists())

    def test_complete_task_via_custom_action(self):
        team = Team.objects.create(name="Team", owner=self.user)
        team.members.add(self.user)

        project = Project.objects.create(
            team=team,
            name="Project",
            description="Project",
        )
        column = BoardColumn.objects.create(
            project=project,
            name="TODO",
            position=1,
        )
        task = Task.objects.create(
            project=project,
            column=column,
            title="Finish docs",
            description="Write documentation",
            created_by=self.user,
        )

        url = f"/api/tasks/{task.id}/complete/"
        response = self.client.post(url, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        task.refresh_from_db()
        self.assertTrue(task.is_completed)

        logs = ActivityLog.objects.filter(
            project=project,
            task=task,
        )
        self.assertTrue(logs.exists())
