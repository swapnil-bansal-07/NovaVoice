import os
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from flask import Flask, request, jsonify
from flask_cors import CORS
from google_auth_oauthlib.flow import Flow
from calendar_tool import book_meeting, check_availability, get_upcoming_events, delete_meeting

app = Flask(__name__)
CORS(app)

# Global flow object to store OAuth state
oauth_flow = None

@app.route('/api/save_credentials', methods=['POST'])
def handle_save_credentials():
    global oauth_flow
    data = request.json
    client_id = data.get('client_id', '').strip() if isinstance(data.get('client_id'), str) else ''
    client_secret = data.get('client_secret', '').strip() if isinstance(data.get('client_secret'), str) else ''
    
    if not client_id or not client_secret:
        return jsonify({"status": "error", "message": "Missing Client ID or Secret"}), 400
        
    print(f"\n[API REQUEST] Saving Google Calendar OAuth Credentials (ID: {client_id[:10]}...)")
    
    # Save to .env file
    env_content = f"GOOGLE_CLIENT_ID={client_id}\nGOOGLE_CLIENT_SECRET={client_secret}\n"
    with open('.env', 'w', encoding='utf-8') as f:
        f.write(env_content)
        
    os.environ["GOOGLE_CLIENT_ID"] = client_id
    os.environ["GOOGLE_CLIENT_SECRET"] = client_secret
    os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
    
    client_config = {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
        }
    }
    
    try:
        oauth_flow = Flow.from_client_config(
            client_config,
            scopes=['https://www.googleapis.com/auth/calendar.events'],
            redirect_uri="http://localhost:5000/auth/callback"
        )
        auth_url, _ = oauth_flow.authorization_url(prompt='consent')
        print(f"[API RESPONSE] Auth URL generated successfully.")
        return jsonify({"status": "success", "auth_url": auth_url})
    except Exception as e:
        print(f"[API ERROR] {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/auth/callback', methods=['GET'])
def handle_oauth_callback():
    global oauth_flow
    if not oauth_flow:
        return "❌ OAuth flow not initialized. Please save your credentials again from the web interface."
    try:
        oauth_flow.fetch_token(authorization_response=request.url)
        creds = oauth_flow.credentials
        with open('token.json', 'w', encoding='utf-8') as f:
            f.write(creds.to_json())
        print("[OAUTH] Successfully generated and saved token.json!")
        return """
        <div style="font-family: Inter, sans-serif; max-width: 500px; margin: 80px auto; padding: 30px; background: #0f172a; color: #f8fafc; border-radius: 16px; border: 1px solid #334155; text-align: center;">
          <h2 style="color: #22c55e; margin-top: 0;">✅ Google Calendar Connected!</h2>
          <p style="color: #94a3b8; line-height: 1.6;">Your <code>token.json</code> file has been generated and saved successfully. NovaVoice is now authenticated with your Google Calendar.</p>
          <button onclick="window.close()" style="margin-top: 20px; padding: 12px 24px; background: #8b5cf6; color: white; border: none; border-radius: 8px; font-weight: 600; cursor: pointer;">Close Window</button>
        </div>
        """
    except Exception as e:
        print(f"[OAUTH ERROR] {e}")
        return f"❌ Error during OAuth token exchange: {e}"

@app.route('/api/book_meeting', methods=['POST'])
def handle_booking():
    data = request.json
    print(f"\n[API REQUEST] Booking '{data.get('title')}' at {data.get('date_time')}")
    result = book_meeting(
        date_time_iso=data.get('date_time'),
        name=data.get('guest_email'),
        title=data.get('title'),
        guest_name=data.get('guest_name')
    )
    print(f"[API RESPONSE] {result}")
    return jsonify({"result": result})


@app.route('/api/delete_meeting', methods=['POST'])
def handle_deletion():
    data = request.json
    print(f"\n[API REQUEST] Deleting meeting: {data.get('title')} (ID: {data.get('event_id')})")
    result = delete_meeting(title=data.get('title'), event_id=data.get('event_id'), date_iso=data.get('date_time'))
    print(f"[API RESPONSE] {result}")
    return jsonify({"result": result})

@app.route('/api/check_availability', methods=['POST'])
def handle_availability():
    data = request.json
    print(f"\n[API REQUEST] Checking availability for {data.get('date')}")
    result = check_availability(date_iso=data.get('date'))
    print(f"[API RESPONSE] {result}")
    return jsonify({"result": result})

@app.route('/api/upcoming_events', methods=['GET'])
def handle_upcoming_events():
    print("\n[API REQUEST] Fetching upcoming events...")
    events = get_upcoming_events()
    print(f"[API RESPONSE] {len(events)} events found")
    return jsonify({"events": events})

if __name__ == '__main__':
    print("[READY] Local API Bridge running on http://127.0.0.1:5000")
    app.run(port=5000)