import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QTimer
from database import LightingDatabase
from serial_handler import ArduinoSerialHandler

class StreetLightingApp(QMainWindow):
    def __init__(self):
        super().__init__()

        ui_file = QFile("street_lighting.ui")
        ui_file.open(QFile.ReadOnly)
        loader = QUiLoader()
        self.ui = loader.load(ui_file)
        ui_file.close()

        self.setCentralWidget(self.ui.centralWidget())
        self.setWindowTitle(self.ui.windowTitle())
        self.setStyleSheet(self.ui.styleSheet())
        self.resize(self.ui.size())

        self.db = LightingDatabase("lighting.db")
        self.arduino = ArduinoSerialHandler(baudrate=9600)

        self.update_ports()

        self.ui.btnConnect.clicked.connect(self.toggle_connection)
        self.ui.radioAuto.toggled.connect(self.change_mode)
        self.ui.radioManual.toggled.connect(self.change_mode)
        self.ui.btnOn.clicked.connect(lambda: self.set_manual_brightness(100))
        self.ui.btnOff.clicked.connect(lambda: self.set_manual_brightness(0))
        self.ui.sliderBrightness.valueChanged.connect(self.set_manual_brightness)
        self.ui.spinDelay.valueChanged.connect(self.send_delay_to_arduino)

        self.sensor_timer = QTimer(self)
        self.sensor_timer.timeout.connect(self.read_from_arduino)

    def update_ports(self):
        self.ui.comboPort.clear()
        for port in self.arduino.get_available_ports():
            self.ui.comboPort.addItem(port)

    def toggle_connection(self):
        if not self.arduino.is_connected:
            selected = self.ui.comboPort.currentText()
            try:
                self.arduino.connect(selected)
                self.ui.btnConnect.setText("Отключить")
                QTimer.singleShot(2000, self.sync_arduino_settings)
                self.sensor_timer.start(500)
            except Exception as e:
                self.ui.lblMotion.setText(f"Ошибка порта: {e}")
        else:
            self.sensor_timer.stop()
            self.arduino.disconnect()
            self.ui.btnConnect.setText("Подключить")
            self.ui.lblMotion.setText("Система остановлена")

    def sync_arduino_settings(self):
        self.change_mode()
        self.send_delay_to_arduino(self.ui.spinDelay.value())

    def send_delay_to_arduino(self, value):
        self.arduino.send_command(f"DELAY:{value}")

    def read_from_arduino(self):
        try:
            data = self.arduino.read_sensor_data()
            if data:
                light_level, motion, brightness = data

                self.ui.progressLight.setValue(light_level)
                self.ui.progressBrightness.setValue(brightness)

                if self.ui.radioManual.isChecked():
                    self.ui.lblMotion.setText(f"Ручной режим (яркость {brightness}%)")
                elif light_level > 75:
                    self.ui.lblMotion.setText("Светло (освещение выключено)")
                elif motion == 1:
                    self.ui.lblMotion.setText("Движение обнаружено! (100%)")
                elif brightness == 100:
                    self.ui.lblMotion.setText("Движение пропало (идёт задержка...)")
                else:
                    self.ui.lblMotion.setText("Движения нет (дежурные 20%)")

                mode_id = 2 if self.ui.radioManual.isChecked() else 1
                self.db.add_new_record(light_level, motion, brightness, mode_id)
        except Exception as e:
            print(f"Ошибка чтения COM-порта: {e}")

    def change_mode(self):
        is_manual = self.ui.radioManual.isChecked()
        self.ui.groupManual.setEnabled(is_manual)
        if is_manual:
            self.arduino.send_command("MODE:MANUAL")
            self.arduino.send_command(f"BRIGHT:{self.ui.sliderBrightness.value()}")
        else:
            self.arduino.send_command("MODE:AUTO")

    def set_manual_brightness(self, value):
        if self.ui.radioManual.isChecked():
            self.ui.sliderBrightness.setValue(value)
            self.ui.progressBrightness.setValue(value)
            self.arduino.send_command(f"BRIGHT:{value}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = StreetLightingApp()
    window.show()
    sys.exit(app.exec())
