import sqlite3
import random
from datetime import datetime, timedelta


class LightingDatabase:
    def __init__(self, db_name="lighting.db"):
        self.db_name = db_name
        self.create_tables()

    def get_connection(self):
        return sqlite3.connect(self.db_name)

    def create_tables(self):
        """Создание таблиц базы данных с AUTOINCREMENT и FOREIGN KEY"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Таблица 1: Справочник режимов работы системы
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS work_modes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mode_name TEXT NOT NULL UNIQUE,
                    description TEXT
                )
            """)

            # Таблица 2: Журнал показаний датчиков и состояния освещения
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sensor_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    light_level INTEGER NOT NULL,
                    motion_detected INTEGER NOT NULL,
                    brightness INTEGER NOT NULL,
                    mode_id INTEGER NOT NULL,
                    FOREIGN KEY (mode_id) REFERENCES work_modes (id)
                )
            """)

            # Заполняем справочник режимов
            cursor.execute("""
                INSERT OR IGNORE INTO work_modes (id, mode_name, description)
                VALUES (1, 'Автоматический', 'Управление по фоторезистору и датчику движения')
            """)
            cursor.execute("""
                INSERT OR IGNORE INTO work_modes (id, mode_name, description)
                VALUES (2, 'Ручной', 'Ручная регулировка яркости оператором')
            """)
            conn.commit()

    def fill_random_data(self, count=25):
        """Заполнение таблицы случайными данными с помощью модуля random"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM sensor_logs")
            base_time = datetime.now() - timedelta(minutes=count * 2)

            for i in range(count):
                record_time = (base_time + timedelta(minutes=i * 2)).strftime("%Y-%m-%d %H:%M:%S")
                light_level = random.randint(0, 100)   # Случайная освещённость 0-100%
                motion = random.choice([0, 1])         # Случайное движение (0 или 1)

                if light_level > 60:
                    brightness = 0
                elif motion == 1:
                    brightness = 100
                else:
                    brightness = 20

                cursor.execute("""
                    INSERT INTO sensor_logs (timestamp, light_level, motion_detected, brightness, mode_id)
                    VALUES (?, ?, ?, ?, ?)
                """, (record_time, light_level, motion, brightness, 1))
            conn.commit()

    def get_all_logs(self):
        """Получение всех записей с JOIN и ORDER BY"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT s.id, s.timestamp, s.light_level, s.motion_detected, s.brightness, m.mode_name
                FROM sensor_logs s
                JOIN work_modes m ON s.mode_id = m.id
                ORDER BY s.id ASC
            """)
            return cursor.fetchall()

    def add_new_record(self, light_level, motion, brightness, mode_id):
        """Сохранение ручного изменения в БД"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                INSERT INTO sensor_logs (timestamp, light_level, motion_detected, brightness, mode_id)
                VALUES (?, ?, ?, ?, ?)
            """, (now, light_level, int(motion), brightness, mode_id))
            conn.commit()
