from tentacles.web import create_app


def test_inbox_and_subscribe_flow(app):
    client = create_app(app).test_client()
    home = client.get("/")
    assert home.status_code == 200
    assert b"Tentacles" in home.data

    added = client.post("/subscriptions", data={"url": "https://example.com/news.xml", "source_type": "auto"}, follow_redirects=True)
    assert added.status_code == 200
    assert b"Example News" in added.data
    assert b"Octopuses" in added.data

    inbox = client.get("/")
    assert b"Why RSS still matters" in inbox.data


def test_demo_button(app):
    client = create_app(app).test_client()
    response = client.post("/demo", follow_redirects=True)
    assert response.status_code == 200
    assert app.counts()["subscriptions"] == 3
