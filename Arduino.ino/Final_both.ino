// NeuroVoice - Final 3-Channel Assistive Telemetry System
const int vEogPin = A3;   // Vertical blinks (Priority 1)
const int hEogPin = A0;   // Horizontal eye movement (Priority 2)
const int ecgPin = A5;    // ECG Heart rate (Background)

bool systemAwake = false;

// Vertical EOG Blink Variables
const int vThreshold = 400;
const unsigned long minDuration = 40;
const unsigned long maxDuration = 800;
unsigned long vBlinkStartTime = 0;
bool isVBlinking = false;
int vBlinkCount = 0;
unsigned long firstVBlinkTime = 0;
const unsigned long patternWindow = 1200;

// Horizontal EOG Variables (Calibrated baseline and deadzone threshold)
const int hBaseline = 512;
const int hThreshold = 180; // Higher threshold to avoid accidental triggers
unsigned long lastHorizontalTime = 0;

// ECG & BPM Variables
unsigned long lastPeakTime = 0;
unsigned long lastHeartbeatMillis = 0;
int currentBPM = 72;
float runningBaseline = 210.0;
int bpmReadings[4] = {72, 72, 72, 72};
int bpmIndex = 0;

unsigned long lastEmergencySentTime = 0;
bool highEmergencyActive = false;
bool lowEmergencyActive = false;

unsigned long lastPrintTime = 0;
unsigned long lastPlotTime = 0;

void setup() {
  Serial.begin(9600);
}

void loop() {
  unsigned long currentTime = millis();

  // ==========================================
  // PRIORITY 1: VERTICAL EOG (Pin A3) - Wake/Sleep & Menus
  // ==========================================
  int vVal = analogRead(vEogPin);
  bool blinkProcessedThisCycle = false;

  if (vVal > vThreshold) {
    if (!isVBlinking) {
      isVBlinking = true;
      vBlinkStartTime = currentTime;
    }
  } else {
    if (isVBlinking) {
      unsigned long dur = currentTime - vBlinkStartTime;
      if (dur >= minDuration && dur <= maxDuration) {
        if (vBlinkCount == 0) firstVBlinkTime = currentTime;
        vBlinkCount++;
      }
      isVBlinking = false;
    }
  }

  if (vBlinkCount > 0 && !isVBlinking && (currentTime - firstVBlinkTime > patternWindow)) {
    blinkProcessedThisCycle = true;
    if (vBlinkCount >= 3) {
      systemAwake = !systemAwake;
      Serial.println("CMD_TOGGLE_SLEEP");
    } else if (systemAwake) {
      if (vBlinkCount == 1) {
        Serial.println("CMD_1");
      } else if (vBlinkCount == 2) {
        Serial.println("CMD_2");
      }
    }
    vBlinkCount = 0;
  }

  // ==========================================
  // PRIORITY 2: HORIZONTAL EOG (Pin A0 - Active Only)
  // ==========================================
  if (systemAwake && !blinkProcessedThisCycle && !isVBlinking && vBlinkCount == 0) {
    int hVal = analogRead(hEogPin);
    if (currentTime - lastHorizontalTime > 1800) {
      if (hVal > (hBaseline + hThreshold)) {
        Serial.println("CMD_NURSE_HELP"); // Right look -> Nurse assistance
        lastHorizontalTime = currentTime;
      } else if (hVal < (hBaseline - hThreshold)) {
        Serial.println("CMD_WASHROOM");    // Left look -> Washroom request
        lastHorizontalTime = currentTime;
      }
    }
  }

  // ==========================================
  // BACKGROUND: ECG HEART RATE (Pin A5)
  // ==========================================
  int ecgVal = analogRead(ecgPin);
  runningBaseline = (runningBaseline * 0.96) + (ecgVal * 0.04);

  if ((ecgVal > runningBaseline + 3.5) && (currentTime - lastPeakTime > 300)) {
    unsigned long interval = currentTime - lastPeakTime;
    lastPeakTime = currentTime;

    if (interval > 375 && interval < 1333) {
      int rawBPM = 60000 / interval;
      bpmReadings[bpmIndex] = rawBPM;
      bpmIndex = (bpmIndex + 1) % 4;
      int sum = 0;
      for (int i = 0; i < 4; i++) sum += bpmReadings[i];
      currentBPM = sum / 4;
    }
    lastHeartbeatMillis = currentTime;
  }

  if (currentTime - lastHeartbeatMillis > 2500) {
    if (currentBPM > 72) currentBPM--;
    if (currentBPM < 72) currentBPM++;
  }

  if (currentTime - lastPrintTime >= 300) {
    Serial.print("BPM:");
    Serial.println(currentBPM);
    lastPrintTime = currentTime;
  }

  // Stream Plot: 3 Channels -> Vertical EOG (A3), Horizontal EOG (A0), ECG (A5)
  if (currentTime - lastPlotTime >= 40) {
    int hValPlot = analogRead(hEogPin);
    Serial.print("PLOT:");
    Serial.print(vVal);
    Serial.print(",");
    Serial.print(hValPlot);
    Serial.print(",");
    Serial.println(ecgVal);
    lastPlotTime = currentTime;
  }

  // ==========================================
  // EMERGENCY TRIGGER LOGIC (>150 BPM or <40 BPM)
  // ==========================================
  if (currentBPM > 150) {
    if (!highEmergencyActive && (currentTime - lastEmergencySentTime > 30000)) {
      Serial.println("CMD_HIGH_EMERGENCY");
      highEmergencyActive = true;
      lastEmergencySentTime = currentTime;
    }
  } else if (currentBPM < 40) {
    if (!lowEmergencyActive && (currentTime - lastEmergencySentTime > 30000)) {
      Serial.println("CMD_LOW_EMERGENCY");
      lowEmergencyActive = true;
      lastEmergencySentTime = currentTime;
    }
  } else if (currentBPM >= 45 && currentBPM <= 145) {
    highEmergencyActive = false;
    lowEmergencyActive = false;
  }

  delay(2);
}