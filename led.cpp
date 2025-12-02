// Use IDE PlatformIO to compile and upload this code to your Arduino board.

const int ledPins[5] = {3, 4, 5, 6, 7};
char inputBuffer[8];   // đủ chứa "12345\n\0"
byte inputIndex = 0;

void setup() {
  for (int i = 0; i < 5; i++) {
    pinMode(ledPins[i], OUTPUT);
    digitalWrite(ledPins[i], LOW);
  }
  Serial.begin(9600);
}

void loop() {
  while (Serial.available()) {
    char c = (char)Serial.read();

    if (c == '\n') {
      inputBuffer[inputIndex] = '\0';      // kết thúc chuỗi
      if (inputIndex > 0) {
        int num = atoi(inputBuffer);       // chuyển chuỗi sang int
        if (num < 0) num = 0;
        if (num > 5) num = 5;

        for (int i = 0; i < 5; i++) {
          digitalWrite(ledPins[i], (i < num) ? HIGH : LOW);
        }
      }
      inputIndex = 0; // reset buffer để đọc lệnh mới
    } else if (c != '\r') {
      if (inputIndex < sizeof(inputBuffer) - 1) {
        inputBuffer[inputIndex++] = c;
      }
    }
  }
}
