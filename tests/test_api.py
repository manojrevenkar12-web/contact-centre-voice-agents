import json

import pytest
from fastapi.testclient import TestClient

from voiceagents.api.app import create_app
from voiceagents.lab.designs import automatable


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app(automatable()))


def test_health_and_metrics(client: TestClient) -> None:
    assert client.get("/healthz").json()["ok"]
    assert "voice_turns_total" in client.get("/metrics").text


def test_limit_change_over_http(client: TestClient) -> None:
    r = client.post("/v1/calls", json={})
    assert r.status_code == 201
    cid = r.json()["call_id"]
    t = client.post(f"/v1/calls/{cid}/utterances", json={"text": "kunt u mijn pinlimiet aanpassen naar 1.500 per dag"}).json()
    assert t["act"] == "app"
    assert client.post(f"/v1/calls/{cid}/utterances", json={"text": "hallo"}).status_code == 409
    t = client.post(f"/v1/calls/{cid}/app-confirmation", json={"confirmed": True}).json()
    assert t["act"] == "yes_no" and t["confirm"]["amount"] == 1500
    t = client.post(f"/v1/calls/{cid}/utterances", json={"text": "ja"}).json()
    assert t["tool_calls"] == 1
    call = client.get(f"/v1/calls/{cid}").json()
    assert call["tool_calls"][0]["args"]["amount"] == 1500 and call["verified_level"] == 2


def test_stream_sends_one_event_per_sentence(client: TestClient) -> None:
    cid = client.post("/v1/calls", json={}).json()["call_id"]
    r = client.post(f"/v1/calls/{cid}/utterances:stream", json={"text": "de geldautomaat heeft mijn pas ingeslikt"})
    events = [b for b in r.text.split("\n\n") if b]
    kinds = [e.split("\n")[0] for e in events]
    assert kinds[-1] == "event: turn" and kinds.count("event: sentence") >= 2
    last = json.loads(events[-1].split("data: ", 1)[1])
    assert last["act"] == "anything_else"


def test_errors_are_json(client: TestClient) -> None:
    r = client.post("/v1/calls/nope/utterances", json={"text": "ja"})
    assert r.status_code == 404 and r.json() == {"error": "unknown call"}
    assert client.post("/v1/calls/x/utterances", json={"text": ""}).status_code == 422


def test_acs_events_map_to_play_and_transfer(client: TestClient) -> None:
    connected = {
        "type": "Microsoft.Communication.CallConnected",
        "data": {"callConnectionId": "acs-1", "caller": {"phoneNumber": {"value": "+31600000000"}}},
    }
    r = client.post("/acs/events", json=[connected]).json()["results"][0]
    assert r["actions"][0]["type"] == "play" and r["actions"][-1]["type"] == "startRecognizing"
    said = {
        "type": "Microsoft.Communication.RecognizeCompleted",
        "data": {"callConnectionId": "acs-1", "speechResult": {"speech": "ik wil een klacht indienen"}},
    }
    r = client.post("/acs/events", json=said).json()["results"][0]
    assert r["actions"][-1]["type"] == "transfer" and r["actions"][-1]["context"]["intent"] == "complaint"
