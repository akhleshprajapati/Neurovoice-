// NeuroVoice - Standalone ECG Heart Rate & Emergency Monitor (Pin A5)
const int ecgPin = A5;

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

void setup() {
  Serial.begin(9600);
}

void loop() {
  unsigned long currentTime = millis();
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