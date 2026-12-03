import sys
import serial
import serial.tools.list_ports
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QTimer
from database import LightingDatabase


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

        # Создаём БД и заполняем её случайными числами через random
        self.db = LightingDatabase("lighting.db")
        self.db.fill_random_data(25)
        self.db_records = self.db.get_all_logs()
        self.current_index = 0

        self.serial_port = None
        self.is_connected = False
        self.seconds_left = 0

        self.update_ports()

        self.ui.btnConnect.clicked.connect(self.toggle_connection)
        self.ui.radioAuto.toggled.connect(self.change_mode)
        self.ui.radioManual.toggled.connect(self.change_mode)
        self.ui.btnOn.clicked.connect(lambda: self.set_manual_brightness(100))
        self.ui.btnOff.clicked.connect(lambda: self.set_manual_brightness(0))
        self.ui.sliderBrightness.valueChanged.connect(self.set_manual_brightness)

        # Таймер чтения случайных данных из БД каждые 3 секунды
        self.sensor_timer = QTimer(self)
        self.sensor_timer.timeout.connect(self.read_next_db_record)

        # Таймер обратного отсчёта (15 секунд после пропажи движения)
        self.delay_timer = QTimer(self)
        self.delay_timer.timeout.connect(self.process_delay_timer)
        self.delay_timer.start(1000)

    def update_ports(self):
        self.ui.comboPort.clear()
        self.ui.comboPort.addItem("База данных SQLite (Случайные данные)")
        for port in serial.tools.list_ports.comports():
            self.ui.comboPort.addItem(port.device)

    def toggle_connection(self):
        if not self.is_connected:
            selected = self.ui.comboPort.currentText()
            if "База данных" in selected:
                self.db.fill_random_data(25)
                self.db_records = self.db.get_all_logs()
                self.current_index = 0
                self.is_connected = True
                self.ui.btnConnect.setText("Отключить")
                print("Загружены случайные записи из БД:", len(self.db_records))
                self.read_next_db_record()
                self.sensor_timer.start(3000)
            else:
                try:
                    self.serial_port = serial.Serial(selected, 9600, timeout=1)
                    self.is_connected = True
                    self.ui.btnConnect.setText("Отключить")
                except Exception as e:
                    print(f"Ошибка подключения: {e}")
        else:
            self.sensor_timer.stop()
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()
            self.is_connected = False
            self.ui.btnConnect.setText("Подключить")
            self.ui.lblMotion.setText("Система остановлена")

    def read_next_db_record(self):
        if not self.db_records:
            return
        if self.current_index >= len(self.db_records):
            self.current_index = 0

        rec_id, timestamp, light_level, motion, _, mode_name = self.db_records[self.current_index]
        self.current_index += 1
        print(f"[БД #{rec_id} | {timestamp}] Свет: {light_level}%, Движение: {motion}")

        self.ui.progressLight.setValue(light_level)

        if self.ui.radioManual.isChecked():
            return

        if light_level > 60:
            self.seconds_left = 0
            self.ui.lblMotion.setText("Светло (датчик движения не активен)")
            self.ui.progressBrightness.setValue(0)
        else:
            if motion == 1:
                self.seconds_left = 0
                self.ui.lblMotion.setText("Движение обнаружено!")
                self.ui.progressBrightness.setValue(100)
            else:
                if self.ui.progressBrightness.value() == 100 and self.seconds_left == 0:
                    self.seconds_left = self.ui.spinDelay.value()
                elif self.seconds_left == 0:
                    self.ui.lblMotion.setText("Движения нет (дежурный режим)")
                    self.ui.progressBrightness.setValue(20)

    def process_delay_timer(self):
        if self.is_connected and self.ui.radioAuto.isChecked() and self.seconds_left > 0:
            self.seconds_left -= 1
            if self.seconds_left > 0:
                self.ui.lblMotion.setText(f"Нет движения (снижение через {self.seconds_left} с)")
            else:
                self.ui.lblMotion.setText("Движения нет (дежурный режим)")
                self.ui.progressBrightness.setValue(20)

    def change_mode(self):
        is_manual = self.ui.radioManual.isChecked()
        self.ui.groupManual.setEnabled(is_manual)
        if not is_manual:
            self.seconds_left = 0

    def set_manual_brightness(self, value):
        if self.ui.radioManual.isChecked():
            self.ui.sliderBrightness.setValue(value)
            self.ui.progressBrightness.setValue(value)
            self.db.add_new_record(self.ui.progressLight.value(), 0, value, mode_id=2)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = StreetLightingApp()
    window.show()
    sys.exit(app.exec())
