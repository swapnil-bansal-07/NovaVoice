import os
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import datetime
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from dotenv import load_dotenv

load_dotenv()


def get_calendar_service():
    if not os.path.exists('token.json'):
        raise Exception("Calendar is not authenticated. Missing token.json.")
    creds = Credentials.from_authorized_user_file('token.json', ['https://www.googleapis.com/auth/calendar.events'])
    return build('calendar', 'v3', credentials=creds)

def find_available_slots(service, calendar_id, target_date: datetime.datetime, requested_dt: datetime.datetime = None, slot_minutes: int = 30):
    """Finds available candidate slots on target_date between 9 AM and 6 PM."""
    day_start = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
    day_end = target_date.replace(hour=23, minute=59, second=59, microsecond=0)
    
    events_result = service.events().list(
        calendarId=calendar_id, timeMin=day_start.isoformat(), timeMax=day_end.isoformat(),
        singleEvents=True, orderBy='startTime'
    ).execute()
    events = events_result.get('items', [])
    
    free_slots = []
    for hour in range(9, 18):
        for minute in (0, 30):
            cand_start = target_date.replace(hour=hour, minute=minute, second=0, microsecond=0)
            cand_end = cand_start + datetime.timedelta(minutes=slot_minutes)
            
            is_busy = False
            for ev in events:
                ev_start_str = ev['start'].get('dateTime', ev['start'].get('date'))
                ev_end_str = ev['end'].get('dateTime', ev['end'].get('date'))
                try:
                    ev_s = datetime.datetime.fromisoformat(ev_start_str.replace('Z', '+00:00'))
                    ev_e = datetime.datetime.fromisoformat(ev_end_str.replace('Z', '+00:00'))
                    if cand_start.timestamp() < ev_e.timestamp() and cand_end.timestamp() > ev_s.timestamp():
                        is_busy = True
                        break
                except Exception:
                    pass
            
            if not is_busy:
                free_slots.append(cand_start)
                
    if requested_dt:
        free_slots.sort(key=lambda s: abs((s.timestamp() - requested_dt.timestamp())))
        
    formatted_slots = [s.strftime("%I:%M %p").lstrip("0") for s in free_slots[:4]]
    return formatted_slots if formatted_slots else ["No free slots remaining today during working hours (9 AM - 6 PM)"]

def check_availability(date_iso: str) -> str:
    """Checks Google Calendar for busy slots and suggests free slots on a specific date."""
    try:
        service = get_calendar_service()
        
        try:
            dt = datetime.datetime.fromisoformat(date_iso.replace('Z', '+00:00'))
        except ValueError:
            clean_str = date_iso.split('.')[0].split('+')[0].split('-')[0]
            if len(clean_str) > 10:
                dt = datetime.datetime.strptime(clean_str[:19], "%Y-%m-%dT%H:%M:%S")
            else:
                dt = datetime.datetime.strptime(clean_str[:10], "%Y-%m-%d")
        
        start_of_day = dt.replace(hour=0, minute=0, second=0).isoformat()
        end_of_day = dt.replace(hour=23, minute=59, second=59).isoformat()
        
        calendar_id = os.getenv("HOST_CALENDAR_ID", "primary")
        
        events_result = service.events().list(
            calendarId=calendar_id, timeMin=start_of_day, timeMax=end_of_day, 
            singleEvents=True, orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        alt_slots = find_available_slots(service, calendar_id, dt, slot_minutes=30)
        alt_slots_str = ", ".join(alt_slots)
        
        if not events:
            return f"The calendar is completely free on {dt.strftime('%Y-%m-%d')}. All working hours are open. Suggested free time slots: {alt_slots_str}."
            
        busy_times = []
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            end = event['end'].get('dateTime', event['end'].get('date'))
            summary = event.get('summary', 'Busy')
            busy_times.append(f"- Blocked from {start} to {end} ({summary})")
            
        return f"Existing events on {dt.strftime('%Y-%m-%d')}:\n" + "\n".join(busy_times) + f"\n\nSuggested Available Free Slots: {alt_slots_str}"
        
    except Exception as e:
        print(f"❌ CALENDAR ERROR: {e}")
        return f"Failed to check availability: {str(e)}"

def book_meeting(date_time_iso: str, name: str = None, title: str = None, guest_name: str = None) -> str:
    """Creates a 30-minute Google Calendar meeting after checking for clashes."""
    try:
        service = get_calendar_service()
        
        try:
            start_time = datetime.datetime.fromisoformat(date_time_iso.replace('Z', '+00:00'))
        except ValueError:
            clean_str = date_time_iso.split('.')[0].split('+')[0].split('-')[0]
            start_time = datetime.datetime.strptime(clean_str[:19], "%Y-%m-%dT%H:%M:%S")
            
        end_time = start_time + datetime.timedelta(minutes=30)
        calendar_id = os.getenv("HOST_CALENDAR_ID", "primary")

        actual_title = title if title else (f"Meeting with {guest_name or name}" if (guest_name or name and name != "User") else "New Meeting")
        guest_info = guest_name or name or "No guest specified"

        # ── 1. CHECK FOR MEETING CLASHES ──
        events_result = service.events().list(
            calendarId=calendar_id, timeMin=start_time.isoformat(), timeMax=end_time.isoformat(),
            singleEvents=True, orderBy='startTime'
        ).execute()
        clashing_events = events_result.get('items', [])
        
        if clashing_events:
            clash_names = ", ".join([ev.get('summary', 'Busy') for ev in clashing_events])
            alt_slots = find_available_slots(service, calendar_id, start_time, requested_dt=start_time, slot_minutes=30)
            alt_slots_str = ", ".join(alt_slots)
            msg = f"CONFLICT: You are already busy from {start_time.strftime('%I:%M %p').lstrip('0')} to {end_time.strftime('%I:%M %p').lstrip('0')} with '{clash_names}'. The meeting '{actual_title}' was NOT booked. Inform the user that they are busy with '{clash_names}' at that time, and warmly suggest these similar available free time slots: {alt_slots_str}."
            print(f"⚠️ {msg}")
            return msg

        # ── 2. NO CLASH: PROCEED TO BOOK ──
        event = {
            'summary': actual_title,
            'description': f'Automated booking created via NovaVoice AI Assistant.\nGuest Info: {guest_info}',
            'start': {'dateTime': start_time.isoformat()},
            'end': {'dateTime': end_time.isoformat()},
        }

        event_result = service.events().insert(calendarId=calendar_id, body=event).execute()
        print(f"✅ REAL CALENDAR BOOKING SUCCESS: {event_result.get('htmlLink')}")
        return f"Success! Meeting '{actual_title}' booked on Google Calendar for {start_time.strftime('%I:%M %p').lstrip('0')}."
        
    except Exception as e:
        print(f"❌ CALENDAR ERROR: {e}")
        return f"Failed to book meeting: {str(e)}"



def get_upcoming_events(limit: int = 5):
    """Fetches upcoming events from Google Calendar."""
    try:
        if not os.path.exists('token.json'):
            return [{"title": "Calendar not connected", "when": "Run auth_server.py to authorize Google Calendar", "status": "muted"}]
        service = get_calendar_service()
        now = datetime.datetime.utcnow().isoformat() + 'Z'
        calendar_id = os.getenv("HOST_CALENDAR_ID", "primary")
        events_result = service.events().list(
            calendarId=calendar_id, timeMin=now,
            maxResults=limit, singleEvents=True,
            orderBy='startTime'
        ).execute()
        events = events_result.get('items', [])
        if not events:
            return [{"title": "No upcoming events found", "when": "Your schedule is clear!", "status": "blue"}]
        
        output = []
        for event in events:
            start = event['start'].get('dateTime', event['start'].get('date'))
            summary = event.get('summary', 'Busy / Untitled Event')
            try:
                dt = datetime.datetime.fromisoformat(start.replace('Z', '+00:00'))
                when_str = dt.strftime("%a, %b %d • %I:%M %p")
            except Exception:
                when_str = str(start)
            output.append({
                "id": event.get('id'),
                "title": summary,
                "when": when_str,
                "status": "blue"
            })
        return output
    except Exception as e:
        print(f"❌ CALENDAR ERROR: {e}")
        return [{"title": "Error loading events", "when": str(e), "status": "error"}]

def delete_meeting(title: str = None, event_id: str = None, date_iso: str = None) -> str:
    """Deletes or cancels a meeting on Google Calendar matching the title, event ID, or date."""
    try:
        service = get_calendar_service()
        calendar_id = os.getenv("HOST_CALENDAR_ID", "primary")
        
        if event_id:
            try:
                service.events().delete(calendarId=calendar_id, eventId=event_id).execute()
                print(f"✅ REAL CALENDAR DELETE SUCCESS (by ID): {event_id}")
                return "Successfully deleted the meeting from Google Calendar."
            except Exception as e:
                print(f"❌ DELETE ERROR (by ID): {e}")
                pass
                
        # Search by title/date if event_id wasn't given or failed
        time_min = datetime.datetime.utcnow().isoformat() + 'Z'
        time_max = None
        
        if date_iso:
            try:
                dt = datetime.datetime.fromisoformat(date_iso.replace('Z', '+00:00'))
                time_min = dt.replace(hour=0, minute=0, second=0).isoformat()
                time_max = dt.replace(hour=23, minute=59, second=59).isoformat()
            except Exception:
                pass
                
        events_result = service.events().list(
            calendarId=calendar_id, timeMin=time_min, timeMax=time_max,
            q=title if title else None, singleEvents=True, orderBy='startTime'
        ).execute()
        
        events = events_result.get('items', [])
        
        # If query didn't find it, fallback to listing all upcoming and fuzzy matching title
        if not events and title:
            all_result = service.events().list(
                calendarId=calendar_id, timeMin=time_min, timeMax=time_max,
                singleEvents=True, orderBy='startTime', maxResults=20
            ).execute()
            for ev in all_result.get('items', []):
                summary = ev.get('summary', '').lower()
                if title.lower() in summary or summary in title.lower():
                    events.append(ev)
                    break
                    
        if not events:
            return f"No scheduled meeting found matching '{title if title else date_iso}' to delete."
            
        target_event = events[0]
        target_id = target_event['id']
        target_title = target_event.get('summary', 'Untitled')
        
        service.events().delete(calendarId=calendar_id, eventId=target_id).execute()
        print(f"✅ REAL CALENDAR DELETE SUCCESS: '{target_title}' ({target_id})")
        return f"Successfully deleted the meeting: '{target_title}' from Google Calendar."
        
    except Exception as e:
        print(f"❌ CALENDAR DELETE ERROR: {e}")
        return f"Failed to delete meeting: {str(e)}"