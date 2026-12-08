# NeuroVoice

NeuroVoice is a hands-free communication and heart-rate monitoring prototype built with an **Arduino UNO R4** and **Python**. It helps users who have limited mobility or difficulty speaking communicate basic needs through eye blinks and eye movements, while monitoring heart rate and sending alerts when heart rate crosses defined limits.

> **Disclaimer:** This project is a student prototype built for learning and testing. It is **not** a certified medical device and should not be used for real medical emergencies or clinical care.

## What Is Inside This Repository? (3 Separate Modes)

This repository has **3 separate modes**. Each mode has **one Arduino code file (`.ino`)** and **one Python script (`.py`)** that must be used together as a pair:

### 1. EOG Mode (`EOG.ino` + `EOG.py`) — Eye Gestures Only

* **What it does:** Reads eye blinks and left/right eye movements and speaks short phrases out loud (`Yes`, `I want water.`, `I want food.`, `Please call the nurse.`, `I need to use the washroom.`).
* **When to use it:** Use this pair when only the eye sensors are connected and you want to test eye-gesture menus and voice output on their own.

### 2. ECG Mode (`ecg.ino` + `ecg.py`) — Heart Rate Only

* **What it does:** Reads the heart signal, calculates Beats Per Minute (BPM), prints live BPM in the terminal, and speaks a warning if heart rate goes above **150 BPM** or below **40 BPM**.
* **When to use it:** Use this pair when only the heart sensor is connected and you want to test heartbeat tracking and alerts by itself.

### 3. Final Both Mode (`final_both.ino` + `final_both.py`) — Everything Combined + Dashboard

* **What it does:** Runs vertical EOG, horizontal EOG, and ECG together, and opens a desktop window with live EOG and ECG graphs, BPM and state cards, a manual **EMERGENCY PANIC** button, voice alerts, beep tones, Telegram messages, and a CSV report (`patient_telemetry_report.csv`) saved and sent every 2 minutes when Telegram is enabled.
* **When to use it:** Use this pair when all sensors are connected and you want the full combined system and dashboard.

> **Important:** Always match the pair! Run `EOG.ino` with `EOG.py`, `ecg.ino` with `ecg.py`, or `final_both.ino` with `final_both.py`. Do not mix files from different modes.

## Why Heart Rate (ECG) Was Chosen Over Throat Muscle (EMG)

Earlier versions explored throat muscle signals (**EMG**) for emergency triggers. However, throat muscles move constantly during normal everyday actions like **swallowing, coughing, talking, laughing, and turning the neck**, which creates noise and false triggers.

Switching to an **ECG (heart)** sensor avoids throat-movement noise. Because swallowing or talking does not suddenly spike your heartbeat, tracking BPM provides a separate signal for monitoring heart activity.

## Hardware & Pin Connections

All Arduino sketches communicate over USB serial at **`9600` baud** and read analog inputs on the **Arduino UNO R4**:

| Sensor / Channel | Arduino Pin | Purpose |
| :--- | :--- | :--- |
| **Vertical Eye Sensor (EOG)** | `A3` | Detects eye blinks to sleep/wake and pick menu items |
| **Horizontal Eye Sensor (EOG)** | `A0` | Detects looking left or right for quick requests |
| **Heart Sensor (ECG)** | `A5` | Reads heart signal and calculates BPM |

*(Follow your EOG and ECG sensor modules' wiring guides for power, ground, and electrode placement before connecting output leads to `A3`, `A0`, and `A5`.)*

## Step-by-Step Setup Guide (Assuming You Are Starting From Scratch)

### Step 1: Install Arduino IDE and Python 3

1. Download and install the **Arduino IDE** (`https://www.arduino.cc/en/software`).
2. Download and install **Python 3** (`https://www.python.org/downloads/`).
   * **Windows users:** Check **"Add Python to PATH"** during installation.
3. Download or clone this repository onto your computer and open the folder in **VS Code** (`https://code.visualstudio.com/`).

### Step 2: Install Required Python Libraries

Open a terminal in VS Code (**Terminal > New Terminal**) and run the command for your operating system:

#### Windows (PowerShell or Command Prompt)

```powershell
pip install pyserial pyttsx3 requests matplotlib
```

#### Linux / macOS

```bash
pip3 install pyserial pyttsx3 requests matplotlib
```

### Optional: Check or Install Tkinter (Required for `final_both.py`)

`tkinter` is usually included with Python on Windows and macOS. On some Linux systems (such as Ubuntu/Debian), install it if needed:

```bash
sudo apt update && sudo apt install python3-tk
```

### Step 3: Find Your Arduino Port Name

1. Plug the **Arduino UNO R4** into your computer using a USB data cable.
2. Open the **Arduino IDE**.
3. Go to **Tools > Port** and write down the port name shown for your board.

Examples:

* **Windows:** `COM3`, `COM4`, `COM5`, etc.
* **Linux:** `/dev/ttyACM0` or `/dev/ttyUSB0`, etc.
* **macOS:** `/dev/cu.usbmodem...`

### Step 4: Upload the Matching Arduino Code

Choose one mode based on what you want to run:

* Eye gestures only → `EOG.ino`
* Heart rate only → `ecg.ino`
* Everything combined + dashboard → `final_both.ino`

1. Open the selected `.ino` file in the Arduino IDE.
2. Go to **Tools > Board** and select your Arduino UNO R4 board.
3. Go to **Tools > Port** and select the port from Step 3.
4. Click **Upload** (the right-arrow button) and wait until it says **Done uploading**.
5. Close the Serial Monitor in the Arduino IDE if it is open. If the Serial Monitor stays open, Python will not be able to read from the Arduino.

### Step 5: Configure and Run the Matching Python Script

1. In VS Code, open the matching Python file:

   * `EOG.py` (for `EOG.ino`)
   * `ecg.py` (for `ecg.ino`)
   * `final_both.py` (for `final_both.ino`)

2. Near the top of the file, find `SERIAL_PORT` and change it to match your port from Step 3:

```python
SERIAL_PORT = "COM3"
```

3. **(Optional — only in `final_both.py`):** If you want to test offline without sending Telegram alerts or CSV reports, set:

```python
ENABLE_TELEGRAM = False
```

4. In the VS Code terminal, run the matching Python script:

**For EOG Mode:**

```bash
python EOG.py
```

**For ECG Mode:**

```bash
python ecg.py
```

**For Final Both Mode:**

```bash
python final_both.py
```

On Linux/macOS, you may need to use `python3` instead of `python`.

## How to Use the System

### Eye Gestures (`EOG.py` & `final_both.py`)

The system starts in **Sleep Mode** so normal everyday blinking does not accidentally trigger speech.

* **Wake Up / Go to Sleep:** Blink 3 times within the pattern window (**1200 ms**).

### In `EOG.py` (Eye Gestures Only)

When awake, the system opens the Main Menu:

* **1 Blink:** Speaks "Yes".
* **2 Blinks:** Opens the Needs Menu.

**Needs Menu:**

* **1 Blink:** Speaks "I want water."
* **2 Blinks:** Speaks "I want food."
* **Look Right:** Speaks "Please call the nurse."
* **Look Left:** Speaks "I need to use the washroom."

**Auto-Sleep:**

* If there is no input for **20 seconds**, the system automatically returns to Sleep Mode.

### In `final_both.py` (Full Dashboard Mode)

When awake, the system opens the Main Menu:

* **1 Blink:** Opens the Yes / No Menu.
* **2 Blinks:** Opens the Needs Menu.
* **3 Blinks:** Puts the system back into Sleep Mode.
* **Look Right / Left:** Speaks "Please call the nurse." or "I need to use the washroom."

**Yes / No Menu:**

* **1 Blink:** Speaks "Yes".
* **2 Blinks:** Speaks "No".
* **3 Blinks:** Returns to the Main Menu.

**Needs Menu:**

* **1 Blink:** Speaks "I want water."
* **2 Blinks:** Speaks "I want food."
* **3 Blinks:** Returns to the Main Menu.

### Heart-Rate Alerts (`ecg.py` & `final_both.py`)

**In `ecg.py` (ECG Mode):**

* Prints live BPM in the terminal.
* Speaks a warning if heart rate goes above **150 BPM**.
* Speaks a warning if heart rate goes below **40 BPM**.

**In `final_both.py` (Full Dashboard Mode):**

* Shows live EOG and ECG graphs.
* Displays live BPM and status cards.
* Triggers an audio alarm and voice alert when heart rate goes above **120 BPM** or below **40 BPM**.
* Sends Telegram messages when Telegram is enabled.
* Saves and sends `patient_telemetry_report.csv` every **2 minutes** when Telegram is enabled.
* Provides a manual **EMERGENCY PANIC** button on screen.

## Troubleshooting Common Issues

### 1. SerialException / PermissionError / Port Busy

* Close the Arduino IDE Serial Monitor.
* Close any other program using the serial port.
* Check that `SERIAL_PORT` matches your Arduino port.
* Unplug and reconnect the USB cable.
* Run the Python script again.

### 2. No Voice Output

* Turn up your computer's speaker volume.
* Check that a text-to-speech voice is installed.
* Verify that `pyttsx3` is installed correctly.

### 3. Weak or Noisy EOG/ECG Readings

* Check wire connections on pins `A3`, `A0`, and `A5`.
* Make sure electrodes and sensors have proper contact.
* Check sensor power and ground connections.
* Test the standalone EOG or ECG pair first before running `final_both.py`.

### 4. Dashboard Does Not Open

* Make sure Tkinter is installed.
* Check that all required Python libraries are installed.
* Run `final_both.py` from the VS Code terminal and check the error message.

## Technologies Used

* **Programming Languages:** Python, C++ (Arduino)
* **Microcontroller:** Arduino UNO R4
* **Sensors:** EOG and ECG
* **Serial Communication:** USB Serial (9600 baud)
* **Python Libraries:** PySerial, pyttsx3, Requests, Matplotlib, Tkinter
* **Dashboard:** Python Desktop GUI
* **Reporting:** CSV
* **Notifications:** Telegram (optional)

## Future Improvements

* Improve eye gesture detection accuracy.
* Reduce false gesture detection.
* Improve EOG and ECG signal processing.
* Add more customizable communication phrases.
* Improve dashboard design and usability.
* Explore additional accessibility features.
* Improve data visualization and telemetry reporting.

## Project Purpose

NeuroVoice explores how embedded systems, Python programming, biosignal monitoring, and human-computer interaction can be combined to develop an accessible communication prototype.

The project demonstrates an experimental approach to hands-free communication through eye gestures while integrating heart-rate monitoring and alert functionality.

---

**NeuroVoice — Exploring Accessible Communication Through Eye Gestures and Embedded Systems.**