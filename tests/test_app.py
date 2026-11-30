from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture(autouse=True)
def restore_activities():
    original_activities = deepcopy(activities)
    yield
    activities.clear()
    activities.update(original_activities)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_get_activities_returns_activity_data(client):
    # Arrange
    activity_name = "Chess Club"

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert (
        response.json()[activity_name]["participants"]
        == activities[activity_name]["participants"]
    )


def test_signup_adds_participant_and_updates_activity_listing(client):
    # Arrange
    activity_name = "Soccer Team"
    email = "new.student@example.edu"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )
    activities_response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {activity_name}"}
    assert email in activities_response.json()[activity_name]["participants"]


def test_signup_rejects_duplicate_participant(client):
    # Arrange
    activity_name = "Chess Club"
    email = activities[activity_name]["participants"][0]

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up for this activity"
    assert activities[activity_name]["participants"].count(email) == 1


def test_signup_returns_not_found_for_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Activity"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup",
        params={"email": "new.student@example.edu"},
    )

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_participant_and_updates_activity_listing(client):
    # Arrange
    activity_name = "Soccer Team"
    email = "registered.student@example.edu"
    activities[activity_name]["participants"].extend([email, email])

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params={"email": email},
    )
    activities_response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from {activity_name}"}
    assert email not in activities_response.json()[activity_name]["participants"]


@pytest.mark.parametrize(
    ("activity_name", "email"),
    [
        ("Unknown Activity", "student@example.edu"),
        ("Soccer Team", "not.registered@example.edu"),
    ],
)
def test_unregister_returns_not_found_for_unknown_activity_or_participant(
    client, activity_name, email
):
    # Arrange
    request_params = {"email": email}

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup",
        params=request_params,
    )

    # Assert
    assert response.status_code == 404
    expected_detail = (
        "Activity not found"
        if activity_name == "Unknown Activity"
        else "Student is not signed up for this activity"
    )
    assert response.json()["detail"] == expected_detail
