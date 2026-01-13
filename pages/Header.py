import tkinter as tk
import time
from datetime import datetime
from tkinter import PhotoImage
from pathlib import Path
import sys
from PIL import Image, ImageTk
sys.path.append(str(Path(__file__).parent.parent))
import pytz
image_path = Path(__file__).parent.parent / "assets" / "UIImages" 
class Header(tk.Frame):  # Inherit from tk.Frame
    def __init__(self, parent, router):
        super().__init__(parent, bg="#0a140d", height=80)  # Initialize the tk.Frame
        self.router = router
        self.pack_propagate(0)  # Prevent shrinking to fit contents
        self.create_header()
        self.start_clock()
        
        
    def create_header(self): 
        # Create a canvas to hold the background image
        self.canvas = tk.Canvas(self, height=80, bg='#0a140d', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        
        # Load and display the background image
        try:
            # Method 1: Using PIL/Pillow (Recommended - better quality)

      
            # Load image with PIL
            pil_image = Image.open(image_path / "top_bar.png")
            # Store original for dynamic resizing
            self.original_pil_image = pil_image
            # Get canvas dimensions (you might need to update this after canvas is mapped)
            canvas_width = self.winfo_reqwidth() or 1200  # Default width if not set
            canvas_height = 80
            # Resize image to fit canvas
            resized_image = pil_image.resize((canvas_width, canvas_height), Image.Resampling.LANCZOS)
            self.bg_image = ImageTk.PhotoImage(resized_image)

            
            # Create the background image on canvas - centered
            self.bg_image_id = self.canvas.create_image(
                0, 0, anchor='nw', image=self.bg_image
            )
            # Keep a reference to prevent garbage collection
            self.canvas.image = self.bg_image
            
        except Exception as e:
            print(f"Error loading header background image: {e}")
            # Fallback to solid color background
            self.canvas.create_rectangle(0, 0, 1920, 80, fill='#0a140d', outline='')
        
        # Create datetime labels on top of the image
        # Position these on the right side similar to original layout
        self.create_datetime_labels()
        
    def create_datetime_labels(self):
        """Create date and time labels positioned over the background image"""
        # Get canvas width to position elements on the right
        # We'll update the position after the canvas is mapped
        self.canvas.bind('<Configure>', self.on_canvas_configure)
        
        # Create the date label
        self.date_text_id = self.canvas.create_text(
            0, 0,  # Will be updated in on_canvas_configure
            text='',
            fill='white',
            font=('Arial', 12),
            anchor='ne'
        )
        
        # Create the time label
        self.time_text_id = self.canvas.create_text(
            0, 0,  # Will be updated in on_canvas_configure
            text='',
            fill='white',
            font=('Arial', 16, 'bold'),
            anchor='ne'
        )
        
    def on_canvas_configure(self, event):
        """Update text positions and resize background image when canvas is resized"""
        canvas_width = event.width
        canvas_height = event.height
        
        # Resize background image if using PIL
        try:
            from PIL import Image, ImageTk
            if hasattr(self, 'original_pil_image'):
                # Resize the original image to new canvas size
                resized_image = self.original_pil_image.resize((canvas_width, canvas_height), Image.Resampling.LANCZOS)
                self.bg_image = ImageTk.PhotoImage(resized_image)
                # Update the canvas image
                self.canvas.itemconfig(self.bg_image_id, image=self.bg_image)
                self.canvas.image = self.bg_image
        except ImportError:
            pass  # Skip dynamic resizing if PIL not available
        
        # Position date label on the right side, top part
        self.canvas.coords(self.date_text_id, canvas_width - 20, 20)
        
        # Position time label on the right side, bottom part
        self.canvas.coords(self.time_text_id, canvas_width - 20, 50)
        
    def start_clock(self):
        """Start the real-time clock"""
        self.update_datetime()
    
    def update_datetime(self):
        """Update date and time display"""
        try:
            # Get Japan timezone
            japan_tz = pytz.timezone('Asia/Tokyo')
            now = datetime.now(japan_tz)
            
            # Format date with Japanese day of week
            weekdays = ['月', '火', '水', '木', '金', '土', '日']
            weekday = weekdays[now.weekday()]
            date_str = f"{now.year}/{now.month}/{now.day}({weekday})"
            
            # Format time
            time_str = now.strftime("%H:%M")
            
            # Update canvas text
            self.canvas.itemconfig(self.date_text_id, text=date_str)
            self.canvas.itemconfig(self.time_text_id, text=time_str)
            
            # Schedule next update (every second)
            self.after(1000, self.update_datetime)
            
        except Exception as e:
            # Fallback to static display if pytz is not available
            self.canvas.itemconfig(self.date_text_id, text='2025/3/13(木)')
            self.canvas.itemconfig(self.time_text_id, text='09:15')
            print(f"DateTime update error (using fallback): {e}")
            # Try again in 10 seconds
            self.after(10000, self.update_datetime)