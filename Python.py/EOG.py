import time
import queue
import threading
import serial
import pyttsx3

SERIAL_PORT = "COM3"  # Update to match your Arduino port
BAUD_RATE = 9600

signal_queue = queue.Queue()

# System States
STATE_SLEEP = 0
STATE_MAIN_MENU = 1
STATE_NEEDS_MENU = 2

current_state = STATE_SLEEP
last_input_time = time.time()
AUTO_SLEEP_TIMEOUT = 20.0  # 20 seconds inactivity timeout


def listen_serial():
    """Background thread for non-blocking serial communication"""
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"Connected successfully on {SERIAL_PORT}")
        while True:
            if ser.in_waiting > 0:
                line = ser.readline().decode("utf-8", errors="ignore").strip()
                if line in [
                    "CMD_1",
                    "CMD_2",
                    "CMD_TOGGLE_SLEEP",
                    "CMD_NURSE_HELP",
                    "CMD_WASHROOM",
                ]:
                    signal_queue.put(line)
            time.sleep(0.01)
    except Exception as e:
        print(f"Serial error: {e}")


serial_thread = threading.Thread(target=listen_serial, daemon=True)
serial_thread.start()


def speak_text(text):
    """Safely initializes fresh TTS instance to prevent audio locking"""
    try:
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"TTS Error: {e}")


print("--- NeuroVoice EOG System Started ---")
print("System is currently SLEEPING. Give 3 blinks to toggle wake/sleep.")

try:
    while True:
        current_time = time.time()

        if current_state != STATE_SLEEP and (current_time - last_input_time > AUTO_SLEEP_TIMEOUT):
            current_state = STATE_SLEEP
            print("\n[State Auto-Sleep]: Inactivity timeout reached. Going to sleep.")
            speak_text("System sleeping.")

        try:
            command = signal_queue.get(timeout=0.1)
            last_input_time = time.time()

            if command == "CMD_TOGGLE_SLEEP":
                if current_state == STATE_SLEEP:
                    current_state = STATE_MAIN_MENU
                    print("\n[State]: Woken Up -> Main Menu")
                    speak_text("System active.")
                else:
                    current_state = STATE_SLEEP
                    print("\n[State]: Put to Sleep")
                    speak_text("System sleeping.")
                continue

            if current_state == STATE_SLEEP:
                continue

            if command == "CMD_NURSE_HELP":
                print("\n[Action]: Nurse Assistance")
                speak_text("Please call the nurse.")
                continue
            elif command == "CMD_WASHROOM":
                print("\n[Action]: Washroom Request")
                speak_text("I need to use the washroom.")
                continue

            if current_state == STATE_MAIN_MENU:
                if command == "CMD_1":
                    print("\n[Action]: Yes")
                    speak_text("Yes")
                elif command == "CMD_2":
                    current_state = STATE_NEEDS_MENU
                    print("\n[State]: Entered Needs Menu (1=Water, 2=Food)")
                    speak_text("Needs menu. 1 blink for Water, 2 blinks for Food.")

            elif current_state == STATE_NEEDS_MENU:
                if command == "CMD_1":
                    print("\n[Action]: Water")
                    speak_text("I want water.")
                elif command == "CMD_2":
                    print("\n[Action]: Food")
                    speak_text("I want food.")

        except queue.Empty:
            pass

except KeyboardInterrupt:
    print("\nNeuroVoice EOG safely stopped.")