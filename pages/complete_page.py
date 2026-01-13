import customtkinter as ctk
from tkinter import PhotoImage
from pathlib import Path
import tkinter as tk
import os
import PaPay
from PIL import Image, ImageTk
from pages.Header import Header
from button_control import create_image_button, create_three_state_button , create_two_state_button
image_path = Path(__file__).parent.parent / "assets" / "UIImages"
  
QR_API = os.getenv('POINT_UPDATE_API')
  
class EndPage(tk.Frame):
    def __init__(self, parent, router):
        # Configure appearance
        super().__init__(parent, bg="#1B441C")
        self.router = router
  
        header = Header(self, self.router)
        header.pack(fill='x')  # Expand across the top
        self.pil_image = Image.open(image_path / "charge_complete_bg.png")
        self.main_bg_image = ImageTk.PhotoImage(self.pil_image)
        
        
    def update_display(self):
       # Create a canvas to hold the background image
        
        # Destroy old frame if it exists
        if hasattr(self, 'main_display_frame'):
            self.main_display_frame.destroy()

        canvas_width, canvas_height = 768, 944

        # Prepare image before showing the canvas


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
          # Place countdown label in the center
        # self.countdown_label.place(relx=0.5, rely=0.5, anchor="center")

        # Start countdown from 3
        self.start_countdown(5)

    def start_countdown(self, value):
        if value >= 0:
            # self.countdown_label.config(text=str(value))
            self.after_id = self.after(1000, lambda: self.start_countdown(value - 1))
        else:           
            self.on_destroy()
            # print(f"  C10: {PaPay.getInt('C10')}")
            # print(f"  C50: {PaPay.getInt('C50')}")
            # print(f"  C100: {PaPay.getInt('C100')}")
            # print(f"  C500: {PaPay.getInt('C500')}")
            self.router.show("FrontPage")
            
            
    def on_destroy(self):
        if hasattr(self, 'main_display_frame') and self.main_display_frame.winfo_exists():
                self.router.state.reset()
                self.main_display_frame.destroy()
        """Cancel countdown if page is destroyed"""
        if hasattr(self, "after_id") and self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None        
    
            
    