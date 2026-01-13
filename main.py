import tkinter as tk
from router import PageRouter
import customtkinter as ctk
import time
# Import page classes
from pages.front_page import FrontUI
from pages.settlement_page import Settlement
from pages.complete_page import EndPage
from pages.extend_page import Extend
from pages.complete_extend_page import EndExtendPage
from dotenv import load_dotenv
load_dotenv()
import os
import serial
from Common import PaLog
from Common import PaMsg
import PaPay
PaLog.start('KIOSKName')
import json
width = os.getenv('WINDOW_X')
height = os.getenv('WINDOW_Y')
class Main:
    def __init__(self):
        paramFile = '../kiosk.json'
        if os.path.exists(paramFile):
            file = open(paramFile, 'r',encoding="utf-8")
            root = json.load(file)
            file.close()
            
        file = open('../system.json', 'r',encoding="utf-8")
        root = json.load(file)
        file.close()
        
        self.PublicName = root['PublicName']
        self.KIOSKID = root['KIOSKID'] 
        
        self.soKIOSK = PaMsg.PaMsg('KIOSK', True)   
        PaPay.setString('LogName', root['PaPay'])
        logAddr = root['log']
        PaPay.setInt('LogPort', logAddr['port'])
        PaPay.setString('LogIP', logAddr['ip'])
       
        PaPay.setString('Folder', '/home/pi/Desktop/PaPay')  
        PaPay.start() 

       
        
        # time.sleep(2)
        # # SafetySW = PaPay.getInt('CMErrSafetySW')
        # # Check if system is properly initialized
        # print("=== Before InitCredit ===")
        # print(f"Busy: {PaPay.getInt('Busy')}")
        # print(f"Error: {PaPay.getInt('Error')}")
        # print(f"Current TUBE values:")
        # print(f"  TUBEC10: {PaPay.getInt('TUBEC10')}")
        # print(f"  TUBEC50: {PaPay.getInt('TUBEC50')}")
        # print(f"  TUBEC100: {PaPay.getInt('TUBEC100')}")
        # print(f"  TUBEC500: {PaPay.getInt('TUBEC500')}")
        # print(f"  TUBESUB: {PaPay.getInt('TUBESUB')}")

        # # Execute InitCredit
        # result = PaPay.exec('InitCredit')
        # print(f"\nInitCredit execution result: {result}")

        # if result == 0:
        #     print("InitCredit failed! Possible reasons:")
        #     print("- Hardware not connected")
        #     print("- System not in Ready state")
        #     print("- Another operation in progress")
        # else:
        #     # Wait a moment for the operation to complete
        #     time.sleep(1)
            
        #     print("\n=== After InitCredit ===")
        #     print(f"Expected TUBE values (from Init in XML):")
        #     print(f"Should be TUBEC10=50, TUBEC50=50, TUBEC100=70, TUBEC500=40, TUBESUB=80")
            
        #     print(f"Actual TUBE values:")
        #     print(f"  TUBEC10: {PaPay.getInt('TUBEC10')}")
        #     print(f"  TUBEC50: {PaPay.getInt('TUBEC50')}")
        #     print(f"  TUBEC100: {PaPay.getInt('TUBEC100')}")
        #     print(f"  TUBEC500: {PaPay.getInt('TUBEC500')}")
        #     print(f"  TUBESUB: {PaPay.getInt('TUBESUB')}")
            
        #     print(f"\nOther cleared values:")
        #     print(f"  TINC10: {PaPay.getInt('TINC10')} (should be 0)")
        #     print(f"  TINC50: {PaPay.getInt('TINC50')} (should be 0)")
        #     print(f"  TINC100: {PaPay.getInt('TINC100')} (should be 0)")
        #     print(f"  TINC500: {PaPay.getInt('TINC500')} (should be 0)")
        self.send_status_request()
        # pass
    def send_status_request(self):
        try:
            ser = serial.Serial(
                port='/dev/ttyUSB0',
                baudrate=115200,        # ← ここを仕様準拠に修正
                bytesize=8,
                parity=serial.PARITY_NONE,
                stopbits=1,
                timeout=2
            )
            print("ポート COM5 を開きました")

            # 状態要求コマンド（動作確認済み電文を使う場合）
            command = bytes.fromhex('FE 02 30 00 30 00 EE') #3番目と5番目で"30"なら状態要求,"71"ならキャンセル
            print("コマンド送信:", command.hex())
            ser.write(command)

            # 応答読み取り
            response = ser.read(100)
            if response:
                print("受信応答:", response.hex())
            else:
                print("応答なし（タイムアウト）")

            ser.close()
            print("ポートを閉じました")

        except serial.SerialException as e:
            print(f"シリアル通信エラー: {e}")
            
if __name__ == "__main__":
    root = tk.Tk()
    root.geometry(f"{width}x{height}")
    root.attributes("-fullscreen", True)
    root.resizable(False, False)

    router = PageRouter(root)
    
    # Register all pages 
    router.register("FrontPage", FrontUI)
    router.register("Settlement", Settlement)
    router.register("CompletePage", EndPage )
    router.register("ExtendPage", Extend)
    router.register("EndExtendPage", EndExtendPage)
    # Show the first page
    router.show("FrontPage")
    app = Main()
    root.config(cursor="none")
    root.mainloop()

    # PaPay.end()
