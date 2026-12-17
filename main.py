import sys

from PyQt6.QtWidgets import QApplication, QMessageBox
from mysql.connector import Error as MySQLError

from hospital_occupancy.controllers.app_controller import AppController
from hospital_occupancy.database import Database, DatabaseError
from hospital_occupancy.models.demo_data import reset_demo_data
from hospital_occupancy.views.main_window import MainWindow


def main():
    #Initialise MySQL, prépare les données de démo et lance la fenêtre PyQt.
    app = QApplication(sys.argv)
    try:
        database = Database.from_environment()
        database.initialize()
        reset_demo_data(database)
        controller = AppController(database)
        window = MainWindow(controller)
        window.show()
        return app.exec()
    except (DatabaseError, MySQLError, RuntimeError) as exc:
        QMessageBox.critical(None, "Démarrage impossible", str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
