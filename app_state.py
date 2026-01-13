import os
from dotenv import load_dotenv
load_dotenv()

API_TOKEN = os.getenv('API_TOKEN')
REGISTRATION_CODE = os.getenv('REGISTRATION_CODE')

class AppState:  
    DEFAULT_DATA = {
        #infor
        "first_name": "",
        "last_name": "",
        "user_id": "",
        "phone_number": "",
        "user_points": "",
        
        #token
        "access_token": "",
        "qr_text": "",
        "api_token": API_TOKEN,
        "registration_code": REGISTRATION_CODE,
        "max_seats": "",
        "max_times": "",

        #seat
        "booking_id":"",
        "charge_type": "",
        "room_name": "",
        "seat_id": "",
        "seat_nr": "",
        "limit_sec": "",
        "custom_fields": "",
        "start_time": "",
        "end_time": "",
        "calendar_date": "",
        "total_price": ""
    }
    
    
    def __init__(self):
        self.data = self.DEFAULT_DATA.copy()
        
    def set(self, key, value):
        self.data[key] = value
        
    def get(self, key):
        return self.data.get(key, None)

    def all(self):
        return self.data.copy()
    
    def reset(self):
        """Reset all data to default values"""
        self.data = self.DEFAULT_DATA.copy()
        
    def reset_user_data(self):
        """Reset user data but keep persistent values (API tokens, etc.)"""
        persistent_values = {key: self.data[key] for key in self.PERSISTENT_KEYS}
        self.data = self.DEFAULT_DATA.copy()
        self.data.update(persistent_values)
    
    def update(self, updates_dict):
        """Update multiple values at once"""
        for key, value in updates_dict.items():
            if key in self.data:
                self.data[key] = value
            else:
                raise KeyError(f"Key '{key}' is not valid")
    
    def clear_user_session(self):
        """Clear session-specific data (access_token, user info)"""
        session_keys = ["first_name", "user_name", "tel", "user_points", "access_token"]
        for key in session_keys:
            self.data[key] = ""
            
    def has_user_data(self):
        """Check if user data is present"""
        user_keys = ["first_name", "user_name", "tel"]
        return any(bool(self.data.get(key, "")) for key in user_keys)
    
    def __str__(self):
        return f"AppState({self.data})"
    
    def __repr__(self):
        return self.__str__()        