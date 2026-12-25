from test_app import app, requests

failed = False


def fixture(model, key, brief, platform):
    global failed
    if platform.startswith("Instagram") and not failed:
        failed = True
        raise requests.Timeout()
    return brief["selection"].upper() or "Sample <b>text</b> 42"


app.provider.generate = fixture
app.app.run(port=5081)
