import os,tempfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
_temp=tempfile.TemporaryDirectory()
os.environ['DATABASE_URL']='sqlite:///'+(Path(_temp.name)/'test.db').as_posix()
os.environ['DEMO_SEED']='true'
from backend.app.main import app
@pytest.fixture(scope='session')
def client():
    with TestClient(app) as c: yield c

def pytest_sessionfinish(session, exitstatus):
    from backend.app.database import engine
    engine.dispose()
    _temp.cleanup()

def pytest_sessionfinish(session, exitstatus):
    from backend.app.database import engine
    engine.dispose()
    _temp.cleanup()

@pytest.fixture(autouse=True)
def isolate_web_search_config(monkeypatch):
    monkeypatch.setenv("WEB_SEARCH_PROVIDER", "")
    monkeypatch.delenv("BRAVE_SEARCH_API_KEY", raising=False)

