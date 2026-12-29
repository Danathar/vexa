from fastapi.testclient import TestClient
from crm.api import create_app


def test_liveness_does_not_require_a_user_credential():
    def identity(): raise AssertionError('Liveness must not authenticate')
    response=TestClient(create_app(None,identity,"one")).get('/health')
    assert response.status_code==200
    assert response.json()=={'status':'ok','domain':'crm'}


def test_readiness_answers_ok_while_the_database_answers():
    from sqlalchemy import create_engine
    from crm.store import Store
    app=create_app(Store(create_engine('sqlite://')),lambda: None,'one')
    response=TestClient(app).get('/ready')
    assert response.status_code==200
    assert response.json()=={'status':'ok','domain':'crm'}


def test_readiness_is_503_when_the_database_does_not_answer():
    from sqlalchemy import create_engine
    from crm.store import Store
    engine=create_engine('sqlite:////nonexistent-dir/crm.db')
    response=TestClient(create_app(Store(engine),lambda: None,'one')).get('/ready')
    assert response.status_code==503
    assert response.json()['reason']=='database_unavailable'
    # liveness is unchanged: the process is up even though its database is not
    assert TestClient(create_app(Store(engine),lambda: None,'one')).get('/health').status_code==200


def test_readiness_stays_served_when_the_crm_is_switched_off(monkeypatch):
    from sqlalchemy import create_engine
    from crm.store import Store
    monkeypatch.setenv('VEXA_FEATURES','')
    app=create_app(Store(create_engine('sqlite://')),lambda: None,'one')
    assert TestClient(app).get('/ready').status_code==200
