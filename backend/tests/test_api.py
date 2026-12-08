def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "hf_model_loaded" in data
    assert "mode" in data


def test_detect_endpoint_returns_full_result(client, sample_image_bytes):
    resp = client.post(
        "/detect",
        files={"file": ("test.jpg", sample_image_bytes, "image/jpeg")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "ai_probability" in data
    assert "human_probability" in data
    assert data["verdict"] in ("AI Generated", "Human", "AI Edited", "Unknown")
    assert data["metadata"]["width"] == 128
    assert isinstance(data["explanation"], list) and len(data["explanation"]) > 0


def test_detect_endpoint_rejects_bad_file(client):
    resp = client.post(
        "/detect",
        files={"file": ("bad.txt", b"hello world", "text/plain")},
    )
    assert resp.status_code == 400


def test_history_endpoint_after_detect(client, sample_image_bytes):
    client.post("/detect", files={"file": ("h.jpg", sample_image_bytes, "image/jpeg")})
    resp = client.get("/history")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] >= 1
    assert len(data["items"]) >= 1


def test_delete_history_item(client, sample_image_bytes):
    detect_resp = client.post("/detect", files={"file": ("d.jpg", sample_image_bytes, "image/jpeg")})
    record_id = detect_resp.json()["id"]
    del_resp = client.delete(f"/history/{record_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["deleted"] is True

    del_again = client.delete(f"/history/{record_id}")
    assert del_again.status_code == 404
