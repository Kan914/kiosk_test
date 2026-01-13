import customtkinter as ctk
from tkinter import PhotoImage
from pathlib import Path
import tkinter as tk
from PIL import Image, ImageTk
import threading
import PaPay
import time
import serial
from fetch_api import APIClient
import os
from contextlib import contextmanager
from pages.Header import Header
from button_control import create_image_button, create_three_state_button , create_two_state_button
image_path = Path(__file__).parent.parent / "assets" / "UIImages"

QR_API = os.getenv('POINT_UPDATE_API')
class Settlement(tk.Frame):
    def __init__(self, parent, router):
        # Configure appearance
        super().__init__(parent, bg="#1B441C")
        self.router = router
        self.api_client = APIClient(router) 
        header = Header(self, self.router)
        header.pack(fill='x')  # Expand across the top
        self.pil_image = Image.open(image_path / "charge_bg.png")
        self.main_bg_image = ImageTk.PhotoImage(self.pil_image)
        
        self.back_image = Image.open(image_path / "menubtn.png")
        self.back_bg_image = ImageTk.PhotoImage(self.back_image)
        self.cash_insertion_active = False
        self.PaPay_start = False
        self.Credit_start = False
        self.Qr_start = False
        self.total_deposit = 0
        self.charge_amount = 0
        self.change_amount = 0
        self.total_claim = 0
        # Serial connection management
        self.ser = None
        self.serial_lock = threading.Lock()
        self.stop_io = threading.Event()
        # self.payment_thread = None
        # self.cancel_requested = threading.Event()
        
        # self.process_gui_updates()
    def update_display(self):
       # Create a canvas to hold the background image
        
        # Destroy old frame if it exists
        if hasattr(self, 'main_display_frame'):
            self.main_display_frame.destroy()

        canvas_width, canvas_height = 768, 944

        # Prepare image before showing the canvas
        # self.main_original_pil_image = self.pil_image
        # resized_image = self.main_original_pil_image.resize(
        #     (canvas_width, canvas_height),
        #     Image.Resampling.LANCZOS
        # )
        # self.main_bg_image = ImageTk.PhotoImage(resized_image)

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
        self.back_btn_window = self.main_display_frame.create_window(
            10, 22,
            anchor='w',
            window=self.back_btn
        )
   
        
        self.tel_display= self.main_display_frame.create_text(
        768 - 80, 195,  
        text=str(self.router.state.get('phone_number')),
        font=('Arial', 14, ),
        fill="#888888",
        anchor='e'
        )
        self.name_display= self.main_display_frame.create_text(
        768 - 80, 229,  
        text=self.router.state.get('first_name') + "" + self.router.state.get('last_name'),
        font=('Arial', 14, ),
        fill="#888888",
        anchor='e'
        )
        self.points_display= self.main_display_frame.create_text(
        768 - 80, 276,  
        text=str(self.router.state.get('user_points')) +"P",
        font=('Arial', 18,'bold' ),
        fill="#888888",
        anchor='e'
        )
        
        self.plus_points_display = self.main_display_frame.create_text(
        768 - 80, 325,  
        text="0P",
        font=('Arial', 18,'bold' ),
        fill="#cc671d",
        anchor='e'
        )
        
        self.charge_display= self.main_display_frame.create_text(
        768 - 80, 457,  
        text="0円",
        font=('Arial',18,'bold'),
        fill="#888888",
        anchor='e'
        )
        
        self.tax_display= self.main_display_frame.create_text(
        768 - 80, 502, 
        text="0円",
        font=('Arial',18,'bold'),
        fill="#888888",
        anchor='e'
        )
        
        self.total_display= self.main_display_frame.create_text(
        768 - 80, 547,  
        text="0円",
        font=('Arial',18,'bold'),
        fill="#888888",
        anchor='e'
        ) 
        
        self.claim_display= self.main_display_frame.create_text(
        768 - 80, 610,  
        text="0円",
        font=('Arial', 18,'bold'),
        fill="#0a894b",
        anchor='e'
        )
               
        self.deposit_display= self.main_display_frame.create_text(
        768 - 80, 655, 
        text="0円",
        font=('Arial', 18,'bold'),
        fill="#0a894b",
        anchor='e'
        )
        
        self.change_display= self.main_display_frame.create_text(
        768 - 80, 708,  
        text="0円",
        font=('Arial', 18,'bold'),
        fill="#0a894b",
        anchor='e'
        )                 
        # Create buttons on top of the background image
        self.create_menu_buttons()
    
    def parse_response(self,buffer):
        try:
            if buffer[2] == 0x77:
                status = buffer[4]
                result = "\n[キャンセル応答] "
                result += "正常キャンセル" if status == 0x00 else "タイムアウトキャンセル" if status == 0x01 else f"未定義の状態 ({status})"
                return 0

            if buffer[2] != 0x20:
                return 0

            status = buffer[4]
            amount_ascii_le = buffer[5:12]
            amount_ascii_be = amount_ascii_le[::-1]
            amount_str = amount_ascii_be.decode('ascii')
            method = buffer[12]
            datetime_raw = buffer[103:117].decode('ascii')
            
            result = [
                "\n[応答解析結果]",
                f"ステータス: {'成功' if status == 0x00 else '失敗'}",
                f"決済金額: {int(amount_str)} 円",
                f"決済手段: {'QR' if method == 0x21 else 'クレジットカード' if method == 0x10 else hex(method)}",
                f"日時: {datetime_raw}"
            ]
            if status == 0x00:
                return 1
            else:
                return 0
        except Exception as e:
            return 0
    
        
    # チェックサム計算（仕様書 Appendix 2）
    def calculate_checksum(self, data_bytes):
        checksum = 0
        for b in data_bytes:
            checksum += b
            if checksum > 0xFFFF:
                checksum = (checksum & 0xFFFF) + 1
        lsb = checksum & 0xFF
        msb = (checksum >> 8) & 0xFF
        return lsb, msb
    
    def select_amount(self,amount):
        self.reset_payment_buttons()
        if self.Qr_start == True or self.Credit_start == True:
            self.Qr_start = False
            self.Credit_start = False
            threading.Thread(target=self.send_cancel, daemon=True).start()
        self.charge_amount = amount

        self.total_claim = amount + amount / 10
        # self.total_claim = amount
        self.main_display_frame.itemconfig(self.plus_points_display, text=f"{self.router.state.get('user_points') + amount}P")
        self.main_display_frame.itemconfig(self.charge_display, text=f"{amount}円")
        self.main_display_frame.itemconfig(self.tax_display, text=f"{int(amount / 10)}円")
        self.main_display_frame.itemconfig(self.total_display, text=f"{int(amount / 10) + amount}円")
        self.main_display_frame.itemconfig(self.claim_display, text=f"{int(amount / 10) + amount}円")
                     
        self.credit_btn.enable()
        self.cash_btn.enable()
        self.qr_btn.enable()
        
    def create_menu_buttons(self):
        create_image_button(self.main_display_frame, 200, 200, image_path / "charge_moneybtn_1000.png", image_path / "charge_moneybtn_1000_pressed.png", command=lambda _:  self.select_amount(1000))
        create_image_button(self.main_display_frame, 200, 280, image_path / "charge_moneybtn_2000.png", image_path / "charge_moneybtn_2000_pressed.png",  command=lambda _: self.select_amount(2000))
        create_image_button(self.main_display_frame, 200, 360, image_path / "charge_moneybtn_5000.png", image_path / "charge_moneybtn_5000_pressed.png",  command=lambda _: self.select_amount(5000))
        create_image_button(self.main_display_frame, 200, 440, image_path / "charge_moneybtn_10000.png", image_path / "charge_moneybtn_10000_pressed.png",  command=lambda _: self.select_amount(10000))
        
        self.credit_btn = create_three_state_button(self.main_display_frame, 200, 620, image_path / "charge_paybtn_card_disabled.png", image_path / "charge_paybtn_card.png" ,image_path / "charge_paybtn_card_pressed.png", command=self.on_button_pressed)
        self.cash_btn = create_three_state_button(self.main_display_frame, 200, 720, image_path / "charge_paybtn_cash_disabled.png", image_path / "charge_paybtn_cash.png",  image_path / "charge_paybtn_cash_pressed.png", command=self.on_button_pressed)
        self.qr_btn = create_three_state_button(self.main_display_frame, 200, 820, image_path / "charge_paybtn_qr_disabled.png", image_path / "charge_paybtn_qr.png" ,image_path / "charge_paybtn_qr_pressed.png", command=self.on_button_pressed)
        self.confirm_btn = create_two_state_button(self.main_display_frame, 562, 790, image_path / "charge_confirmbtn_disabled.png", image_path / "charge_confirmbtn.png","white", command= self.confirm )
        
    def reset_payment_buttons(self):
        self.cash_insertion_active = False
        if self.PaPay_start:
            PaPay.exec('PayBack')
            self.PaPay_start = False
            self.total_deposit = 0
    
        
    def on_button_pressed(self,btn):
        
        if btn == self.cash_btn:
            print("TradeStart")
            self.cash_insertion_active = True
            PaPay.exec('TradeStart')  # Enable cash acceptor
            self.PaPay_start = True
            self.update_deposit_display()  # Start tracking
        else:
            self.cash_insertion_active = False
            if(self.PaPay_start):
                PaPay.exec('PayBack')
                
                self.PaPay_start = False    
                self.total_deposit = 0
            
        if btn == self.credit_btn:
            # if self.Qr_start == True:
            #     self.send_cancel()
            #     self.Qr_start = False
            if self.cash_insertion_active == True and self.PaPay_start == True:                
                PaPay.exec('PayBack')
                self.PaPay_start = False
                self.cash_insertion_active = False
            self.Credit_start = True
            self.qr_btn.disable()
            self.cash_btn.disable()
            self._command("10")
          
                
        if btn == self.qr_btn:
            # if self.Credit_start == True:
            #     self.send_cancel()
            #     self.Credit_start = False
            if self.cash_insertion_active == True and self.PaPay_start == True:                
                PaPay.exec('PayBack')
                self.PaPay_start = False
                self.cash_insertion_active = False
            self.Qr_start = True
            self.credit_btn.disable()
            self.cash_btn.disable()
            self._command("21")
           
    def open_serial(self):
        with self.serial_lock:
            if not self.ser or not self.ser.is_open:
                self.ser = serial.Serial('/dev/ttyUSB0', 115200, timeout=1)
   
    # Payment sending
    def send_payment(self):
        try:
            self.open_serial()
            print(f"\n決済要求送信: {self.last_command.hex().upper()}")
            with self.serial_lock:
                self.ser.write(self.last_command)

            buffer = bytearray()
            start_time = time.time()

            while time.time() - start_time < 120:
                if self.stop_io.is_set():
                    print("停止要求を検知: 受信ループを終了")
                    break

                data = self.ser.read(64)
                if data:
                    buffer.extend(data)
                    if buffer.startswith(b'\xFE') and buffer.endswith(b'\xEE'):
                        print(f"[{int(time.time()-start_time):03d}s] 完全応答受信: {buffer.hex().upper()}")
                        resp = self.parse_response(buffer)
                        if resp == 0:
                            self.after(0, self.button_tranformation)
                        elif resp == 1:
                            self.after(0,self.migration("CARD" if self.Credit_start else "QR"))
                        break
                else:
                    print(f"[{int(time.time()-start_time):03d}s] 受信継続中...")

            if not buffer and not self.stop_io.is_set():
                print("応答なし（タイムアウト）")
                self.after(0, self.button_tranformation)

        except Exception as e:
            print("送信エラー", str(e))
            
    def button_tranformation(self):
        if hasattr(self, 'main_display_frame') and self.main_display_frame.winfo_exists():
            if self.Credit_start == True:
                self.credit_btn.deselect()
                self.cash_btn.enable()
                self.qr_btn.enable()
                self.Credit_start = False
            if self.Qr_start == True:
                self.qr_btn.deselect()
                self.cash_btn.enable()
                self.credit_btn.enable()    
                self.Qr_start = False      
    
    
    def send_cancel(self):
        try:
            if not self.ser or not self.ser.is_open:
                print("⚠️ Serial port not open, cannot send cancel")
                return

            cancel_cmd = b"\xFE\x02\x71\x00\x71\x00\xEE"
            print(f"キャンセル要求送信: {cancel_cmd.hex().upper()}")

            with self.serial_lock:
                self.stop_io.set()  # signal any running receive loops to stop
                self.ser.write(cancel_cmd)
                self.ser.flush()

            # wait briefly for cancel response
            start = time.time()
            got_response = False
            while time.time() - start < 2:
                if self.ser.in_waiting:
                    resp = self.ser.read(self.ser.in_waiting)
                    print(f"キャンセル応答受信: {resp.hex().upper()}")
                    got_response = True
                    break
                time.sleep(0.1)

            if not got_response:
                print("⚠️ キャンセル応答なし（データ待ちなし）")
            # reset for next payment
            self.stop_io.clear() 

        except Exception as e:
            print(f"キャンセル送信エラー: {e}")
    
    def format_amount_ascii_le(self, amount):
        val = int(amount)
        padded = f"{val:07d}"
        ascii_bytes = [ord(c) for c in padded]
        ascii_le = ascii_bytes[::-1]
        return ascii_le
    
    
    def _command(self, method):
        self.stop_io.clear()
        amount_le_bytes = self.format_amount_ascii_le(str(int(self.total_claim)))
        body = bytes([0x10, 0x00] + amount_le_bytes + [int(method, 16), 0x00, 0x1E, 0x02])
        checksum = self.calculate_checksum(list(body))
        length = len(body)
        self.last_command = bytes([0xFE, length]) + body + bytes(checksum) + bytes([0xEE])
        threading.Thread(target=self.send_payment, daemon=True).start()
            
    def back_display(self):
        # Stop background deposit updates
        if hasattr(self, 'after_id') and self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None

        # Stop cash insertion
        self.cash_insertion_active = False

        self.stop_io.set()
        # Cancel payment in serial safely
        threading.Thread(target=self.send_cancel, daemon=True).start()
        
        if hasattr(self, 'main_display_frame') and self.main_display_frame.winfo_exists():
            self.main_display_frame.destroy()
        self.cash_insertion_active = False
        PaPay.exec('PayBack')
        self.router.state.reset()    
        self.router.show("FrontPage")
        
        
    def update_deposit_display(self):
        """Check for new cash and update the display."""
        if self.cash_insertion_active:
            new_amount = PaPay.getInt('RemainAmount')
            ReturnLever = PaPay.getInt('ReturnLever')
            # print(ReturnLever)
            if ReturnLever == 0:
                if new_amount > self.total_deposit:
                    self.total_deposit = new_amount                  
                    self.main_display_frame.itemconfig(self.deposit_display, text=f"{self.total_deposit}円")                   
                    if(self.total_deposit >= self.total_claim ):
                        self.change_amount = self.total_deposit - self.total_claim 
                        self.main_display_frame.itemconfig(self.change_display, text=f"{int(self.change_amount)}円")
                        self.confirm_btn.enable()
                # self.deposit_label.config(text=f"入金: {self.total_deposit}円")
            else:
                self.change_amount = 0
                self.total_deposit = 0
                self.confirm_btn.disable()
                self.main_display_frame.itemconfig(self.deposit_display, text=f"{self.total_deposit}円")
                self.main_display_frame.itemconfig(self.change_display, text=f"{self.change_amount}円")
                PaPay.exec('PayBack')
                self.cash_btn.enable()
                self.cash_insertion_active = False
                if self.after_id:
                    self.after_cancel(self.after_id)
                    self.after_id = None                    
            self.after_id = self.after(100, self.update_deposit_display)   
    

    def confirm(self):
        # if self.charge_amount > 0:               
            # if self.total_deposit >=  self.charge_amount:
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        PaPay.setInt('PaymentAmount', int(self.total_claim))
        # if(self.total_deposit >= self.total_claim):                   
        PaPay.exec('Pay')
        # self.reset_(self.change, self.charge_amount, self.total_deposit)
        self.migration("CASH")        
        
                         
    def migration(self, method):
        """Thread-safe migration to CompletePage based on payment method."""

        def do_migration():
            if hasattr(self, 'main_display_frame') and self.main_display_frame.winfo_exists():
                # API request
                success = self.api_client.fetch_data({
                    "access_token": self.router.state.get('access_token'),
                    "user_id": int(self.router.state.get('user_id')),
                    "charge_points": int(self.charge_amount),
                    "payment_currency": method,
                    "payment_txn_id": ""
                }, QR_API)

                if success:
                    self.change = 0
                    self.total_deposit = 0
                    self.charge_amount = 0
                    self.main_display_frame.destroy()
                    self.router.show("CompletePage")

        # If called from a background thread, schedule on main thread
        if threading.current_thread() != threading.main_thread():
            self.after(0, do_migration)
        else:
            do_migration()   
                            
                            
                            