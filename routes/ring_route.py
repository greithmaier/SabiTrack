import os
import requests
from flask import Blueprint, jsonify
from db import save_ring_data

ring_bp = Blueprint("ring", __name__)

UH_CLIENT_ID = os.getenv("UH_CLIENT_ID")
UH_CLIENT_SECRET = os.getenv("UH_CLIENT_SECRET")

def get_access_token():
    url = "https://ops.ultrahuman.com/api/v1/client_application"
    data = {
        "client_id": UH_CLIENT_ID,
        "client_secret": UH_CLIENT_SECRET,
        "grant_type": "client_credentials",
        "redirect_uri": "https://sabitrack.onrender.com/",
        "name": "SabiTrack"
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json"
    }

    response = requests.post(url, data=data, headers=headers)
    
    print(f"Status code: {response.status_code}")
    print(f"Response headers: {response.headers}")
    print(f"Response text: {response.text}")

    try:
        response.raise_for_status()
        json_resp = response.json()
        print("Response JSON:", json_resp)
        return json_resp.get("access_token")
    except requests.HTTPError:
        print("Failed to get access token.")
        raise


@ring_bp.route("/ring/fetch", methods=["GET"])
def fetch_ring_data():
    token = get_access_token()
    headers = {"Authorization": f"Bearer {token}"}

    response = requests.get("https://api.ultrahuman.com/v1/fitness/ring-data", headers=headers)
    response.raise_for_status()
    results = response.json().get("data", [])

    for entry in results:
        save_ring_data({
            "user_id": entry.get("user_id"),
            "date": entry.get("date"),
            "sleep_score": entry.get("sleep_score"),
            "recovery_score": entry.get("recovery_score"),
            "movement_score": entry.get("movement_score"),
            "heart_rate": entry.get("heart_rate_avg"),
            "hrv": entry.get("hrv_avg"),
            "temperature": entry.get("temperature_deviation")
        })

    return jsonify({"status": "success", "entries_saved": len(results)})
