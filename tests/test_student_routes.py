from tests.conftest import make_sample_student


def test_app_startup_and_empty_dashboard(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Dashboard Overview" in response.data
    assert b"No students registered yet" in response.data


def test_students_list_empty_state(client):
    response = client.get("/students/")
    assert response.status_code == 200
    assert b"Your student directory is empty" in response.data


def test_add_view_edit_delete_student_flow(client):
    # GET add page
    assert client.get("/students/add").status_code == 200

    # POST valid student
    add_response = client.post(
        "/students/add",
        data=make_sample_student(),
        follow_redirects=True,
    )
    assert add_response.status_code == 200
    assert b"Aarav Sharma" in add_response.data
    assert b"was added successfully" in add_response.data

    # Duplicate roll number rejected
    dup_roll = client.post(
        "/students/add",
        data=make_sample_student(email="different@example.edu"),
    )
    assert dup_roll.status_code == 400
    assert b"A student with this roll number already exists." in dup_roll.data

    # Duplicate email rejected
    dup_email = client.post(
        "/students/add",
        data=make_sample_student(roll_number="CS-2026-002"),
    )
    assert dup_email.status_code == 400
    assert b"A student with this email address already exists." in dup_email.data

    # Dashboard shows updated counts
    dash = client.get("/")
    assert dash.status_code == 200
    assert b"Aarav Sharma" in dash.data

    # Edit student
    edit_page = client.get("/students/1/edit")
    assert edit_page.status_code == 200
    assert b"Aarav Sharma" in edit_page.data

    edit_response = client.post(
        "/students/1/edit",
        data=make_sample_student(full_name="Aarav Updated", status="Inactive"),
        follow_redirects=True,
    )
    assert edit_response.status_code == 200
    assert b"Aarav Updated" in edit_response.data
    assert b"Inactive" in edit_response.data
    assert b"was updated successfully" in edit_response.data

    # Delete rejects GET (POST only)
    assert client.get("/students/1/delete").status_code == 405

    # Delete succeeds with POST
    delete_response = client.post("/students/1/delete", follow_redirects=True)
    assert delete_response.status_code == 200
    assert b"was deleted successfully" in delete_response.data
    assert client.get("/students/1").status_code == 404


def test_invalid_form_submission_preserves_values(client):
    response = client.post(
        "/students/add",
        data=make_sample_student(
            full_name="Test User",
            email="not-valid-email",
            year_of_study="99",
        ),
    )
    assert response.status_code == 400
    assert b"Please enter a valid email address." in response.data
    assert b"Year of study must be between 1 and 6." in response.data
    assert b"Test User" in response.data


def test_search_and_filter_routes(client):
    client.post(
        "/students/add",
        data=make_sample_student(
            roll_number="CS-101",
            full_name="Divya Rao",
            email="divya@example.edu",
            department="Computer Science",
            course="B.Tech CSE",
            status="Active",
        ),
        follow_redirects=True,
    )
    client.post(
        "/students/add",
        data=make_sample_student(
            roll_number="ME-202",
            full_name="Karan Verma",
            email="karan@example.edu",
            department="Mechanical",
            course="B.Tech ME",
            status="Inactive",
        ),
        follow_redirects=True,
    )

    resp_search = client.get("/students/?q=Divya")
    assert resp_search.status_code == 200
    assert b"Divya Rao" in resp_search.data
    assert b"Karan Verma" not in resp_search.data

    resp_filter = client.get("/students/?department=Mechanical&status=Inactive")
    assert resp_filter.status_code == 200
    assert b"Karan Verma" in resp_filter.data
    assert b"Divya Rao" not in resp_filter.data


def test_404_error_pages(client):
    missing_page = client.get("/this-route-does-not-exist")
    assert missing_page.status_code == 404
    assert b"Page or Student Not Found" in missing_page.data

    missing_student = client.get("/students/99999")
    assert missing_student.status_code == 404
    assert b"Page or Student Not Found" in missing_student.data

    non_int_id = client.get("/students/abc")
    assert non_int_id.status_code == 404


def test_csrf_protection_enforced_when_enabled(csrf_app):
    client = csrf_app.test_client()
    response = client.post("/auth/login", data={"identifier": "test_admin", "password": "wrong"})
    # Our CSRF error handler redirects with a warning flash message
    assert response.status_code == 302
    follow = client.get(response.headers["Location"])
    assert b"token was invalid" in follow.data
