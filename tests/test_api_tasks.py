import time
from fastapi.testclient import TestClient

def test_health_check(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "HEALTHY"

def test_dashboard_ui_endpoint(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    assert "TaskPulse" in response.text
    assert "Cluster Dashboard" in response.text

def test_submit_and_query_task(client: TestClient):
    # 1. Submit a fast CSV task for quick API verification
    payload = {
        "task_type": "CSV_PROCESSING",
        "task_name": "API Fast Verification Task",
        "payload": {
            "dataset_name": "quick_test",
            "row_count": 200,
            "z_score_threshold": 2.0
        }
    }
    submit_resp = client.post("/api/v1/tasks/submit", json=payload)
    assert submit_resp.status_code == 202
    submit_data = submit_resp.json()
    task_id = submit_data["task_id"]
    assert task_id is not None

    # 2. Poll until completed (up to 10s)
    status_data = None
    for _ in range(20):
        time.sleep(0.5)
        status_resp = client.get(f"/api/v1/tasks/{task_id}")
        if status_resp.status_code == 200:
            status_data = status_resp.json()
            if status_data["status"] in ["COMPLETED", "FAILED"]:
                break

    assert status_data is not None
    assert status_data["id"] == task_id
    assert status_data["status"] == "COMPLETED"
    assert status_data["progress_percentage"] == 100
    assert status_data["download_url"] is not None

def test_list_tasks(client: TestClient):
    response = client.get("/api/v1/tasks?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "tasks" in data
    assert isinstance(data["tasks"], list)

def test_system_metrics(client: TestClient):
    response = client.get("/api/v1/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "total_tasks" in data
    assert "completed_tasks" in data
    assert "success_rate_percentage" in data
    assert "system_health" in data
