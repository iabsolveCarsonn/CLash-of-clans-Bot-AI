import customtkinter as ctk
import datetime 
import psutil 
import threading 
import time
import os
import subprocess
import cv2
import numpy as np
import win32gui 
import win32process 
from ppadb.client import Client as AdbClient 
import pytesseract

# --- Konfigurasi Awal ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")

# Konstanta Paket Game
pytesseract.pytesseract.tesseract_cmd = r'C:\Users\Cfx\AppData\Local\Programs\Tesseract-OCR\tesseract.exe'
COC_PACKAGE = "com.supercell.clashofclans" # <--- BARU: ID Game CoC

class GameBotGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Bot Clash of Clans NTA (Ultimate + Detection)")
        self.geometry("400x750")  # Sedikit diperpanjang
        self.resizable(False, False)
        
        self.is_running = False 
        self.adb_device = None 

        # Kamus Data Emulator
        self.emulator_targets = {
            "dnplayer.exe": "LDPlayer",
            "Nox.exe": "Nox App Player",
            "HD-Player.exe": "BlueStacks",
            "NemuPlayer.exe": "MuMu Player (Old)",
            "MuMuVMMHeadless.exe": "MuMu Player (Engine)"
        }

        # =====================================================
        # LAYOUT GUI
        # =====================================================
        self.menu_frame = ctk.CTkFrame(self, height=40, corner_radius=0, fg_color="transparent")
        self.menu_frame.pack(fill="x", padx=10, pady=(5, 0))
        
        self.btn_nav_home = ctk.CTkButton(self.menu_frame, text="Home", fg_color="transparent", 
                                          text_color="white", width=50, hover_color="#444", font=("Arial", 14, "bold"),
                                          command=self.show_home_frame)
        self.btn_nav_home.pack(side="left", padx=5)

        self.btn_nav_logs = ctk.CTkButton(self.menu_frame, text="Logs", fg_color="transparent", 
                                          text_color="gray", width=50, hover_color="#444", font=("Arial", 14, "bold"),
                                          command=self.show_logs_frame)
        self.btn_nav_logs.pack(side="left", padx=5)

        self.separator = ctk.CTkFrame(self, height=2, fg_color="gray")
        self.separator.pack(fill="x", padx=0, pady=(0, 5))

        # --- HOME FRAME ---
        self.home_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.home_frame.pack(fill="both", expand=True)

        # 1. EMULATOR DETECTION
        self.emulator_frame = ctk.CTkFrame(self.home_frame, fg_color="transparent")
        self.emulator_frame.pack(fill="x", padx=20, pady=(10, 5))
        ctk.CTkLabel(self.emulator_frame, text="Detected Process:", font=("Arial", 12, "bold")).pack(side="left")
        
        self.select_emu_frame = ctk.CTkFrame(self.emulator_frame, fg_color="transparent")
        self.select_emu_frame.pack(side="right", fill="x", expand=True, padx=(10, 0))
        self.combo_emulator = ctk.CTkOptionMenu(self.select_emu_frame, values=["No Emulator Found"])
        self.combo_emulator.pack(side="left", fill="x", expand=True)
        self.btn_refresh = ctk.CTkButton(self.select_emu_frame, text="↻", width=30, fg_color="#444", hover_color="#666", command=self.scan_running_emulators)
        self.btn_refresh.pack(side="right", padx=(5, 0))

        # 2. ADB CONNECTION
        self.adb_frame = ctk.CTkFrame(self.home_frame, border_width=1, border_color="#FFC107") 
        self.adb_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(self.adb_frame, text="ADB Connection", text_color="#FFC107", font=("Arial", 11, "bold")).pack(pady=(5,0))
        
        self.adb_input_frame = ctk.CTkFrame(self.adb_frame, fg_color="transparent")
        self.adb_input_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(self.adb_input_frame, text="Port:").pack(side="left")
        
        self.entry_port = ctk.CTkEntry(self.adb_input_frame, width=80, placeholder_text="7555")
        self.entry_port.insert(0, "7555") 
        self.entry_port.pack(side="left", padx=10)
        
        self.btn_adb_connect = ctk.CTkButton(self.adb_input_frame, text="Connect", width=80, fg_color="#2E7D32", hover_color="#1B5E20", command=self.connect_adb)
        self.btn_adb_connect.pack(side="right")
        
        self.lbl_adb_status = ctk.CTkLabel(self.adb_frame, text="Status: Disconnected", text_color="red", font=("Arial", 10))
        self.lbl_adb_status.pack(pady=(0, 5))

        # --- [BARU] 3. GAME STATUS CHECKER ---
        self.game_status_frame = ctk.CTkFrame(self.home_frame, fg_color="#1e1e1e")
        self.game_status_frame.pack(fill="x", padx=20, pady=5)
        self.lbl_coc_status = ctk.CTkLabel(self.game_status_frame, text="Game Status: Waiting ADB...", text_color="gray", font=("Arial", 12, "bold"))
        self.lbl_coc_status.pack(pady=5)
        self.btn_check_game = ctk.CTkButton(self.game_status_frame, text="Check Game Now", height=25, fg_color="#555", command=self.check_game_is_running)
        self.btn_check_game.pack(pady=(0,5))

        # 4.
        # --- SISIPKAN INI DI ANTARA ADB FRAME DAN CONTROLS ---
        self.farm_frame = ctk.CTkFrame(self.home_frame, border_width=1, border_color="#2196F3") 
        self.farm_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(self.farm_frame, text="Target Loot (Minimal)", text_color="#2196F3", font=("Arial", 11, "bold")).pack(pady=(5,0))

        # --- [BARU] 4. UPGRADE WALL SETTINGS ---
        self.wall_frame = ctk.CTkFrame(self.home_frame, border_width=1, border_color="#F44336") # Merah
        self.wall_frame.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(self.wall_frame, text="Auto Upgrade Wall (Home)", text_color="#F44336", font=("Arial", 11, "bold")).pack(pady=(5,0))

        self.chk_wall_active = ctk.CTkCheckBox(self.wall_frame, text="Aktifkan Upgrade Wall")
        self.chk_wall_active.pack(anchor="w", padx=10, pady=(5, 5))

        # Input Batas Gold (Simpan sisa)
        self.row_wall_gold = ctk.CTkFrame(self.wall_frame, fg_color="transparent")
        self.row_wall_gold.pack(fill="x", padx=10, pady=2)
        ctk.CTkLabel(self.row_wall_gold, text="Sisakan Gold:", width=90, anchor="w").pack(side="left")
        self.entry_wall_gold = ctk.CTkEntry(self.row_wall_gold, width=110, placeholder_text="1000000")
        self.entry_wall_gold.insert(0, "1000000")
        self.entry_wall_gold.pack(side="right")

        # Input Batas Elixir (Simpan sisa)
        self.row_wall_elix = ctk.CTkFrame(self.wall_frame, fg_color="transparent")
        self.row_wall_elix.pack(fill="x", padx=10, pady=2)
        ctk.CTkLabel(self.row_wall_elix, text="Sisakan Elixir:", width=90, anchor="w").pack(side="left")
        self.entry_wall_elixir = ctk.CTkEntry(self.row_wall_elix, width=110, placeholder_text="1000000")
        self.entry_wall_elixir.insert(0, "1000000")
        self.entry_wall_elixir.pack(side="right")
        
        # Input Gold
        self.row_gold = ctk.CTkFrame(self.farm_frame, fg_color="transparent")
        self.row_gold.pack(fill="x", padx=10, pady=2)
        ctk.CTkLabel(self.row_gold, text="Min Gold:", width=80, anchor="w").pack(side="left")
        self.entry_gold = ctk.CTkEntry(self.row_gold, width=120, placeholder_text="200000")
        self.entry_gold.insert(0, "200000") # Default
        self.entry_gold.pack(side="right")

        # Input Elixir
        self.row_elix = ctk.CTkFrame(self.farm_frame, fg_color="transparent")
        self.row_elix.pack(fill="x", padx=10, pady=2)
        ctk.CTkLabel(self.row_elix, text="Min Elixir:", width=80, anchor="w").pack(side="left")
        self.entry_elixir = ctk.CTkEntry(self.row_elix, width=120, placeholder_text="200000")
        self.entry_elixir.insert(0, "200000") # Default
        self.entry_elixir.pack(side="right")

        # 5. CONTROLS
        self.control_frame = ctk.CTkFrame(self.home_frame, fg_color="transparent")
        self.control_frame.pack(fill="x", padx=20, pady=20)
        self.btn_start = ctk.CTkButton(self.control_frame, text="Start Bot", fg_color="#FFC107", text_color="black", hover_color="#FFA000", width=120, corner_radius=20, command=self.on_click_start) 
        self.btn_start.pack(side="left", padx=10, expand=True)
        self.btn_stop = ctk.CTkButton(self.control_frame, text="Stop", fg_color="#D32F2F", text_color="white", hover_color="#B71C1C", width=120, corner_radius=20, command=self.on_click_stop) 
        self.btn_stop.pack(side="right", padx=10, expand=True)

        # LOGS FRAME
        self.logs_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.log_textbox = ctk.CTkTextbox(self.logs_frame, width=360, height=450, activate_scrollbars=True)
        self.log_textbox.pack(padx=20, pady=20, fill="both", expand=True)
        self.log_textbox.configure(state="disabled")

        self.scan_running_emulators()

    # --- HELPER UI ---

    def show_home_frame(self):
        self.logs_frame.pack_forget()
        self.home_frame.pack(fill="both", expand=True)
        self.btn_nav_home.configure(text_color="white")
        self.btn_nav_logs.configure(text_color="gray")

    def show_logs_frame(self):
        self.home_frame.pack_forget()
        self.logs_frame.pack(fill="both", expand=True)
        self.btn_nav_home.configure(text_color="gray")
        self.btn_nav_logs.configure(text_color="white")

    def write_log(self, message, type="info"):
        current_time = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_textbox.configure(state="normal")
        prefix = "[INFO]"
        if type == "error": prefix = "[ERR ]"
        if type == "success": prefix = "[OK  ]"
        if type == "system": prefix = "[SYS ]"
        if type == "game": prefix = "[GAME]" # <--- BARU
        self.log_textbox.insert("end", f"{current_time} {prefix} : {message}\n")
        jumlah_baris = int(self.log_textbox.index('end-1c').split('.')[0])
        # Hapus HANYA JIKA baris sudah lebih dari 30
        if jumlah_baris > 30:
            self.log_textbox.delete("1.0", "2.0")
        self.log_textbox.see("end")
        self.log_textbox.configure(state="disabled")

    # --- LOGIKA 1: DETEKSI PID WINDOWS ---
    def scan_running_emulators(self):
        found_emulators = []
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                if proc.info['name'] in self.emulator_targets:
                    display_name = self.emulator_targets[proc.info['name']]
                    found_emulators.append(f"{display_name} (PID: {proc.info['pid']})")
            except: pass
        
        if found_emulators:
            self.combo_emulator.configure(values=found_emulators)
            self.combo_emulator.set(found_emulators[0])
        else:
            self.combo_emulator.configure(values=["No Emulator Found"])
            self.combo_emulator.set("No Emulator Found")

    # --- LOGIKA 2: AUTO START ADB SERVER ---
    def start_adb_server(self):
        adb_path = "adb.exe" 
        if not os.path.exists(adb_path):
            self.write_log("File 'adb.exe' TIDAK DITEMUKAN!", "error")
            return False
        try:
            subprocess.run([adb_path, "start-server"], creationflags=0x08000000, check=True)
            return True
        except Exception as e:
            self.write_log(f"Gagal menyalakan ADB Server: {e}", "error")
            return False

    # --- LOGIKA 3: KONEKSI ADB ---
    def connect_adb(self):
        if not self.start_adb_server():
            return
        port_str = self.entry_port.get()
        if not port_str.isdigit():
            self.write_log("ADB Error: Port harus angka", "error")
            return
        
        port = int(port_str)
        self.write_log(f"Connecting ADB to 127.0.0.1:{port}...", "info")
        
        try:
            client = AdbClient(host="127.0.0.1", port=5037)
            client.remote_connect("127.0.0.1", port)
            device = client.device(f"127.0.0.1:{port}")
            
            if device:
                self.adb_device = device
                self.lbl_adb_status.configure(text=f"Status: Connected ({port})", text_color="green")
                self.write_log("ADB CONNECTED! Mode Minimized siap.", "success")
                self.check_game_is_running() # <--- BARU: Langsung cek game pas connect
            else:
                self.lbl_adb_status.configure(text="Status: Failed", text_color="red")
                self.write_log("Gagal connect. Cek Port Emulator.", "error")
                
            # Hubungkan ke ADB Lokal
            client = AdbClient(host="127.0.0.1", port=5037)
            
            # Cari perangkat yang tercolok kabel
            devices = client.devices()
            
            if not devices:
                self.write_log("HP tidak terdeteksi! Cek kabel data.", "error")
                return

            # Ambil HP pertama yang ketemu
            device = devices[0]
            self.adb_device = device
            
            # Tampilkan Serial Number HP di log
            serial = device.serial
            self.write_log(f"BERHASIL KONEK KE HP! ({serial})", "success")
            
            # Cek game
            self.check_game_is_running()
                
        except Exception as e:
            self.write_log(f"ADB Error: {e}", "error")

    # --- [BARU] LOGIKA 4: CEK APAKAH GAME JALAN ---
    # --- [DIPERBAIKI] LOGIKA 4: CEK APAKAH GAME JALAN (UNIVERSAL) ---
    def check_game_is_running(self):
        """Mengecek CoC dengan 3 metode berbeda agar tembus semua Emulator"""
        if self.adb_device is None:
            self.write_log("Belum connect ADB!", "error")
            return False

        try:
            # METODE 1: Cek Fokus Window (Paling Akurat)
            # Ini melihat apa yang sedang di-highlight di layar
            cmd1 = "dumpsys window windows | grep -E 'mCurrentFocus|mFocusedApp'"
            result1 = self.adb_device.shell(cmd1)
            
            # METODE 2: Cek Resumed Activity (Cara Lama)
            cmd2 = "dumpsys activity activities | grep mResumedActivity"
            result2 = self.adb_device.shell(cmd2)

            # METODE 3: Cek Process List (Paling Kasar)
            # Asal gamenya nyala (walau di background), dia akan terdeteksi
            cmd3 = f"pidof {COC_PACKAGE}"
            result3 = self.adb_device.shell(cmd3)

            # --- LOGIKA PENENTUAN ---
            if COC_PACKAGE in str(result1) or COC_PACKAGE in str(result2):
                self.lbl_coc_status.configure(text="Clash of Clans: RUNNING (Foreground)", text_color="#00E676")
                self.write_log("Game detected (Active on Screen).", "game")
                return True
            
            elif result3 and "not found" not in str(result3).lower() and str(result3).strip() != "":
                # Game jalan tapi mungkin terminimalize atau ketutup notifikasi
                self.lbl_coc_status.configure(text="Clash of Clans: BACKGROUND", text_color="orange")
                self.write_log("Game is running but maybe in background.", "game")
                return True
                
            else:
                self.lbl_coc_status.configure(text="Clash of Clans: NOT FOUND", text_color="#FF5252")
                # Debugging: Tulis ke log apa yang sebenarnya dilihat bot (biar kita tau)
                self.write_log(f"Debug Info: Bot melihat -> {str(result1)[:50]}...", "system") 
                return False

        except Exception as e:
            self.write_log(f"Gagal cek game: {e}", "error")
            return False

    # --- FUNGSI BARU: CARI & KLIK GAMBAR ---
    # def find_and_click_image(self, image_name, threshold=0.8):
    #     if not os.path.exists(image_name):
    #         self.write_log(f"Gambar '{image_name}' tidak ditemukan.", "error")
    #         return False

    #     try:
    #         # 1. Ambil Screenshot
    #         image_bytes = self.adb_device.screencap()
    #         screen_img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
    #         template_img = cv2.imread(image_name)

    #         # 2. Cocokkan Gambar
    #         result = cv2.matchTemplate(screen_img, template_img, cv2.TM_CCOEFF_NORMED)
    #         _, max_val, _, max_loc = cv2.minMaxLoc(result)

    #         if max_val >= threshold:
    #             # 3. Hitung Tengah & Klik
    #             h, w = template_img.shape[:2]
    #             cx = int(max_loc[0] + w / 2)
    #             cy = int(max_loc[1] + h / 2)
                
    #             self.adb_device.shell(f"input tap {cx} {cy}")
    #             self.write_log(f"KLIK GAMBAR! (Akurasi: {max_val:.2f})", "success")
    #             return True
    #         return False
    #     except Exception as e:
    #         self.write_log(f"Error Vision: {e}", "error")
    #         return False

    # --- FUNGSI BARU: BACA ANGKA (OCR) ---
    # --- UPDATE: FUNGSI BACA LEBIH PINTAR ---
    def read_screen_text(self):
        try:
            # 1. Screenshot & Crop
            image_bytes = self.adb_device.screencap()
            img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
            
            # CROP AREA: [Y1:Y2, X1:X2]
            # Ini area pojok kiri atas tempat tulisan Gold/Elixir
            # Kalau resolusimu beda, mungkin ini motongnya kejauhan/kedekatan.
            # Cek file 'debug_ocr.png' nanti setelah bot jalan.
            loot_area = img[115:205, 77:215] 

            # 2. Pre-processing (Hitam Putih Ekstrim)
            gray = cv2.cvtColor(loot_area, cv2.COLOR_BGR2GRAY)
            # Thresholding: Ubah jadi Hitam-Putih tegas
            _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)

            # (DEBUG) Simpan apa yang dilihat bot
            cv2.imwrite("debug_ocr.png", thresh)

            # 3. Baca Text
            # psm 6 = Assume a single uniform block of text
            text = pytesseract.image_to_string(thresh, config='--psm 6')
            
            # 4. Bersihkan Hasil (PENTING: HAPUS SPASI DULU)
            clean_numbers = []
            
            # Pisahkan per baris
            lines = text.split('\n')
            for line in lines:
                # Hapus kata-kata sampah (misal "Available Loot")
                if "Loot" in line or "Available" in line:
                    continue
                
                # Ganti huruf 'O' atau 'S' jadi angka (OCR sering salah baca)
                line = line.replace('O', '0').replace('o', '0').replace('S', '5')
                
                # Ambil HANYA angka
                # Contoh: "500 896" -> "500896"
                digits_only = "".join(filter(str.isdigit, line))
                
                if len(digits_only) > 0:
                    clean_numbers.append(int(digits_only))

            # Asumsi: Angka terbesar biasanya Gold/Elixir, angka kecil biasanya Trophy/Lainnya
            # Kita ambil 2 angka pertama yang ditemukan
            gold = clean_numbers[0] if len(clean_numbers) > 0 else 0
            elixir = clean_numbers[1] if len(clean_numbers) > 1 else 0
            
            return gold, elixir

        except Exception as e:
            self.write_log(f"Gagal baca loot: {e}", "error")
            return 0, 0

    # --- FUNGSI BARU: BACA RESOURCE HOME (KOORDINAT KHUSUS) ---
    # --- FUNGSI BARU: CEK RESOURCE PAKAI WARNA (Tanpa OCR) ---
    # --- UPDATE: BACA RESOURCE WARNA (Diperbaiki untuk Emas Pucat) ---
    def read_home_resources(self):
        try:
            # 1. Ambil Screenshot
            image_bytes = self.adb_device.screencap()
            img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
            
            # --- CEK WARNA GOLD ---
            # Koordinat: Y1=40, Y2=50, X1=1298, X2=1327
            gold_area = img[40:50, 1298:1327]
            avg_gold = np.mean(gold_area, axis=(0, 1)) # [Blue, Green, Red]
            
            # LOGIKA BARU (Lebih Santai):
            # Emas = Merah Tinggi (>160), Hijau Tinggi (>160), Biru Sedang (<160)
            # Gambar kamu: B=105, G=216, R=240 -> Masuk kriteria ini
            is_gold_full = (avg_gold[2] > 160 and avg_gold[1] > 160 and avg_gold[0] < 160)
            
            # --- CEK WARNA ELIXIR ---
            # Koordinat: Y1=122, Y2=134, X1=1297, X2=1314
            elixir_area = img[122:134, 1297:1314]
            avg_elixir = np.mean(elixir_area, axis=(0, 1))
            
            # Logika Ungu: Merah Tinggi, Biru Tinggi, Hijau Rendah
            is_elixir_full = (avg_elixir[2] > 130 and avg_elixir[0] > 130 and avg_elixir[1] < 150)

            # --- DEBUGGING CEREWET (Biar tau bot lihat warna apa) ---
            # Ini akan mencetak angka warna ke terminal VS Code
            print(f"DEBUG WARNA -> Gold: {avg_gold} | Elixir: {avg_elixir}")

            # Return Nilai
            gold_val = 9999999 if is_gold_full else 0
            elixir_val = 9999999 if is_elixir_full else 0
            
            return gold_val, elixir_val

        except Exception as e:
            self.write_log(f"Gagal Cek Warna: {e}", "error")
            return 0, 0
    def launch_coc(self):
        """Membuka CoC jika belum jalan (Opsional)"""
        if self.adb_device:
            self.write_log("Attempting to launch CoC...", "game")
            self.adb_device.shell(f"monkey -p {COC_PACKAGE} -c android.intent.category.LAUNCHER 1")

    # --- TOMBOL MULAI ---
    def on_click_start(self):
        if not self.is_running:
            if self.adb_device is None:
                self.write_log("ADB belum connect!", "error")
                return
            
            # Kita cek status cuma buat info, JANGAN stop bot kalau False
            self.check_game_is_running() 
            
            self.is_running = True
            self.show_logs_frame()
            self.write_log("BOT STARTED - Mode Vision", "success")
            
            # Jalankan thread background
            threading.Thread(target=self.bot_background_logic, daemon=True).start()
    def on_click_stop(self):
        if self.is_running:
            self.is_running = False
            self.write_log("Stopping bot...", "error")

    # --- FUNGSI BARU: CARI POSISI TEKS "WALL" ---
    def find_text_coordinate(self, target_text="Wall"):
        try:
            image_bytes = self.adb_device.screencap()
            img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
            
            # CROP AREA MENU SUGGESTED UPGRADES
            # Koordinat dari Partner: Y1:173, Y2:686, X1:617, X2:695
            # (Area ini sempit memanjang ke bawah, khusus buat baca nama bangunan)
            menu_area = img[173:686, 617:695]
            
            # Pre-process
            gray = cv2.cvtColor(menu_area, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
            
            # DEBUG: Simpan apa yang dibaca
            cv2.imwrite("debug_wall_list.png", thresh)

            # Tesseract Data (Bukan string biasa, tapi data lengkap dgn koordinat)
            data = pytesseract.image_to_data(thresh, output_type=pytesseract.Output.DICT, config='--psm 6')
            
            n_boxes = len(data['text'])
            for i in range(n_boxes):
                word = data['text'][i].strip()
                
                # Cek apakah kata ini mengandung "Wall"
                if target_text.lower() in word.lower():
                    # DAPAT! Ambil koordinat relatif terhadap crop area
                    x, y, w, h = data['left'][i], data['top'][i], data['width'][i], data['height'][i]
                    
                    # Konversi ke Koordinat Layar Asli
                    real_x = 617 + x + (w // 2)
                    real_y = 173 + y + (h // 2)
                    
                    self.write_log(f"Ketemu '{word}' di ({real_x}, {real_y})", "vision")
                    return real_x, real_y
            
            return None, None

        except Exception as e:
            self.write_log(f"Error cari teks: {e}", "error")
            return None, None

    # --- FUNGSI BARU: ZOOM OUT (CUBIT LAYAR) ---
    # --- FUNGSI BARU: ZOOM OUT (CUBIT MASUK / PINCH IN) ---
    # --- FUNGSI BARU: ZOOM OUT (VERTIKAL + CEPAT) ---
    # --- OTAK BOT (BACKGROUND / ADB) ---
    # --- OTAK BOT (SIMPLE & CEPAT) ---
    # --- UPDATE OTAK BOT ---
    # --- OTAK BOT (3 STEP SEQUENCE) ---
    # --- UPDATE: LOGIKA FARMING ---
    # --- UPDATE: PILIH NAGA SAAT KAYA ---
    # --- UPDATE: STRATEGI FUNNELING (Queen -> Edrag -> BabyDrag) ---
    # --- UPDATE: SMART SKIP STRATEGY (Lanjut Terus Pantang Mundur) ---
    # --- UPDATE FINAL: CC BARRACK + SKIP LOGIC (ANTI-MACET) ---
    # --- UPDATE FINAL: SMART BATTLE MONITORING (AUTO PULANG KALAU MENANG) ---
    # --- UPDATE FINAL: REQUEST TROOPS PRIORITY + SMART ATTACK ---
        # --- UPDATE FINAL: FIX ALUR PULANG & CEK RESOURCE ---

    def find_and_click_image(self, image_name, threshold=0.8):
        """
        Deteksi gambar, klik, dan RETURN koordinat yang ditemukan
        Return: (cx, cy) jika ketemu, None jika tidak
        """
        if not os.path.exists(image_name):
            self.write_log(f"Gambar '{image_name}' tidak ditemukan.", "error")
            return None
        
        try:
            # 1. Ambil Screenshot
            image_bytes = self.adb_device.screencap()
            screen_img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
            template_img = cv2.imread(image_name)
            
            # 2. Cocokkan Gambar
            result = cv2.matchTemplate(screen_img, template_img, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(result)
            
            if max_val >= threshold:
                # 3. Hitung Tengah & Klik
                h, w = template_img.shape[:2]
                cx = int(max_loc[0] + w / 2)
                cy = int(max_loc[1] + h / 2)
                
                self.adb_device.shell(f"input tap {cx} {cy}")
                self.write_log(f"KLIK GAMBAR {image_name}! Koordinat: ({cx}, {cy}) | Akurasi: {max_val:.2f}", "success")
                return (cx, cy)  # 👈 RETURN KOORDINAT
            
            return None
        
        except Exception as e:
            self.write_log(f"Error Vision: {e}", "error")
            return None

    def bot_background_logic(self):
        try:
            tg_gold = int(self.entry_gold.get())
            tg_elixir = int(self.entry_elixir.get())
        except: 
            tg_gold = 200000; tg_elixir = 200000

        self.write_log(f"Mencari Loot > {tg_gold}...", "system")

        action_lock = threading.Lock()

        has_requested = False

        def monitor_connection():
            while self.is_running:
                try:
                    # Cek gambar Disconnect setiap 2 detik
                    if self.find_and_click_image("disconect.png"):
                        self.write_log("⚠️ KONEKSI PUTUS! Reloading Game...", "error")
                        
                        # Tunggu Loading Game (Misal 10-15 detik)
                        time.sleep(10)
                        
                        self.write_log("Game Reloaded. Bot akan lanjut...", "system")

                    elif self.find_and_click_image("dissconect.png"):
                        self.write_log("⚠️ KONEKSI PUTUS! Reloading Game...", "error")
                        
                        # Tunggu Loading Game (Misal 10-15 detik)
                        time.sleep(10)
                        
                        self.write_log("Game Reloaded. Bot akan lanjut...", "system")
                        
                        # (Opsional) Tutup menu event/iklan jika ada saat login
                        # self.adb_device.shell("input keyevent 4") 
                except:
                    pass
                time.sleep(2) # Cek setiap 2 detik secara terpisah

        threading.Thread(target=monitor_connection, daemon=True).start()
        # --- TIMERS ABILITY (BACKGROUND) ---
        def activate_warden_ability_bg():
            time.sleep(4) 
            if self.is_running:
                # [SISIPKAN BARIS INI]
                with action_lock: 
                    self.write_log("🔥 WARDEN ABILITY!", "success")
                    self.find_and_click_image("warden.png", threshold=0.5)

        def activate_minion_ability_bg():
            time.sleep(17)
            if self.is_running:
                self.write_log("🔥 MINION ABILITY!", "success")
                self.find_and_click_image("minion_prince.png", threshold=0.5)

        def activate_king_ability_bg():
            time.sleep(8)
            if self.is_running:
                self.write_log("🔥 KING ABILITY!", "success")
                self.find_and_click_image("king.png", threshold=0.5)
        # -----------------------------------

        while self.is_running:
            try:
                # Cek Base Lawan
                image_bytes = self.adb_device.screencap()
                screen = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
                tpl_next = cv2.imread("next_button.png")
                
                if tpl_next is not None:
                    res = cv2.matchTemplate(screen, tpl_next, cv2.TM_CCOEFF_NORMED)
                    _, max_val, _, _ = cv2.minMaxLoc(res)

                    if max_val >= 0.7:
                        # --- DI BASE LAWAN ---
                        self.write_log("Menganalisa Resource...", "system")
                        gold_found, elixir_found = self.read_screen_text()
                        self.write_log(f"DIBACA: G={gold_found} | E={elixir_found}", "loot")

                        if gold_found >= tg_gold and elixir_found >= tg_elixir:
                            self.write_log(">>> TARGET TERCAPAI! SERANG! <<<", "success")
                            
                            # ==========================================
                            # BAGIAN DEPLOY PASUKAN (SAMA SEPERTI SEBELUMNYA)
                            # ==========================================
                            # 1. QUEEN
                            coords = self.find_and_click_image("queen.png", threshold=0.5)
                            if coords:
                                self.adb_device.shell("input tap 131 437")
                                time.sleep(0.2)
                                self.adb_device.shell(f"input tap {coords[0]} {coords[1]}")
                                time.sleep(0.2)

                            
                            # 2. EDRAG
                            if self.find_and_click_image("ed.png", threshold=0.5):
                                time.sleep(0.1); self.adb_device.shell("input tap 915 28")
                            
                            # 3. BABY DRAG
                            if self.find_and_click_image("baby_dragon.png", threshold=0.5):
                                time.sleep(0.1); self.adb_device.shell("input tap 702 22")

                            # 4. CC BARRACK
                            if self.find_and_click_image("cc_barrack.png", threshold=0.5):
                                time.sleep(0.2); self.adb_device.shell("input tap 915 28"); time.sleep(0.5)

                            # 5. Event Snow
                            if self.find_and_click_image("icegolem.png", threshold=0.5):
                                time.sleep(0.2)
                                attack_spots = [(268, 338), (356, 269), (471, 189), (598, 90)]
                                for x, y in attack_spots:
                                    for _ in range(1): self.adb_device.shell(f"input tap {x} {y}"); time.sleep(0.05)
                                    time.sleep(0.05)
                            
                            # 5. DRAGONS
                            if self.find_and_click_image("troop_dragon.png", threshold=0.5):
                                time.sleep(0.2)
                                for x, y in attack_spots:
                                    for _ in range(3): self.adb_device.shell(f"input tap {x} {y}"); time.sleep(0.05)
                                    time.sleep(0.05)

                            # 6. BALLOONS
                            if self.find_and_click_image("balloon.png", threshold=0.5):
                                time.sleep(0.2)
                                for x, y in attack_spots:
                                    for _ in range(2): self.adb_device.shell(f"input tap {x} {y}"); time.sleep(0.05)
                                    time.sleep(0.05)

                            # 9. BLIMP
                            if self.find_and_click_image("blimp.png", threshold=0.5):
                                time.sleep(0.2); self.adb_device.shell("input tap 487 169")

                            # 5. Event Snow
                            if self.find_and_click_image("minionice.png", threshold=0.5):
                                time.sleep(0.2)
                                for x, y in attack_spots:
                                    for _ in range(2): self.adb_device.shell(f"input tap {x} {y}"); time.sleep(0.05)
                                    time.sleep(0.05)

                            # 7. WARDEN
                            coords = self.find_and_click_image("warden.png", threshold=0.5)
                            if coords:
                                self.adb_device.shell("input tap 487 169")
                                time.sleep(3)
                                # Klik ulang pakai koordinat yang sudah diketahui
                                self.adb_device.shell(f"input tap {coords[0]} {coords[1]}")
                                time.sleep(0.2)

                            # 8. MINION
                            coords = self.find_and_click_image("minion_prince.png", threshold=0.5)
                            if coords:
                                self.adb_device.shell("input tap 487 169")
                                time.sleep(3)
                                self.adb_device.shell(f"input tap {coords[0]} {coords[1]}")
                                time.sleep(0.2)

                            # 12-14. SPELLS``
                            with action_lock: 
                                if self.find_and_click_image("rage.png", threshold=0.5):
                                    time.sleep(1); self.adb_device.shell("input tap 650 404"); time.sleep(1); self.adb_device.shell("input tap 840 253")
                                if self.find_and_click_image("clone.png", threshold=0.5):
                                    time.sleep(2); 
                                    for _ in range(3): self.adb_device.shell("input tap 773 366"); time.sleep(0.15)
                            if self.find_and_click_image("haste.png", threshold=0.5):
                                    time.sleep(1); self.adb_device.shell("input tap 846 406")
                                    
                            # 10. KING
                            coords = self.find_and_click_image("king.png", threshold=0.5)
                            if coords:
                                self.adb_device.shell("input tap 1174 208")
                                time.sleep(30)
                                self.adb_device.shell(f"input tap {coords[0]} {coords[1]}")
                                time.sleep(0.2)
                            # 11. RC
                            coords = self.find_and_click_image("rc.png", threshold=0.5)
                            if coords:
                                time.sleep(0.2)
                                self.adb_device.shell("input tap 384 623")
                                time.sleep(0.5)
                                self.adb_device.shell(f"input tap {coords[0]} {coords[1]}")

                            

                            # ==========================================
                            # END GAME: 20s MONITOR + 60s WAIT
                            # ==========================================
                            self.write_log("SEMUA TURUN. Cek Return Home (20s)...", "system")
                            
                            is_home = False # Penanda apakah sudah klik tombol pulang
                            
                            # 1. Loop Monitoring Cepat (Cuma 20 detik)
                            for i in range(20):
                                if not self.is_running: break
                                
                                # Kalau tombol Return Home muncul (Menang 100%)
                                if self.find_and_click_image("return_home.png", threshold=0.6):
                                    self.write_log("Menang 100%! Pulang...", "success")
                                    is_home = True
                                    break 
                                time.sleep(1) 

                            # 2. Jika belum selesai dalam 30s -> Tunggu 60s lagi (Total 90s)
                            if not is_home and self.is_running:
                                self.write_log("Belum rata. Menunggu 5 detik lagi...", "system")
                                time.sleep(5) # Diam menunggu sisa waktu
                                
                                self.write_log("Waktu Habis. Paksa Surrender...", "system")
                                
                                # Eksekusi Surrender
                                if self.find_and_click_image("surrender.png", threshold=0.7):
                                    time.sleep(2)
                                    self.find_and_click_image("okay.png", threshold=0.7)
                                    self.write_log("Surrender OK.", "success")
                                    time.sleep(4) # Tunggu hasil
                                    # Klik Return Home setelah surrender
                                    self.find_and_click_image("return_home.png", threshold=0.7)
                                    self.write_log("Klik Return Home.", "success")
                                    is_home = True
                                else:
                                    # Fallback: Siapa tau surrender gak nongol tapi return home ada
                                    self.write_log("Cek Return Home (Fallback)...", "info")
                                    if self.find_and_click_image("return_home.png", threshold=0.7):
                                        self.write_log("Klik Return Home.", "success")
                                        is_home = True
                                    else:
                                        self.write_log("Gagal pulang (Tombol Return Home tidak ketemu).", "error")
                            # ==========================================
                            # 3. LOGIKA UPGRADE WALL (REVISI: Loop dari Builder)
                            # ==========================================
                            if is_home:
                                time.sleep(5)

                                has_requested = False
                                
                                if self.chk_wall_active.get() == 1:
                                    self.write_log("Masuk Mode Upgrade Wall...", "system")
                                    
                                    # LOOPING UTAMA: Cek Resource -> Buka Builder -> Upgrade -> Tutup -> Ulang
                                    while True:
                                        # 1. Cek Saldo Real-time
                                        h_gold, h_elixir = self.read_home_resources()
                                        
                                        try:
                                            lim_g = int(self.entry_wall_gold.get())
                                            lim_e = int(self.entry_wall_elixir.get())
                                        except: lim_g = 1000000; lim_e = 1000000

                                        # Kalau Resource Sudah Habis/Aman -> STOP
                                        if h_gold <= lim_g and h_elixir <= lim_e:
                                            self.write_log("Sisa resource aman. Selesai Upgrade.", "info")
                                            break # Keluar Loop -> Lanjut Attack
                                        
                                        self.write_log(f"Resource Melimpah (G={h_gold} E={h_elixir})...", "success")

                                        # 2. Klik Tombol Tukang (Menu Builder)
                                        if self.find_and_click_image("button_upg_wall.png", threshold=0.7):
                                            time.sleep(2) # Tunggu menu kebuka
                                            
                                            wall_found_flag = False
                                            
                                            # 3. Cari Teks "Wall" (Looping Scroll 4x)
                                            for i in range(5):
                                                self.write_log(f"Mencari Teks 'Wall' ({i+1}/5)...", "vision")
                                                wall_x, wall_y = self.find_text_coordinate("Wall")
                                                
                                                if wall_x is not None:
                                                    wall_found_flag = True
                                                    
                                                    # Klik Teks "Wall"
                                                    self.adb_device.shell(f"input tap {wall_x} {wall_y}")
                                                    time.sleep(1) 
                                                    
                                                    # 4. Eksekusi Upgrade (Sekali Saja)
                                                    if self.find_and_click_image("info_icon.png", threshold=0.7):
                                                        time.sleep(0.5)
                                                        if self.find_and_click_image("upgrade_green.png", threshold=0.7):
                                                            time.sleep(0.5)
                                                            if self.find_and_click_image("confirm_upgrade.png", threshold=0.7):
                                                                self.write_log("-> Wall Upgraded!", "success")
                                                                time.sleep(1)
                                                                # Break loop pencarian -> Kembali ke Loop Resource (Atas)
                                                                break 
                                                            else:
                                                                self.write_log("Gagal Confirm.", "error"); self.adb_device.shell("input keyevent 4"); break
                                                        else:
                                                            self.write_log("Gagal Upgrade.", "error"); self.adb_device.shell("input keyevent 4"); break
                                                    else:
                                                        self.write_log("Gagal Info (i).", "error"); self.adb_device.shell("input keyevent 4"); break
                                                
                                                else:
                                                    # Tidak ketemu -> SCROLL SATU KALI SAJA
                                                    if i < 4: 
                                                        self.write_log("Scroll...", "info")
                                                        self.adb_device.shell("input swipe 816 435 816 135 500")
                                                        time.sleep(2)
                                                    else:
                                                        self.write_log("Wall tidak ketemu (5x).", "error")

                                            # Kalau sampai 4x gak nemu, tutup menu & stop upgrade
                                            if not wall_found_flag:
                                                self.adb_device.shell("input keyevent 4")
                                                break 
                                        else:
                                            self.write_log("Tombol Builder tidak ketemu.", "error")
                                            break
                                else:
                                    self.write_log("Auto Upgrade Wall: OFF", "info")

                            # INFINITY LOOP (ULANG DARI AWAL UNTUK CARI MUSUH)
                            self.write_log("Siklus Selesai. Istirahat 2 detik lalu GAS LAGI!", "system")
                            time.sleep(2) 
                            continue
                        else:
                            self.write_log("Loot Kurang. Next...", "loot")
                            self.find_and_click_image("next_button.png")
                            time.sleep(2) 
                            continue

                # --- NAVIGASI MENU (HOME) ---
                # 1. Request Troops (Free -> Confirm)
                if not has_requested:
                    if self.find_and_click_image("free.png", threshold=0.7):
                        self.write_log("Meminta Pasukan CC...", "info")
                        time.sleep(1)
                        if self.find_and_click_image("confirm.png", threshold=0.7):
                            self.write_log("Request Terkirim!", "success")
                            has_requested = True # <--- TANDAI SUDAH MINTA
                            time.sleep(1)
                
                # 2. Tombol Navigasi Lain
                if self.find_and_click_image("start_battle_button.png"): time.sleep(0.5)
                elif self.find_and_click_image("find_match_button.png"): time.sleep(0.5)
                elif self.find_and_click_image("attack_button.png"): time.sleep(0.5)
                
                time.sleep(1)

            except Exception as e:
                self.write_log(f"Error: {e}", "error")
                self.is_running = False
        
        self.write_log("Bot Selesai.", "system")
        
        self.write_log("Bot berhenti (Siklus Selesai).", "system")
        
        self.write_log("Bot berhenti.", "system")
        self.write_log("Bot process terminated.", "system")
        self.lbl_coc_status.configure(text="Game Status: Idle", text_color="gray")

if __name__ == "__main__":
    app = GameBotGUI()
    app.mainloop()