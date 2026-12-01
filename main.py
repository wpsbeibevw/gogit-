import sys
import serial
import serial.tools.list_ports
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtUiTools import QUiLoader
from PySide6.QtCore import QFile, QTimer


class StreetLightingApp(QMainWindow):
    def __init__(self):
        super().__init__()

        # 1. Загружаем твой дизайн из файла street_lighting.ui
        ui_file = QFile("street_lighting.ui")
        ui_file.open(QFile.ReadOnly)
        loader = QUiLoader()
        self.ui = loader.load(ui_file)
        ui_file.close()

        # Устанавливаем загруженный интерфейс в главное окно
        self.setCentralWidget(self.ui.centralWidget())
        self.setWindowTitle(self.ui.windowTitle())
        self.setStyleSheet(self.ui.styleSheet())
        self.resize(self.ui.size())

        # Переменные состояния
        self.serial_port = None
        self.is_connected = False
        self.seconds_left = 0  # Счётчик таймера после пропажи движения

        # 2. Заполняем список доступных COM-портов (и добавляем Демо-режим)
        self.update_ports()

        # 3. Привязываем кнопки и переключатели к функциям
        self.ui.btnConnect.clicked.connect(self.toggle_connection)
        self.ui.radioAuto.toggled.connect(self.change_mode)
        self.ui.radioManual.toggled.connect(self.change_mode)

        self.ui.btnOn.clicked.connect(lambda: self.set_manual_brightness(100))
        self.ui.btnOff.clicked.connect(lambda: self.set_manual_brightness(0))
        self.ui.sliderBrightness.valueChanged.connect(self.set_manual_brightness)

        # 4. Таймер для отсчёта времени задержки (срабатывает каждую 1 секунду)
        self.delay_timer = QTimer(self)
        self.delay_timer.timeout.connect(self.process_delay_timer)
        self.delay_timer.start(1000)

        # Начальные значения датчиков для красивого отображения
        self.ui.progressLight.setValue(25)  # На улице сумерки (25%)
        self.ui.progressBrightness.setValue(20)  # Дежурная яркость (20%)

    def update_ports(self):
        """Поиск доступных COM-портов на компьютере"""
        self.ui.comboPort.clear()
        self.ui.comboPort.addItem("ДЕМО-РЕЖИМ (без Arduino)")
        ports = serial.tools.list_ports.comports()
        for port in ports:
            self.ui.comboPort.addItem(port.device)

    def toggle_connection(self):
        """Подключение или отключение от контроллера / демо-режима"""
        if not self.is_connected:
            selected = self.ui.comboPort.currentText()
            if "ДЕМО" in selected:
                self.is_connected = True
                self.ui.btnConnect.setText("Отключить")
                # Имитируем обнаружение движения при старте демо
                self.simulate_motion(True)
            else:
                try:
                    self.serial_port = serial.Serial(selected, 9600, timeout=1)
                    self.is_connected = True
                    self.ui.btnConnect.setText("Отключить")
                except Exception as e:
                    print(f"Ошибка подключения: {e}")
        else:
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.close()
            self.is_connected = False
            self.ui.btnConnect.setText("Подключить")
            self.ui.lblMotion.setText("Движения нет")

    def change_mode(self):
        """Переключение между Автоматическим и Ручным режимом"""
        is_manual = self.ui.radioManual.isChecked()
        # Включаем или отключаем блок ручного управления
        self.ui.groupManual.setEnabled(is_manual)

        if not is_manual:
            # При возврате в авторежим ставим дежурную яркость 20%
            self.ui.progressBrightness.setValue(20)

    def set_manual_brightness(self, value):
        """Установка яркости в ручном режиме"""
        if self.ui.radioManual.isChecked():
            self.ui.sliderBrightness.setValue(value)
            self.ui.progressBrightness.setValue(value)
            # Если подключена Arduino, отправляем команду
            if self.serial_port and self.serial_port.is_open:
                self.serial_port.write(f"BRIGHT:{value}\n".encode())

    def simulate_motion(self, detected):
        """Имитация работы датчика движения и таймера (для проверки без платы)"""
        if detected:
            self.ui.lblMotion.setText("Движение обнаружено!")
            if self.ui.radioAuto.isChecked():
                self.ui.progressBrightness.setValue(100)  # Свет на максимум
            # Через 3 секунды имитируем, что человек прошёл и движение пропало
            QTimer.singleShot(3000, lambda: self.simulate_motion(False))
        else:
            # Движение пропало — запускаем твой таймер задержки (15 сек)
            self.seconds_left = self.ui.spinDelay.value()
            self.ui.lblMotion.setText(f"Нет движения (снижение через {self.seconds_left} с)")

    def process_delay_timer(self):
        """Ежесекундный обратный отсчёт до снижения яркости"""
        if self.is_connected and self.ui.radioAuto.isChecked() and self.seconds_left > 0:
            self.seconds_left -= 1
            if self.seconds_left > 0:
                self.ui.lblMotion.setText(f"Нет движения (снижение через {self.seconds_left} с)")
            else:
                self.ui.lblMotion.setText("Движения нет (дежурный режим)")
                self.ui.progressBrightness.setValue(20)  # Плавно снижаем до 20%


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = StreetLightingApp()
    window.show()
    sys.exit(app.exec())
