const int PIN_LIGHT = A0;      
const int PIN_MOTION_POT = A1; 
const int PIN_LED = 9;         


bool isManualMode = false;         
int manualBrightness = 0;         
unsigned long delaySeconds = 15;  
unsigned long lastMotionTime = 0;  
bool timerActive = false;          

void setup() {
  Serial.begin(9600);
  pinMode(PIN_LED, OUTPUT);
}

void loop() {
  
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "MODE:AUTO") {
      isManualMode = false;
    } else if (cmd == "MODE:MANUAL") {
      isManualMode = true;
    } else if (cmd.startsWith("BRIGHT:")) {
      manualBrightness = cmd.substring(7).toInt();
    } else if (cmd.startsWith("DELAY:")) {
      delaySeconds = cmd.substring(6).toInt();
    }
  }

  int rawLight = analogRead(PIN_LIGHT);
  int lightPercent = map(rawLight, 0, 1023, 0, 100);

  int rawPot = analogRead(PIN_MOTION_POT);
  bool motion = (rawPot > 512);

  int currentBrightnessPercent = 0;

  if (isManualMode) {
    currentBrightnessPercent = manualBrightness;
  } else {
    if (lightPercent > 75) {
      currentBrightnessPercent = 0;
      timerActive = false;
    } else {
      if (motion) {
        currentBrightnessPercent = 100;
        lastMotionTime = millis();
        timerActive = true;
      } else {
        
        if (timerActive && (millis() - lastMotionTime < delaySeconds * 1000)) {
          currentBrightnessPercent = 100;
        } else {
          
          timerActive = false;
          currentBrightnessPercent = 20;
        }
      }
    }
  }

  
  int pwmValue = map(currentBrightnessPercent, 0, 100, 0, 255);
  analogWrite(PIN_LED, pwmValue);
  
  Serial.print("DATA:");
  Serial.print(lightPercent);
  Serial.print(",");
  Serial.print(motion ? 1 : 0);
  Serial.print(",");
  Serial.println(currentBrightnessPercent);

  delay(1000);
}
