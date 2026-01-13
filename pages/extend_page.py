import customtkinter as ctk
from tkinter import PhotoImage
from pathlib import Path
import tkinter as tk
from PIL import Image, ImageTk
import PaPay
from fetch_api import APIClient
import os
from datetime import datetime, timedelta
from pages.Header import Header
from button_control import create_image_button, create_three_state_button , create_two_state_button
image_path = Path(__file__).parent.parent / "assets" / "UIImages"

QR_API = os.getenv('POINT_UPDATE_API')
RESERVATION_API = os.getenv('RESERVATION_API')
API_TOKEN = os.getenv('API_TOKEN')
REGISTRATION_CODE = os.getenv('REGISTRATION_CODE')
CONFIRM_BOOKING = os.getenv('CONFIRM_BOOKING')

class Extend(tk.Frame):
    def __init__(self, parent, router):
        # Configure appearance
        super().__init__(parent, bg="#1B441C")
        self.router = router
        self.api_client = APIClient(router) 
        header = Header(self, self.router)
        header.pack(fill='x')  # Expand across the top
        self.pil_image = Image.open(image_path / "extend_bg.png")
        self.main_bg_image = ImageTk.PhotoImage(self.pil_image)
        
        self.back_image = Image.open(image_path / "menubtn.png")
        self.back_bg_image = ImageTk.PhotoImage(self.back_image)

       
     
    def update_display(self):
        # Destroy old frame if it exists
        if hasattr(self, 'main_display_frame'):
            self.main_display_frame.destroy()
            
        self.start_time = self.router.state.get('start_time')
        self.end_time = self.router.state.get("end_time")
        self.floor = self.router.state.get('room_name')
        self.room = self.router.state.get('seat_nr')
   
        
        canvas_width, canvas_height = 768, 944
        # Create canvas with image already set
        self.main_display_frame = tk.Canvas(
            self,
            width=canvas_width,
            height=canvas_height,
            highlightthickness=0,
            bg='#1B441C'
        )
        
        self.main_display_frame.create_image(0, 0, anchor='nw', image=self.main_bg_image)
        self.main_display_frame.image = self.main_bg_image  # Prevent garbage collection

        # Place the canvas at the center of parent
        self.main_display_frame.pack_propagate(False)
        self.main_display_frame.pack(anchor='center')
        
        if(self.start_time and self.end_time != None):
            self.time = int(self.end_time.split()[1].split(":")[0]) - int(self.start_time.split()[1].split(":")[0])
            self.dt = datetime.strptime(str(self.end_time) , "%Y-%m-%d %H:%M:%S")
        else:
            self.main_display_frame.destroy()
            self.router.show("FrontPage")            
           
        self.back_btn = tk.Button(
            self.main_display_frame,
            image= self.back_bg_image,
            command=self.back_display,
            borderwidth=0,
            highlightthickness=0,
            relief='flat',
            bg='#1B441C',
            activebackground='#1B441C'
        )
        self.back_btnwindow = self.main_display_frame.create_window(
            10, 22,
            anchor='w',
            window=self.back_btn
        )
         
        #left screen
        self.plan =self.main_display_frame.create_text(
        255, 188,  # position near bottom
        text=f"打ち放題{str(self.time)}時間",
        font=('Arial', 18,'bold' ),
        fill="white",
        )
        
        self.date_starttime =self.main_display_frame.create_text(
        255, 258,  # position near bottom
        text=self.router.state.get('calendar_date'),
        font=('Arial', 18,'bold' ),
        fill="white",
        )
        
        self._starttime = self.main_display_frame.create_text(
        255, 288,  # position near bottom
        text=self.start_time.split()[1],
        font=('Arial', 18,'bold' ),
        fill="white",
        )
        
        self.date_endtime = self.main_display_frame.create_text(
        255, 365,  # position near bottom
        text=self.router.state.get('calendar_date'),
        font=('Arial', 18,'bold' ),
        fill="white",
        )
        
        self._endtime = self.main_display_frame.create_text(
        255, 395,  # position near bottom
        text=self.end_time.split()[1],
        font=('Arial', 18,'bold' ),
        fill="white",
        )
        
        self.seat = self.main_display_frame.create_text(
        255, 477,  # position near bottom
        text=f"{self.floor.split()[0]}F{self.room}番",
        font=('Arial', 18,'bold' ),
        fill="white",
        ) 
 
        
        #right screen
        self.tel_display= self.main_display_frame.create_text(
        768 - 80, 194,  # position near bottom
        text=str(self.router.state.get('phone_number')),
        font=('Arial', 14, ),
        fill="#888888",
        anchor='e'
        )
        self.name_display= self.main_display_frame.create_text(
        768 - 80, 229,  # position near bottom
        text=self.router.state.get('first_name') + "" + self.router.state.get('last_name'),
        font=('Arial', 14, ),
        fill="#888888",
        anchor='e'
        )
        self.points_display= self.main_display_frame.create_text(
        768 - 80, 287,  # position near bottom
        text=str(self.router.state.get('user_points')) +"P",
        font=('Arial', 18,'bold' ),
        fill="#cc671d",
        anchor='e'
        )
        
        self.seat_display= self.main_display_frame.create_text(
        768 - 80, 468,  # position near bottom
        text=f"{self.floor.split()[0]}F{self.room}番",
        font=('Arial', 20,'bold' ),
        fill="#888888",
        anchor='e'
        )
        
        self.extend_display= self.main_display_frame.create_text(
        768 - 80, 513,  # position near bottom
        text="0時間",
        font=('Arial', 20,'bold' ),
        fill="#888888",
        anchor='e'
        )
        
        self.extend_points_display= self.main_display_frame.create_text(
        768 - 80, 558,  # position near bottom
        text="0P",
        font=('Arial', 20,'bold' ),
        fill="#888888",
        anchor='e'
        )        
        
        self.use_points_display= self.main_display_frame.create_text(
        768 - 80, 658,  # position near bottom
        text="0P",
        font=('Arial', 21,'bold' ),
        fill="#0a894b",
        anchor='e'
        )  
        
        
        self.points_left_display= self.main_display_frame.create_text(
        768 - 80, 695,  # position near bottom
        text="0P",
        font=('Arial', 21,'bold' ),
        fill="#888888",
        anchor='e'
        )   
        
        self.create_menu_buttons()
        
        
    def select_amount(self,amount):
        # self.on_button_pressed(None)
        self.extend_amount = amount * 1000
        self.point_left = int(self.router.state.get('user_points')) - amount * 1000 if self.router.state.get('user_points') > amount * 1000 else 0
        self.main_display_frame.itemconfig(self.extend_display, text=f"{amount}時間")
        self.main_display_frame.itemconfig(self.extend_points_display, text=f"{int(amount * 1000)}P")
        self.main_display_frame.itemconfig(self.use_points_display, text=f"{int(amount * 1000)}P")               
        self.main_display_frame.itemconfig(self.points_left_display, text=f"{int(self.point_left)}P")
        self.dt_plus = self.dt + timedelta(hours=amount)
        self.end_time_plus = self.dt_plus.strftime("%Y-%m-%d %H:%M:%S")
        if(int(self.router.state.get('user_points')) > self.extend_amount):
            self.confirm_btn.enable()
    
        
    def create_menu_buttons(self):
        create_image_button(self.main_display_frame, 200, 630, image_path / "extend_btn_1hour.png", image_path / "extend_btn_1hour_pressed.png", command=lambda _:  self.select_amount(1))
        create_image_button(self.main_display_frame, 200, 715, image_path / "extend_btn_2hours.png", image_path / "extend_btn_2hour_pressed.png",  command=lambda _: self.select_amount(2))
        create_image_button(self.main_display_frame, 200, 800, image_path / "extend_btn_3hours.png", image_path / "extend_btn_3hour_pressed.png",  command=lambda _: self.select_amount(3)) 
        
        self.confirm_btn = create_two_state_button(self.main_display_frame, 565, 780, image_path / "extend_confirmbtn_disabled.png", image_path / "extend_confirmbtn.png","white", command= self.confirm )
        
           
    def back_display(self):
        if hasattr(self, 'main_display_frame') and self.main_display_frame.winfo_exists():
            self.main_display_frame.destroy()
        self.cash_insertion_active = False
        # PaPay.exec('PayBack')
        self.router.state.reset()    
        self.router.show("FrontPage")    
        
    
    
    def confirm(self):
        if hasattr(self, 'main_display_frame') and self.main_display_frame.winfo_exists():
            if(self.api_client.fetch_data({
                            "access_token": self.router.state.get('access_token'),
                            "api_token": API_TOKEN,
                            "registration_code": REGISTRATION_CODE, 
                            "booking_id": self.router.state.get('booking_id'),
                            "user_id": int(self.router.state.get('user_id')),
                            "seat_id": [self.router.state.get("seat_id")],
                            "room_name": [self.router.state.get("room_name")],
                            "custom_fields": "[[],[]]",
                            "calendar_date": self.router.state.get('calendar_date'),
                            "start_time": self.router.state.get("start_time"),
                            "end_time": self.end_time_plus
                        },RESERVATION_API)):
                            if(self.api_client.fetch_data({
                            "access_token": self.router.state.get('access_token'),
                            "api_token": API_TOKEN,
                            "registration_code": REGISTRATION_CODE, 
                            "booking_id": self.router.state.get('booking_id'),
                            "payment_currency": "POINT",
                            "payment_txt_id": ""
                        },CONFIRM_BOOKING)):

                                self.main_display_frame.destroy()
                                self.router.show("EndExtendPage")            
            
        
          