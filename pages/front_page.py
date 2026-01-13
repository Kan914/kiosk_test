import tkinter as tk
import os
from pathlib import Path
import time
import threading
import PaPay
import customtkinter as ctk
from PIL import Image, ImageTk
from fetch_api import APIClient
from pages.Header import Header
image_path = Path(__file__).parent.parent / "assets" / "UIImages"
from dotenv import load_dotenv
load_dotenv()

PHONE_API = os.getenv('PHONE_API')
QR_API = os.getenv('USERINFO_API')
QUEST_API = os.getenv('GUEST_API')
API_TOKEN = os.getenv('API_TOKEN')
LITE_PASS = os.getenv('LITE_PASS')
USER_API = os.getenv('USER_API')
YOYAKU_API = os.getenv('YOYAKU_API')
REGISTRATION_CODE = os.getenv('REGISTRATION_CODE')


class FrontUI(tk.Frame):
    def __init__(self, parent, router):
        super().__init__(parent, bg="#1B441C")
        self.router = router
        self.api_client = APIClient(router)
        self.pack_propagate(False)
        header = Header(self, self.router)
        header.pack(fill='x')  # Expand across the top
        self.phone_input_active = False
        self.Qr_input_active = False
        self.phone_var = tk.StringVar()
        self.enchou_clicked = False
        self.charge_clicked = False
        self.flag = None
            
        self.preload_images()          
        self.load_keypad_button_images(image_path)
    
    
    def preload_images(self):
        """Pre-load all images """
        try:
            # Load images with error handling
            self.pil_image = Image.open(image_path / "menu_bg.png")
            self.main_bg_image = ImageTk.PhotoImage(self.pil_image)
            
            self.image_charge_btn = Image.open(image_path / "menu_chargebtn.png")
            self.photo_charge = ImageTk.PhotoImage(self.image_charge_btn)
            
            self.image_extend_btn = Image.open(image_path / "menu_extendbtn.png")
            self.photo_extend = ImageTk.PhotoImage(self.image_extend_btn)
            
            self.qr_content_bg_img = Image.open(image_path / "popup_qr_bg2.png")
            self.qr_content_photo = ImageTk.PhotoImage(self.qr_content_bg_img)
            
            self.close_btn = Image.open(image_path / "popup_closebtn.png")
            self.photo_close = ImageTk.PhotoImage(self.close_btn)
            
            self.mobile_btn = Image.open(image_path / "popup_loginbtn_phone.png")
            self.photo_mobile_btn = ImageTk.PhotoImage(self.mobile_btn)
            
            self.mobile_content_bg_img = Image.open(image_path / "popup_phone_bg2.png")
            self.mobile_content_photo = ImageTk.PhotoImage(self.mobile_content_bg_img)
            
            self.mobile_login_bg_img = Image.open(image_path / "popup_loginbtn.png")
            self.mobile_login_photo = ImageTk.PhotoImage(self.mobile_login_bg_img)
            
            self.qr_login_bg_img = Image.open(image_path / "popup_loginbtn_qr.png")
            self.qr_login_photo = ImageTk.PhotoImage(self.qr_login_bg_img)
            
            self.load_keypad_button_images(image_path)
            
        except Exception as e:
            print(f"Error loading images: {e}")
        
    def load_keypad_button_images(self, image_path):
        """Load all 12 individual button images using PIL/Pillow"""
        try:
            # Load number button images (0-9)
            self.btn_images = {}
            self.btn_pil_images = {}  # Store PIL images if you need them
            
            for i in range(10):
                # Load with PIL first
                pil_img = Image.open(image_path / f"phnoebtn_{i}.png")
                self.btn_pil_images[str(i)] = pil_img
                # Convert to PhotoImage for tkinter
                self.btn_images[str(i)] = ImageTk.PhotoImage(pil_img)
            
            # Load special button images
            clear_pil = Image.open(image_path / "phnoebtn_clear.png")
            self.btn_pil_images['Clear'] = clear_pil
            self.btn_images['Clear'] = ImageTk.PhotoImage(clear_pil)
            
            x_pil = Image.open(image_path / "phnoebtn_delete.png")
            self.btn_pil_images['×'] = x_pil
            self.btn_images['×'] = ImageTk.PhotoImage(x_pil)
            
            # print("All keypad button images loaded successfully with PIL")
        
        except Exception as e:
            print(f"Error loading button images: {e}")
            # Create fallback images or handle error    
        
    def create_main_background(self):
        """Create main background canvas similar to header structure"""
        # Destroy old frame if it exists
        if hasattr(self, 'main_display_frame'):
            self.main_display_frame.destroy()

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
        
        # Create buttons on top of the background image
        self.create_menu_buttons()
        
        # Bind canvas resize event for dynamic resizing
        # self.main_display_frame.bind('<Configure>', self.on_main_canvas_configure)

    def create_menu_buttons(self):
        """Create menu buttons centered vertically and horizontally on the main frame"""
        canvas_width = 768   # Fixed size
        canvas_height = 944  # Fixed size

        # print(f"Button positioning canvas: {canvas_width}x{canvas_height}")

        # Create charge button
        charge_btn = tk.Button(
            self.main_display_frame,
            image=self.photo_charge,
            command=lambda: self.show_scan_display(1),
            borderwidth=0,
            highlightthickness=0,
            relief='flat',
            bg='#1B441C',
            activebackground='#1B441C'
        )

        # Create extend button
        extend_btn = tk.Button(
            self.main_display_frame,
            image=self.photo_extend,
            command=lambda: self.show_scan_display(2),
            borderwidth=0,
            highlightthickness=0,
            relief='flat',
            bg='#1B441C',
            activebackground='#1B441C'
        )

        # Button dimensions
        btn_height = self.photo_charge.height()  # Assuming both buttons same height
        spacing = 40  # Space between buttons

        # Calculate vertical positions so both are centered as a group
        total_group_height = btn_height * 2 + spacing
        start_y = (canvas_height - total_group_height) // 2 + btn_height // 2
        center_x = canvas_width // 2

        # Place charge button
        self.charge_window = self.main_display_frame.create_window(
            center_x, start_y,
            anchor='center',
            window=charge_btn
        )

        # Place extend button
        self.extend_window = self.main_display_frame.create_window(
            center_x, start_y + btn_height + spacing,
            anchor='center',
            window=extend_btn
        )

        # Store references
        self.charge_btn = charge_btn
        self.extend_btn = extend_btn

        # print(f"Buttons centered at: ({center_x}, {start_y}) and ({center_x}, {start_y + btn_height + spacing})")


    # Update your update_display method to use this new structure:
    def update_display(self):
        """Updated to use the new background creation method"""
        self.create_main_background()
        


    
    #QR Display     
    def show_scan_display(self, flag):
        self.flag = flag
        self.Qr_input_active = True
        self.close_mobile_display()
        # Find root window
        root_window = self
        while getattr(root_window, 'master', None):
            root_window = root_window.master

        # Create popup window without title bar
        self.qr_display_frame = tk.Toplevel(root_window)
        self.qr_display_frame.withdraw()  # Keep hidden until fully setup
        self.qr_display_frame.overrideredirect(True)
        self.qr_display_frame.resizable(False, False)
        self.qr_display_frame.transient(root_window)
        
        # Set background color immediately to match your theme
        self.qr_display_frame.config(bg="#1B441C")
        
        # Calculate position
        popup_w, popup_h = 500, 650
        try:
            root_x = root_window.winfo_x()
            root_y = root_window.winfo_y()
            root_w = root_window.winfo_width()
            root_h = root_window.winfo_height()
            popup_x = root_x + (root_w - popup_w) // 2
            popup_y = root_y + (root_h - popup_h) // 2
        except:
            popup_x, popup_y = 134, 312

        self.qr_display_frame.geometry(f"{popup_w}x{popup_h}+{popup_x}+{popup_y}")

        # Create canvas with matching background
        canvas = tk.Canvas(
            self.qr_display_frame, 
            width=popup_w, 
            height=popup_h, 
            highlightthickness=0, 
            bg="#1B441C"
        )
        canvas.pack(fill="both", expand=True)
        
        # Force canvas to update and render background
        canvas.update_idletasks()
        
        # Draw main content background image centered on the canvas
        canvas.create_image(popup_w // 2, popup_h // 2, image=self.qr_content_photo, anchor="center")
        
        # Create close button
        close_btn = tk.Button(
            canvas,
            image=self.photo_close,
            command=self.close_qr_display,
            borderwidth=0,
            highlightthickness=0,
            relief='flat',
            bg='#388e3c',
            activebackground='#388e3c'
        )
        
        close_btn_window = canvas.create_window(
            popup_w - 60, 32,
            anchor='center',
            window=close_btn
        )
        canvas.update_idletasks()
        mobile_btn = tk.Button(
            canvas,
            image=self.photo_mobile_btn,
            command=lambda: self.show_mobile_display(),
            borderwidth=0,
            highlightthickness=0,
            relief='flat',
            bg='white',
            activebackground='white'
        )
        mobile_btn_window = canvas.create_window(
            popup_w // 2, 480,
            anchor='center',
            window=mobile_btn
        )
        canvas.update_idletasks()
        
        # Create text elements
        self.timer_label = canvas.create_text(
            popup_w // 2, 570,
            text="残り",
            font=('Arial', 20, "bold"),
            fill="#666666"
        )
        
        self.timer_display = canvas.create_text(
            popup_w // 2, 610,
            text="03:22",
            font=('Arial', 25, "bold"),
            fill="#ff6b35"
        )
        
        self.timer_canvas = canvas
        
        # Force all elements to render before showing
        canvas.update_idletasks()
        self.qr_display_frame.update_idletasks()
        
        # Small delay to ensure rendering is complete 
        self.qr_display_frame.after(10, self._show_qr_display_delayed)
        
        # Setup other components
        self.buffer = ""
        self.bind_all("<Key>", self._on_key_press)
        self.start_countdown_timer()


    def _show_qr_display_delayed(self):
        """Helper method to show the display after a small delay"""
        if self.qr_display_frame and self.qr_display_frame.winfo_exists():
            # Set final attributes
            self.qr_display_frame.attributes('-topmost', True)
            self.qr_display_frame.config(cursor="none")
            
            # Show the window
            self.qr_display_frame.deiconify()
            self.qr_display_frame.lift()
            
            # Start focus maintenance
            self._maintain_focus()

    def _maintain_focus(self):
        """Separate method for maintaining focus"""
        if hasattr(self, 'qr_display_frame') and self.qr_display_frame and self.qr_display_frame.winfo_exists():
            try:
                self.qr_display_frame.attributes('-topmost', True)
                self.after(500, self._maintain_focus)  # Check every 2 seconds
            except tk.TclError:
                # Window was destroyed, stop the loop
                pass
            
    def show_mobile_display(self):
        """Optimized version specifically for Raspberry Pi"""
        self.phone_input_active = True        
        self.close_qr_display()
        
        # Find root window
        root_window = self
        while getattr(root_window, 'master', None):
            root_window = root_window.master

        # Create popup window
        self.mobile_display_frame = tk.Toplevel(root_window)
        self.mobile_display_frame.withdraw()
        self.mobile_display_frame.overrideredirect(True)
        self.mobile_display_frame.resizable(False, False)
        self.mobile_display_frame.transient(root_window)
        self.mobile_display_frame.config(bg="#1B441C")
        
        # Calculate position
        popup_w, popup_h = 591, 827
        try:
            root_x = root_window.winfo_x()
            root_y = root_window.winfo_y()
            root_w = root_window.winfo_width()
            root_h = root_window.winfo_height()
            popup_x = root_x + (root_w - popup_w) // 2
            popup_y = root_y + (root_h - popup_h) // 2
        except:
            popup_x, popup_y = 134, 312

        self.mobile_display_frame.geometry(f"{popup_w}x{popup_h}+{popup_x}+{popup_y}")

        delay = 100 
        
        # Create canvas and setup in stages
        self.mobile_display_frame.after(delay, lambda: self._setup_mobile_canvas(popup_w, popup_h))

    def _setup_mobile_canvas(self, popup_w, popup_h):
        """Setup canvas in separate method to reduce blocking"""
        if not self.mobile_display_frame or not self.mobile_display_frame.winfo_exists():
            return
            
        canvas = tk.Canvas(
            self.mobile_display_frame, 
            width=popup_w, 
            height=popup_h, 
            highlightthickness=0, 
            bg="#1B441C"
        )
        canvas.pack(fill="both", expand=True)
        
        # Force immediate canvas update
        canvas.update_idletasks()
        
        # Schedule UI element creation
        self.mobile_display_frame.after(25, lambda: self._create_mobile_ui_elements(canvas, popup_w, popup_h))

    def _create_mobile_ui_elements(self, canvas, popup_w, popup_h):
        """Create UI elements in batches to reduce flickering"""
        if not self.mobile_display_frame or not self.mobile_display_frame.winfo_exists():
            return
        
        # Draw background first
        canvas.create_image(popup_w // 2, popup_h // 2, image=self.mobile_content_photo, anchor="center")
        canvas.update_idletasks()
        
        # Create input fields
        self._create_input_fields(canvas, popup_w, popup_h)
        canvas.update_idletasks()
        
        # Create buttons
        self._create_mobile_buttons(canvas, popup_w, popup_h)
        canvas.update_idletasks()
        
        # Create keypad
        self.create_keypad(canvas)
        canvas.update_idletasks()
        
        # Finally show the window
        delay = 100
        self.mobile_display_frame.after(delay, self._show_mobile_display_delayed)

    def _create_input_fields(self, canvas, popup_w, popup_h):
        """Create input fields separately"""
        # Create telephone input field
        self.telephone_entry = tk.Entry(
            canvas,
            font=('Arial', 16),
            bg='white',
            fg='black',
            relief='solid',
            borderwidth=2,
            width=15,
            justify='left',
            insertontime=0 
        )
        canvas.create_window(popup_w // 2 + 30, 245, anchor='center', window=self.telephone_entry)
        
        # Create password input field
        self.password_entry = tk.Entry(
            canvas,
            font=('Arial', 16),
            bg='white',
            fg='black',
            relief='solid',
            borderwidth=2,
            width=15,
            justify='left',
            insertontime=0 
        )
        canvas.create_window(popup_w // 2 + 30, 300, anchor='center', window=self.password_entry)
        
        # Bind events
        self.telephone_entry.bind('<FocusIn>', lambda e: self.set_active_field('telephone'))
        self.password_entry.bind('<FocusIn>', lambda e: self.set_active_field('password'))
        self.telephone_entry.bind('<Button-1>', self.on_telephone_click)
        self.password_entry.bind('<Button-1>', self.on_password_click)

    def _create_mobile_buttons(self, canvas, popup_w, popup_h):
        """Create buttons separately"""
        # Close button
        close_btn = tk.Button(
            canvas,
            image=self.photo_close,
            command=self.close_mobile_display,
            borderwidth=0,
            highlightthickness=0,
            relief='flat',
            bg='#388e3c',
            activebackground='#388e3c'
        )
        canvas.create_window(popup_w - 60, 35, anchor='center', window=close_btn)
        
        # Login buttons
        mobile_login_btn = tk.Button(
            canvas,
            image=self.mobile_login_photo,
            command=self.mobile_login,
            borderwidth=0,
            highlightthickness=0,
            relief='flat',
            bg='white',
            activebackground='white'
        )
        canvas.create_window(popup_w // 2 + 140, 730, anchor='center', window=mobile_login_btn)
        
        qr_login_btn = tk.Button(
            canvas,
            image=self.qr_login_photo,
            command=lambda: self.show_scan_display(self.flag),
            borderwidth=0,
            highlightthickness=0,
            relief='flat',
            bg='white',
            activebackground='white'
        )
        canvas.create_window(popup_w // 2 - 140, 730, anchor='center', window=qr_login_btn)    
        
    def _show_mobile_display_delayed(self):
        """Helper method to show the display after a small delay"""
        if self.mobile_display_frame and self.mobile_display_frame.winfo_exists():
            # Set final attributes
            self.mobile_display_frame.attributes('-topmost', True)
            self.mobile_display_frame.config(cursor="none")
            
            # Show the window
            self.mobile_display_frame.deiconify()
            self.mobile_display_frame.lift()
        self._maintain_focus()

    def _maintain_focus(self):
        """Separate method for maintaining focus"""
        if hasattr(self, 'mobile_display_frame') and self.mobile_display_frame and self.mobile_display_frame.winfo_exists():
            try:
                self.mobile_display_frame.attributes('-topmost', True)
                self.after(500, self._maintain_focus)  # Check every 2 seconds
            except tk.TclError:
                # Window was destroyed, stop the loop
                pass
        
    
    def create_keypad(self, canvas):
        """Create a 12-button keypad using PIL-loaded button images"""
        
        # 12-button keypad layout (4 rows, 3 columns)
        buttons = [
            ['1', '2', '3'],
            ['4', '5', '6'],
            ['7', '8', '9'],
            ['Clear', '0', '×']
        ]
        
        # Keypad positioning - adjust these based on your frame image
        keypad_start_x = 195  # X position where keypad starts
        keypad_start_y = 400 # Y position where keypad starts (below input fields)
        
        # Button spacing (adjust based on your button image sizes)
        btn_spacing_x = 100    # Horizontal space between button centers
        btn_spacing_y = 73    # Vertical space between button centers
        
        # Store button references
        self.keypad_buttons = []
        self.keypad_button_coords = {}
        
        for i, row in enumerate(buttons):
            for j, btn_text in enumerate(row):
                # Calculate button position
                x = keypad_start_x + j * btn_spacing_x
                y = keypad_start_y + i * btn_spacing_y
                
                # Get the specific button image for this button
                btn_image = self.btn_images.get(btn_text)
                
                if btn_image:
                    # Create button using the PIL-loaded image
                    btn_image_id = canvas.create_image(
                        x, y,
                        image=btn_image,
                        anchor="center",
                        tags=f"keypad_btn_{btn_text}",
                      
                    )
                    
                    # Store button information
                    button_info = {
                        'text': btn_text,
                        'image_id': btn_image_id,
                        'image': btn_image,
                        'position': (x, y)
                    }
                    self.keypad_buttons.append(button_info)
                    self.keypad_button_coords[btn_text] = button_info
                    
                    # Bind click events to the button
                    canvas.tag_bind(f"keypad_btn_{btn_text}", "<Button-1>", 
                                lambda e, t=btn_text: self.keypad_click(t))
                else:
                    print(f"Warning: Image for button '{btn_text}' not found")
            
    def set_initial_focus(self):
        """Set initial focus to telephone field"""
        if hasattr(self, 'telephone_entry') and self.telephone_entry:
            self.telephone_entry.focus_set()
            self.set_active_field('telephone')

    def on_telephone_click(self, event):
        """Handle clicking on telephone field"""
        self.telephone_entry.focus_set()
        self.set_active_field('telephone')


    def on_password_click(self, event):
        """Handle clicking on password field"""
        self.password_entry.focus_set()
        self.set_active_field('password')

    def set_active_field(self, field_name):
        """Set which input field is currently active"""
        self.active_entry_field = field_name

        
    def keypad_click(self, btn_text):
        """Handle keypad button clicks for both telephone and password fields"""
        
        # Get the currently active entry field
        current_entry = None
        if self.active_entry_field == 'telephone' and hasattr(self, 'telephone_entry'):
            current_entry = self.telephone_entry
        elif self.active_entry_field == 'password' and hasattr(self, 'password_entry'):
            current_entry = self.password_entry
        
        if current_entry:
            current_text = current_entry.get()
            
            if btn_text == 'Clear':
                # Clear the entire field
                current_entry.delete(0, tk.END)
            elif btn_text == '×':
                # Delete last character (backspace)
                if current_text:
                    current_entry.delete(len(current_text)-1)
            else:
                # Add number to the input (0-9)
                current_entry.insert(tk.END, btn_text)
    
    
    def mobile_login(self):
        telephone_value = self.telephone_entry.get()
        password_value = self.password_entry.get()
        if(self.api_client.fetch_data({
                    "api_token": API_TOKEN,
                    "phone_number": telephone_value,
                    "lite_pass": int(password_value)
                },PHONE_API)):
                        if(self.api_client.fetch_data({"access_token": self.router.state.get('access_token'),
                                                    "user_id" : self.router.state.get('user_id')}, USER_API)):
                            self.close_mobile_display()
                            if hasattr(self, 'main_display_frame') and self.main_display_frame.winfo_exists():
                                self.main_display_frame.destroy()
                                if(self.flag == 1):
                                    self.router.show("Settlement")
                                else:
                                    if(self.api_client.fetch_data({"access_token": self.router.state.get('access_token'),
                                                    "api_token" : API_TOKEN,
                                                    "registration_code": REGISTRATION_CODE}, YOYAKU_API)): 
                                        self.router.show("ExtendPage") 
                                    else:
                                        self.close_mobile_display()
                                        return        
                        else:
                            self.close_mobile_display()
                            return
          
            
    def close_qr_display(self):
        self.Qr_input_active = False
        """Close QR display and return to main menu"""
        if hasattr(self, 'countdown_job'):
            self.after_cancel(self.countdown_job)    
        if hasattr(self, 'countdown_active'):
            self.countdown_active = False
        if hasattr(self, 'qr_display_frame'):
            self.qr_display_frame.destroy()       
            # self.update_display()

    def close_mobile_display(self):
        """Close mobile display and cleanup"""
        if hasattr(self, 'mobile_display_frame') and self.mobile_display_frame:
            self.mobile_display_frame.destroy()
            self.mobile_display_frame = None
            
        # Clear entry references
        if hasattr(self, 'telephone_entry'):
            self.telephone_entry = None
        if hasattr(self, 'password_entry'):
            self.password_entry = None
            
        # Clear keypad references
        if hasattr(self, 'keypad_buttons'):
            self.keypad_buttons = []
        if hasattr(self, 'keypad_button_coords'):
            self.keypad_button_coords = {}
        self.phone_input_active = False
     
         
    def _on_key_press(self, event):
        if not self.Qr_input_active:
            return 
        if event.keysym == 'Return':  # End of QR input
            scanned_data = self.buffer.strip()
            self.buffer = ""
            if(self.api_client.fetch_data({
                "api_token": API_TOKEN,
                "qr_text": scanned_data
            },QR_API)):
                # if(self.charge_clicked == True):
                    if(self.api_client.fetch_data({"access_token": self.router.state.get('access_token'),
                                                "user_id" : self.router.state.get('user_id')}, USER_API)):
                        self.close_qr_display()
                        if hasattr(self, 'main_display_frame') and self.main_display_frame.winfo_exists():
                            self.main_display_frame.destroy()
                            if(self.flag == 1):
                                self.router.show("Settlement")
                            else:
                                if(self.api_client.fetch_data({"access_token": self.router.state.get('access_token'),
                                                    "api_token" : API_TOKEN,
                                                    "registration_code": REGISTRATION_CODE}, YOYAKU_API)): 
                                        self.router.show("ExtendPage") 
                                else:
                                    self.close_mobile_display()
                                    return              
                    else:
                        self.close_qr_display()
                        return     
            else:
                self.close_qr_display()
                return
        else:
            self.buffer += event.char
            
    def start_countdown_timer(self):
        if hasattr(self, 'countdown_job'):
            self.after_cancel(self.countdown_job)
        """Start the countdown timer"""
        self.countdown_time = 10  
        self.countdown_active = True
        self.update_timer()

    def update_timer(self):
        """Update the countdown timer display"""

        if not self.countdown_active or not hasattr(self, 'timer_canvas'):
            return
        if self.countdown_time > 0:
            minutes = self.countdown_time // 60
            seconds = self.countdown_time % 60
            time_text = f"{minutes:02d}:{seconds:02d}"
            # self.timer_display.configure(text=time_text)
            self.timer_canvas.itemconfig(self.timer_display, text=time_text)
            self.countdown_time -= 1
            # Store the job ID so we can cancel it later
            self.countdown_job = self.after(1000, self.update_timer)
        else:
            # Timer expired
            # self.timer_display.configure(text="00:00", text_color="red")
            self.timer_canvas.itemconfig(self.timer_display, text="00:00", fill="red")
            self.after(1000, self.close_qr_display) 
            
            
