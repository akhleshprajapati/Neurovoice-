// NeuroVoice - Standalone EOG Eye-Gesture Detector (Vertical Blinks + Horizontal Gaze)
const int vEogPin = A3;   // Vertical blinks
const int hEogPin = A0;   // Horizontal eye movement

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

// Horizontal EOG Variables
const int hBaseline = 512;
const int hThreshold = 180;
unsigned long lastHorizontalTime = 0;

void setup() {
  Serial.begin(9600);
}

void loop() {
  unsigned long currentTime = millis();

  // ==========================================
  // PRIORITY 1: VERTICAL EOG (Pin A3)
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
        Serial.println("CMD_NURSE_HELP");
        lastHorizontalTime = currentTime;
      } else if (hVal < (hBaseline - hThreshold)) {
        Serial.println("CMD_WASHROOM");
        lastHorizontalTime = currentTime;
      }
    }
  }

  delay(2);
}