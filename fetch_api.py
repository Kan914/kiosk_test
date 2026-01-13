from dotenv import load_dotenv
import requests
import os
load_dotenv()

class APIClient:
    def __init__(self, router):
        self.router = router
    def fetch_data(self, info, API_URL):
            try:
                headers = {
                    "Content-Type": "application/json; charset=utf-8"
                }
                info = info
                response = requests.post(API_URL, json=info, headers=headers)

                if response.status_code == 200:
                    res = response.json()
                    # print("API success:", res)
                    if res.get("code") == 200 and "data" in res:
                        user_data = res["data"]
                        # Define all possible fields with their default values (None or empty string)
                        fields = {
                            "first_name": "",
                            "last_name": "",
                            "user_id": "",
                            "phone_number": "",
                            "user_points": "",
                            "qr_text": "",
                            "max_seats": "",
                            "max_times": "",
                            "limit_sec": "",
                            "custom_fields": "",
                            "total_price": "",
                            "booking_id": ""
                        }

                        # Special handling for nested tokens
                        tokens = user_data.get("tokens", {})
                        # print(user_data)
                        if "access_token" in tokens:
                            token = tokens["access_token"]
                            self.router.state.set("access_token", tokens["access_token"])
                         
                           
                        if"bookings" in user_data and user_data["bookings"] != []:
                            booking = user_data["bookings"][0]
                            self.router.state.set("start_time", booking["start_time"])
                            self.router.state.set("end_time", booking["end_time"])
                            self.router.state.set('calendar_date', booking["calendar_date"])
                            self.router.state.set('booking_id', booking["booking_id"])
                            seat = booking["seats"][0]
                            self.router.state.set("room_name", seat["room_name"])
                            self.router.state.set("seat_nr", seat["seat_nr"]) 
                            self.router.state.set("seat_id", seat["seat_id"])
                                 
                        # Set all other fields only if they exist and aren't empty strings
                        for field, default_value in fields.items():
                            if field in user_data and user_data[field] not in [None, ""]:
                                self.router.state.set(field, user_data[field])
                            # else:
                            #     self.router.state.set(field, default_value)       
                        return True        
                    else:
                        print("Unexpected response content:", res)
                        return False
                else:
                    print("API response error:", response.status_code)
                    return False

            except Exception as e:
                print("API call failed:", e)
                return False
            
            