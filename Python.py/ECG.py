"""
NeuroVoice ECG Monitor
BioAmp EXG Pill + Arduino UNO R4
"""

import time
import queue
import threading
import serial
import pyttsx3

SERIAL_PORT = "COM3"  # Update to match your Arduino port
BAUD_RATE = 9600

HIGH_BPM_THRESHOLD = 150
LOW_BPM_THRESHOLD = 40
REARM_MIN_BPM = 45
REARM_MAX_BPM = 145

signal_queue = queue.Queue()
stop_event = threading.Event()


def listen_serial():
    """Read Arduino ECG data in a background thread."""
    try:
        with serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1) as ser:
            time.sleep(2)
            ser.reset_input_buffer()
            print(f"Connected to Arduino on {SERIAL_PORT}")

            while not stop_event.is_set():
                line = ser.readline().decode("utf-8", errors="replace").strip()

                if line.startswith("BPM:"):
                    value = line.split(":", 1)[1].strip()
                    try:
                        bpm = int(value)
                        if 20 <= bpm <= 250:
                            signal_queue.put(("BPM", bpm))
                    except ValueError:
                        pass
                elif line in ["CMD_HIGH_EMERGENCY", "CMD_LOW_EMERGENCY"]:
                    signal_queue.put(("EMERGENCY", line))

    except serial.SerialException as exc:
        signal_queue.put(("ERROR", str(exc)))
    except Exception as exc:
        signal_queue.put(("ERROR", str(exc)))


def speak_text(message):
    """Speak text output."""
    try:
        engine = pyttsx3.init()
        engine.say(message)
        engine.runAndWait()
        engine.stop()
    except Exception as exc:
        print(f"\nVoice output error: {exc}")


def main():
    listener = threading.Thread(target=listen_serial, daemon=True)
    listener.start()

    print("NeuroVoice ECG Monitor started.")
    print("Waiting for heartbeat readings...")

    alert_active = False

    try:
        while True:
            try:
                kind, value = signal_queue.get(timeout=0.2)
            except queue.Empty:
                continue

            if kind == "ERROR":
                print(f"\nSerial error: {value}")
                break

            if kind == "BPM":
                bpm = value
                print(f"Heart rate: {bpm} BPM      ", end="\r")
                if REARM_MIN_BPM <= bpm <= REARM_MAX_BPM:
                    alert_active = False

            elif kind == "EMERGENCY":
                if not alert_active:
                    alert_active = True
                    reason = (
                        "High heart rate emergency"
                        if value == "CMD_HIGH_EMERGENCY"
                        else "Low heart rate emergency"
                    )
                    print(f"\nWARNING: {reason} ({value})")
                    speak_text(f"{reason} detected. Please check the patient.")

    except KeyboardInterrupt:
        print("\nStopping NeuroVoice ECG monitor...")

    finally:
        stop_event.set()


if __name__ == "__main__":
    main()