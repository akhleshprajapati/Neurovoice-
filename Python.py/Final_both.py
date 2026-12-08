import os
import csv
import time
import queue
import threading
import datetime
import serial
import pyttsx3
import requests
import winsound
import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt

SERIAL_PORT = "COM3"
BAUD_RATE = 9600

# ==========================================
# TELEGRAM CONFIGURATION
# ==========================================
TELEGRAM_BOT_TOKEN = "8642920036:AAGpQb4sEV_KU6uAtnzNmoZpbbMLh8K3HX4"
TELEGRAM_CHAT_ID = "5571294937"
ENABLE_TELEGRAM = True

signal_queue = queue.Queue()

# System States
STATE_SLEEP = 0
STATE_MAIN_MENU = 1
STATE_CONFIRM_MENU = 2  # 1: Yes, 2: No
STATE_NEEDS_MENU = 3    # 1: Water, 2: Food

current_state = STATE_SLEEP
emergency_latched = False
current_live_bpm = 0
is_audio_busy = False

# Graph Data Buffers (60 rolling points)
max_points = 60
eog_data = [0] * max_points
ecg_data = [0] * max_points

# Telemetry Log Buffer for CSV
telemetry_records = []
CSV_FILENAME = "patient_telemetry_report.csv"

# ==========================================
# GUI SETUP (INITIALIZED FIRST)
# ==========================================
root = tk.Tk()
root.title("NeuroVoice Medical Telemetry Suite")
root.geometry("1240x780")
root.configure(bg="#0f172a")

BG_COLOR = "#0f172a"
CARD_BG = "#1e293b"
ACCENT_BLUE = "#38bdf8"
TEXT_WHITE = "#f8fafc"
TEXT_MUTED = "#94a3b8"
GREEN_COLOR = "#34d399"
RED_COLOR = "#f87171"
AMBER_COLOR = "#fbbf24"

status_var = tk.StringVar(value="SLEEPING")
bpm_var = tk.StringVar(value="-- BPM")
action_var = tk.StringVar(value="None")

# Left Sidebar (Widened to 460px for enhanced visibility)
sidebar = tk.Frame(root, bg=BG_COLOR, width=460)
sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=20, pady=20)
sidebar.pack_propagate(False)

tk.Label(sidebar, text="🧠 NeuroVoice Suite", font=("Segoe UI", 22, "bold"), fg=TEXT_WHITE, bg=BG_COLOR).pack(anchor="w")
tk.Label(sidebar, text="EOG Eye-Gesture & ECG Patient Monitor", font=("Segoe UI", 12), fg=TEXT_MUTED, bg=BG_COLOR).pack(anchor="w", pady=(0, 14))

# Status Card
status_card = tk.Frame(sidebar, bg=CARD_BG, highlightbackground="#334155", highlightthickness=1)
status_card.pack(fill=tk.X, pady=6, ipady=10, ipadx=16)
tk.Label(status_card, text="SYSTEM STATUS", font=("Segoe UI", 10, "bold"), fg=ACCENT_BLUE, bg=CARD_BG).pack(anchor="w")
status_label = tk.Label(status_card, textvariable=status_var, font=("Segoe UI", 16, "bold"), fg=RED_COLOR, bg=CARD_BG)
status_label.pack(anchor="w", pady=(2, 0))

# Heart Rate Card
bpm_card = tk.Frame(sidebar, bg=CARD_BG, highlightbackground="#334155", highlightthickness=1)
bpm_card.pack(fill=tk.X, pady=6, ipady=10, ipadx=16)
tk.Label(bpm_card, text="REAL-TIME HEART RATE (ECG)", font=("Segoe UI", 10, "bold"), fg=ACCENT_BLUE, bg=CARD_BG).pack(anchor="w")
bpm_label = tk.Label(bpm_card, textvariable=bpm_var, font=("Segoe UI", 20, "bold"), fg=GREEN_COLOR, bg=CARD_BG)
bpm_label.pack(anchor="w", pady=(2, 0))

# Last Action Card
action_card = tk.Frame(sidebar, bg=CARD_BG, highlightbackground="#334155", highlightthickness=1)
action_card.pack(fill=tk.X, pady=6, ipady=10, ipadx=16)
tk.Label(action_card, text="LAST ACTION / INTENT", font=("Segoe UI", 10, "bold"), fg=ACCENT_BLUE, bg=CARD_BG).pack(anchor="w")
action_label = tk.Label(action_card, textvariable=action_var, font=("Segoe UI", 13, "italic"), fg=TEXT_WHITE, bg=CARD_BG)
action_label.pack(anchor="w", pady=(2, 0))

# User Manual Reference Card (Larger, High-Contrast Fonts)
manual_card = tk.Frame(sidebar, bg=CARD_BG, highlightbackground="#334155", highlightthickness=1)
manual_card.pack(fill=tk.X, pady=8, ipady=12, ipadx=16)
tk.Label(manual_card, text="📖 USER MANUAL & BLINK GUIDE", font=("Segoe UI", 12, "bold"), fg=AMBER_COLOR, bg=CARD_BG).pack(anchor="w")
manual_text = (
    "• 3 BLINKS:\n"
    "    - In Main Menu: Toggle Sleep / Wakeup\n"
    "    - Inside Submenu: Back to Main Menu\n\n"
    "• IN MAIN MENU:\n"
    "    - 1 Blink: Enter Yes/No Menu\n"
    "    - 2 Blinks: Enter Needs Menu\n\n"
    "• IN YES/NO MENU:\n"
    "    - 1 Blink: 'Yes' | 2 Blinks: 'No'\n\n"
    "• IN NEEDS MENU:\n"
    "    - 1 Blink: 'Water' | 2 Blinks: 'Food'\n\n"
    "• EMERGENCY LIMITS: BPM > 120 or BPM < 40\n"
    "• TELEGRAM REPORT: CSV dispatched every 2 min."
)
tk.Label(manual_card, text=manual_text, font=("Segoe UI", 10), fg=TEXT_WHITE, bg=CARD_BG, justify=tk.LEFT).pack(anchor="w", pady=(6, 0))


def trigger_audio_feedback(text):
    global is_audio_busy

    def worker():
        global is_audio_busy
        is_audio_busy = True
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 155)
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            print(f"TTS Error: {e}")
        finally:
            is_audio_busy = False

    threading.Thread(target=worker, daemon=True).start()


def execute_emergency_alert(bpm_val, alert_reason):
    global is_audio_busy

    def worker():
        global is_audio_busy
        is_audio_busy = True
        for _ in range(3):
            try:
                winsound.Beep(1800, 250)
                time.sleep(0.08)
            except Exception:
                pass
        try:
            engine = pyttsx3.init()
            engine.say(f"Emergency alert! {alert_reason} detected at {bpm_val} beats per minute.")
            engine.runAndWait()
        except Exception as e:
            print(f"TTS Error: {e}")

        if ENABLE_TELEGRAM:
            try:
                url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                payload = {
                    "chat_id": TELEGRAM_CHAT_ID,
                    "text": f"🚨 [NEUROVOICE CRITICAL EMERGENCY] 🚨\n{alert_reason}!\nPatient Heart Rate: {bpm_val} BPM\nImmediate medical check required.",
                }
                requests.post(url, json=payload, timeout=3)
            except Exception as e:
                print(f"Telegram Alert Error: {e}")
        is_audio_busy = False

    threading.Thread(target=worker, daemon=True).start()


def manual_panic():
    global emergency_latched
    if not is_audio_busy:
        emergency_latched = True
        action_var.set("🚨 MANUAL EMERGENCY TRIGGERED!")
        execute_emergency_alert(current_live_bpm if current_live_bpm > 0 else 130, "Manual Panic Alert")


panic_btn = tk.Button(
    sidebar,
    text="🚨 EMERGENCY PANIC",
    font=("Segoe UI", 12, "bold"),
    fg="#ffffff",
    bg="#dc2626",
    activebackground="#ef4444",
    activeforeground="#ffffff",
    relief=tk.FLAT,
    command=manual_panic,
)
panic_btn.pack(fill=tk.X, pady=12, ipady=10)

# Right Panel (Dual Real-Time Waveforms)
graph_frame = tk.Frame(root, bg=CARD_BG, highlightbackground="#334155", highlightthickness=1)
graph_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=20, pady=20)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6, 6))
fig.patch.set_facecolor("#1e293b")


def setup_axis(ax, title, color):
    ax.set_facecolor("#0f172a")
    ax.set_title(title, fontsize=11, color="#38bdf8", pad=6)
    ax.tick_params(colors="#94a3b8", labelsize=8)
    for spine in ax.spines.values():
        spine.set_edgecolor("#334155")
    (line,) = ax.plot([], [], color=color, linewidth=1.8)
    return line


line_eog = setup_axis(ax1, "EOG Sensor Signal (Pin A0)", "#34d399")
line_ecg = setup_axis(ax2, "ECG Heart Waveform (Pin A1)", "#f43f5e")
fig.tight_layout()

canvas = FigureCanvasTkAgg(fig, master=graph_frame)
canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

# ==========================================
# SERIAL WORKER & EMERGENCY LOGIC
# ==========================================
def listen_serial():
    global current_live_bpm, eog_data, ecg_data, emergency_latched
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"Serial connected on {SERIAL_PORT}")
        while True:
            if ser.in_waiting > 0:
                line = ser.readline().decode("utf-8", errors="ignore").strip()

                if line.startswith("P:"):
                    try:
                        parts = line[2:].split(",")
                        eog_val = int(parts[0])
                        ecg_val = int(parts[1])
                        bpm_val = int(parts[2])

                        current_live_bpm = bpm_val

                        eog_data.pop(0)
                        eog_data.append(eog_val)
                        ecg_data.pop(0)
                        ecg_data.append(ecg_val)

                        if current_live_bpm > 120 or (0 < current_live_bpm < 40):
                            if not emergency_latched and not is_audio_busy:
                                emergency_latched = True
                                reason = (
                                    "Critical Tachycardia (>120 BPM)"
                                    if current_live_bpm > 120
                                    else "Critical Bradycardia (<40 BPM)"
                                )
                                root.after(
                                    0,
                                    lambda r=reason, b=current_live_bpm: action_var.set(
                                        f"🚨 EMERGENCY: {r} ({b} BPM)!"
                                    ),
                                )
                                execute_emergency_alert(current_live_bpm, reason)
                        elif 50 <= current_live_bpm <= 110:
                            if emergency_latched:
                                emergency_latched = False

                    except (ValueError, IndexError):
                        pass

                elif line.startswith("PLOT:"):
                    try:
                        parts = line[5:].split(",")
                        v_val = int(parts[0])
                        ecg_val = int(parts[2])
                        eog_data.pop(0)
                        eog_data.append(v_val)
                        ecg_data.pop(0)
                        ecg_data.append(ecg_val)
                    except (ValueError, IndexError):
                        pass

                elif line.startswith("BPM:"):
                    try:
                        bpm_val = int(line.split(":", 1)[1].strip())
                        current_live_bpm = bpm_val
                    except ValueError:
                        pass

                elif line in ["CMD_1", "CMD_2", "CMD_3"]:
                    signal_queue.put(line)
                elif line == "CMD_TOGGLE_SLEEP":
                    signal_queue.put("CMD_3")

            time.sleep(0.005)
    except Exception as e:
        print(f"Serial worker error: {e}")


threading.Thread(target=listen_serial, daemon=True).start()

# ==========================================
# 2-MINUTE AUTOMATED CSV TELEMETRY REPORT
# ==========================================
def csv_telemetry_reporter():
    """Logs telemetry every second and dispatches a CSV report to Telegram every 2 minutes"""
    while True:
        timestamp_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        status_name = "SLEEPING"
        if current_state == STATE_MAIN_MENU:
            status_name = "MAIN MENU"
        elif current_state == STATE_CONFIRM_MENU:
            status_name = "YES/NO SUBMENU"
        elif current_state == STATE_NEEDS_MENU:
            status_name = "NEEDS SUBMENU"

        telemetry_records.append(
            {
                "Timestamp": timestamp_str,
                "HeartRate_BPM": current_live_bpm,
                "System_State": status_name,
                "Emergency_Latched": emergency_latched,
            }
        )

        if len(telemetry_records) >= 120:
            try:
                with open(CSV_FILENAME, mode="w", newline="") as f:
                    writer = csv.DictWriter(
                        f,
                        fieldnames=[
                            "Timestamp",
                            "HeartRate_BPM",
                            "System_State",
                            "Emergency_Latched",
                        ],
                    )
                    writer.writeheader()
                    writer.writerows(telemetry_records)

                if ENABLE_TELEGRAM:
                    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendDocument"
                    with open(CSV_FILENAME, "rb") as f:
                        files = {"document": (CSV_FILENAME, f, "text/csv")}
                        data = {
                            "chat_id": TELEGRAM_CHAT_ID,
                            "caption": f"📋 Periodic 2-Minute Patient Telemetry Report\nTime: {timestamp_str}\nAvg BPM: {sum(r['HeartRate_BPM'] for r in telemetry_records)//len(telemetry_records)}",
                        }
                        requests.post(url, data=data, files=files, timeout=10)

                telemetry_records.clear()
            except Exception as e:
                print(f"CSV Report Dispatch Error: {e}")

        time.sleep(1)


threading.Thread(target=csv_telemetry_reporter, daemon=True).start()


def update_ui_and_plots():
    if not root.winfo_exists():
        return

    if current_live_bpm > 0:
        bpm_var.set(f"{current_live_bpm} BPM")
        bpm_label.config(
            fg=RED_COLOR if (current_live_bpm > 120 or current_live_bpm < 40) else GREEN_COLOR
        )
    else:
        bpm_var.set("Detecting Pulse...")
        bpm_label.config(fg=AMBER_COLOR)

    if current_state == STATE_SLEEP:
        status_var.set("SLEEPING (Inactive)")
        status_label.config(fg=RED_COLOR)
    elif current_state == STATE_MAIN_MENU:
        status_var.set("MAIN MENU (1=Confirm, 2=Needs)")
        status_label.config(fg=GREEN_COLOR)
    elif current_state == STATE_CONFIRM_MENU:
        status_var.set("YES/NO MENU (1=Yes, 2=No, 3=Back)")
        status_label.config(fg=AMBER_COLOR)
    elif current_state == STATE_NEEDS_MENU:
        status_var.set("NEEDS MENU (1=Water, 2=Food, 3=Back)")
        status_label.config(fg=AMBER_COLOR)

    ax1.set_xlim(0, max_points - 1)
    min_eog, max_eog = min(eog_data), max(eog_data)
    ax1.set_ylim(min_eog - 15, max_eog + 15)
    line_eog.set_data(range(len(eog_data)), eog_data)

    ax2.set_xlim(0, max_points - 1)
    min_ecg, max_ecg = min(ecg_data), max(ecg_data)
    ax2.set_ylim(min_ecg - 15, max_ecg + 15)
    line_ecg.set_data(range(len(ecg_data)), ecg_data)

    canvas.draw()
    root.after(100, update_ui_and_plots)


root.after(100, update_ui_and_plots)

# ==========================================
# EOG STATE MACHINE (Submenus persist until 3 blinks)
# ==========================================
def app_logic_loop():
    global current_state

    if not root.winfo_exists():
        return

    try:
        command = signal_queue.get_nowait()

        if command == "CMD_3":
            if current_state in [STATE_CONFIRM_MENU, STATE_NEEDS_MENU]:
                current_state = STATE_MAIN_MENU
                action_var.set("Returned to Main Menu")
                trigger_audio_feedback("Main menu.")
            elif current_state == STATE_MAIN_MENU:
                current_state = STATE_SLEEP
                action_var.set("System put to Sleep")
                trigger_audio_feedback("System sleeping.")
            elif current_state == STATE_SLEEP:
                current_state = STATE_MAIN_MENU
                action_var.set("System Woken Up -> Main Menu")
                trigger_audio_feedback("System active. Main menu.")

        elif current_state != STATE_SLEEP and not is_audio_busy:
            if current_state == STATE_MAIN_MENU:
                if command == "CMD_1":
                    current_state = STATE_CONFIRM_MENU
                    action_var.set("Entered: Yes/No Submenu")
                    trigger_audio_feedback("Confirm menu. 1 blink for Yes, 2 blinks for No, 3 to go back.")
                elif command == "CMD_2":
                    current_state = STATE_NEEDS_MENU
                    action_var.set("Entered: Needs Submenu")
                    trigger_audio_feedback("Needs menu. 1 blink for Water, 2 blinks for Food, 3 to go back.")

            elif current_state == STATE_CONFIRM_MENU:
                if command == "CMD_1":
                    action_var.set("Selected: YES")
                    trigger_audio_feedback("Yes.")
                elif command == "CMD_2":
                    action_var.set("Selected: NO")
                    trigger_audio_feedback("No.")

            elif current_state == STATE_NEEDS_MENU:
                if command == "CMD_1":
                    action_var.set("Selected: WATER")
                    trigger_audio_feedback("I want water.")
                elif command == "CMD_2":
                    action_var.set("Selected: FOOD")
                    trigger_audio_feedback("I want food.")

    except queue.Empty:
        pass

    root.after(40, app_logic_loop)


root.after(40, app_logic_loop)

print("--- NeuroVoice Fully Integrated Suite Started ---")
try:
    root.mainloop()
except KeyboardInterrupt:
    print("\nNeuroVoice safely stopped.")