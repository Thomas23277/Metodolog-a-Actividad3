from fastapi import FastAPI


class TestAppStartup:
    def test_create_app_returns_fastapi_instance(self, app: FastAPI):
        assert isinstance(app, FastAPI)
        assert app.title == "activia-trace"
        assert app.version == "0.1.0"

    def test_health_route_registered(self, app: FastAPI):
        routes = [r.path for r in app.routes]
        assert "/health" in routes
