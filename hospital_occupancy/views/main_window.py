from datetime import datetime

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDateTimeEdit,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QDoubleSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class ChartCanvas(FigureCanvasQTAgg):
    #Widget Qt qui affiche une figure Matplotlib intégrée à l'application.

    def __init__(self):
        #Initialise une figure vide prête à recevoir des graphiques.
        self.figure = Figure(figsize=(7, 3.2), tight_layout=True)
        super().__init__(self.figure)


class MainWindow(QMainWindow):
    #Fenêtre principale et vues PyQt de gestion hospitalière.

    def __init__(self, controller):
        #Construit les onglets et charge les données initiales via le contrôleur.
        super().__init__()
        self.controller = controller
        self.setWindowTitle("Gestion et simulation de l'occupation des lits")
        self.resize(1250, 820)
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        self._build_dashboard()
        self._build_services()
        self._build_beds()
        self._build_stays()
        self._build_simulation()
        self.refresh()

    def _table(self, headers):
        """Crée un tableau non éditable avec les colonnes indiquées."""
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.horizontalHeader().setStretchLastSection(True)
        return table

    @staticmethod
    def _fill_table(table, rows, keys):
        #Affiche les valeurs des lignes dans un tableau Qt existant.
        table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column, key in enumerate(keys):
                value = row.get(key, "")
                if value is None:
                    value = "—"
                elif isinstance(value, datetime):
                    value = value.strftime("%Y-%m-%d %H:%M")
                elif isinstance(value, float):
                    value = f"{value:.2f}"
                item = QTableWidgetItem(str(value))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                table.setItem(row_index, column, item)

    def _build_dashboard(self):
        #Construit l'onglet des indicateurs, alertes et graphiques.
        page = QWidget()
        layout = QVBoxLayout(page)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        filters = QHBoxLayout()
        self.dashboard_days = QSpinBox()
        self.dashboard_days.setRange(1, 365)
        self.dashboard_days.setValue(7)
        self.dashboard_service = QComboBox()
        self.dashboard_service.addItem("Tous les services", None)
        filters.addWidget(QLabel("Période (jours)"))
        filters.addWidget(self.dashboard_days)
        filters.addWidget(QLabel("Service"))
        filters.addWidget(self.dashboard_service)
        reset_demo = QPushButton("Réinitialiser la démo")
        reset_demo.clicked.connect(self._reset_demo)
        filters.addWidget(reset_demo)
        refresh_button = QPushButton("Actualiser")
        refresh_button.clicked.connect(self.refresh)
        filters.addWidget(refresh_button)
        layout.addLayout(filters)
        self.occupancy_chart = ChartCanvas()
        self.trend_chart = ChartCanvas()
        charts = QHBoxLayout()
        charts.addWidget(self.occupancy_chart)
        charts.addWidget(self.trend_chart)
        layout.addLayout(charts)
        self.dashboard_table = self._table(
            ["Service", "Total lits", "Occupés", "Disponibles", "Indisponibles", "Occupation"]
        )
        layout.addWidget(self.dashboard_table)
        layout.addWidget(QLabel("Périodes au-dessus du seuil d'alerte"))
        self.threshold_table = self._table(["Date", "Service", "Occupation (%)"])
        layout.addWidget(self.threshold_table)
        self.alert_table = self._table(["Heure", "Service", "Type", "Description", "Règle"])
        layout.addWidget(QLabel("Alertes actives"))
        layout.addWidget(self.alert_table)
        self.tabs.addTab(page, "Tableau de bord")

    def _build_services(self):
        #Construit le formulaire et le tableau de gestion des services.
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()
        self.service_name = QLineEdit()
        self.service_category = QLineEdit()
        self.service_description = QLineEdit()
        self.service_threshold = QDoubleSpinBox()
        self.service_threshold.setRange(1, 100)
        self.service_threshold.setValue(80)
        self.outage_threshold = QSpinBox()
        self.outage_threshold.setRange(0, 1000)
        self.outage_threshold.setValue(2)
        form.addRow("Nom", self.service_name)
        form.addRow("Catégorie", self.service_category)
        form.addRow("Description", self.service_description)
        form.addRow("Seuil occupation (%)", self.service_threshold)
        form.addRow("Seuil lits indisponibles", self.outage_threshold)
        layout.addLayout(form)
        add = QPushButton("Créer le service")
        add.clicked.connect(self._add_service)
        layout.addWidget(add)
        self.service_table = self._table(["ID", "Nom", "Catégorie", "Seuil %", "Actif"])
        self.service_table.itemSelectionChanged.connect(self._select_service)
        layout.addWidget(self.service_table)
        service_actions = QHBoxLayout()
        update = QPushButton("Modifier le service sélectionné")
        update.clicked.connect(self._update_service)
        deactivate = QPushButton("Désactiver le service sélectionné")
        deactivate.clicked.connect(self._deactivate_service)
        reactivate = QPushButton("Réactiver le service sélectionné")
        reactivate.clicked.connect(self._reactivate_service)
        service_actions.addWidget(update)
        service_actions.addWidget(deactivate)
        service_actions.addWidget(reactivate)
        layout.addLayout(service_actions)
        self.tabs.addTab(page, "Services")

    def _build_beds(self):
        #Construit les filtres, formulaire et actions de gestion des lits
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()
        self.bed_code = QLineEdit()
        self.bed_service = QComboBox()
        self.bed_description = QLineEdit()
        self.bed_search = QLineEdit()
        self.bed_search.setPlaceholderText("Filtrer par code")
        self.bed_state_filter = QComboBox()
        self.bed_state_filter.addItems(["Tous", "Disponible", "Occupé", "Indisponible"])
        self.outage_reason = QLineEdit()
        self.outage_reason.setPlaceholderText("Motif d'indisponibilité")
        outage_default = datetime.now().replace(microsecond=0)
        self.outage_start = QDateTimeEdit()
        self.outage_start.setDateTime(outage_default)
        self.outage_start.setCalendarPopup(True)
        self.outage_end = QDateTimeEdit()
        self.outage_end.setDateTime(outage_default)
        self.outage_end.setCalendarPopup(True)
        form.addRow("Code du lit", self.bed_code)
        form.addRow("Service", self.bed_service)
        form.addRow("Description", self.bed_description)
        form.addRow("Recherche", self.bed_search)
        form.addRow("État", self.bed_state_filter)
        form.addRow("Motif indisponibilité", self.outage_reason)
        form.addRow("Début indisponibilité", self.outage_start)
        form.addRow("Fin (égale au début = sans date de fin)", self.outage_end)
        layout.addLayout(form)
        add = QPushButton("Ajouter le lit")
        add.clicked.connect(self._add_bed)
        layout.addWidget(add)
        self.bed_service.currentIndexChanged.connect(self._refresh_beds)
        self.bed_state_filter.currentIndexChanged.connect(self._refresh_beds)
        self.bed_search.textChanged.connect(self._refresh_beds)
        self.bed_table = self._table(
            ["ID", "Code", "Service", "État", "Motif indisponibilité"]
        )
        self.bed_table.itemSelectionChanged.connect(self._select_bed)
        layout.addWidget(self.bed_table)
        edit = QPushButton("Enregistrer les modifications du lit sélectionné")
        edit.clicked.connect(self._update_bed)
        layout.addWidget(edit)
        outage_actions = QHBoxLayout()
        unavailable = QPushButton("Rendre le lit sélectionné indisponible")
        unavailable.clicked.connect(self._set_unavailable)
        available = QPushButton("Réouvrir le lit sélectionné")
        available.clicked.connect(self._reopen_bed)
        history = QPushButton("Historique des mouvements du lit")
        history.clicked.connect(self._show_history)
        outage_actions.addWidget(unavailable)
        outage_actions.addWidget(available)
        outage_actions.addWidget(history)
        layout.addLayout(outage_actions)
        self.tabs.addTab(page, "Lits")

    def _build_stays(self):
        #Construit les contrôles d'admission, sortie et transfert.
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()
        self.patient_code = QLineEdit()
        self.patient_combo = QComboBox()
        self.stay_service = QComboBox()
        self.stay_bed = QComboBox()
        self.stay_id = QLineEdit()
        self.transfer_bed = QComboBox()
        form.addRow("Code patient fictif", self.patient_code)
        form.addRow("Patient (admission)", self.patient_combo)
        form.addRow("Service d'admission", self.stay_service)
        form.addRow("Lit disponible", self.stay_bed)
        form.addRow("ID séjour actif", self.stay_id)
        form.addRow("Lit de destination", self.transfer_bed)
        layout.addLayout(form)
        self.stay_service.currentIndexChanged.connect(self._refresh_admission_beds)
        buttons = QHBoxLayout()
        for text, callback in (
            ("Créer le patient", self._add_patient),
            ("Enregistrer admission", self._admit),
            ("Enregistrer sortie", self._discharge),
            ("Transférer", self._transfer),
        ):
            button = QPushButton(text)
            button.clicked.connect(callback)
            buttons.addWidget(button)
        layout.addLayout(buttons)
        self.stay_table = self._table(
            ["ID séjour", "Patient", "Service", "Lit", "Admission", "Sortie", "Statut"]
        )
        self.stay_table.itemSelectionChanged.connect(self._select_stay)
        layout.addWidget(self.stay_table)
        self.tabs.addTab(page, "Séjours")

    def _build_simulation(self):
        #Construit l'onglet des simulations de capacité et de demande."""
        page = QWidget()
        layout = QVBoxLayout(page)
        form = QFormLayout()
        self.sim_service = QComboBox()
        self.sim_type = QComboBox()
        self.sim_type.addItems([
            "Admissions supplémentaires", "Indisponibilité de lits", "Réouverture de lits"
        ])
        self.sim_amount = QSpinBox()
        self.sim_amount.setRange(0, 10000)
        self.sim_amount.setValue(1)
        self.sim_days = QSpinBox()
        self.sim_days.setRange(1, 365)
        self.sim_days.setValue(7)
        form.addRow("Service", self.sim_service)
        form.addRow("Scénario", self.sim_type)
        form.addRow("Nombre d'admissions/lits", self.sim_amount)
        form.addRow("Période (jours)", self.sim_days)
        layout.addLayout(form)
        run = QPushButton("Lancer la simulation (sans modifier les données réelles)")
        run.clicked.connect(self._simulate)
        layout.addWidget(run)
        self.simulation_result = QTextEdit()
        self.simulation_result.setReadOnly(True)
        layout.addWidget(self.simulation_result)
        self.tabs.addTab(page, "Simulation")

    def refresh(self):
        #Recharge les données depuis le contrôleur et rafraîchit chaque onglet.
        self.services = self.controller.services()
        active = [service for service in self.services if service["actif"]]
        self.service_ids = {service["nom"]: service["id_service"] for service in self.services}
        for combo in (self.bed_service, self.sim_service):
            old = combo.currentText()
            combo.clear()
            combo.addItem("Tous" if combo is self.bed_service else "Choisir un service", None)
            for service in active:
                combo.addItem(service["nom"], service["id_service"])
            index = combo.findText(old)
            if index >= 0:
                combo.setCurrentIndex(index)
        old_dashboard_service = self.dashboard_service.currentText()
        self.dashboard_service.clear()
        self.dashboard_service.addItem("Tous les services", None)
        for service in active:
            self.dashboard_service.addItem(service["nom"], service["id_service"])
        dashboard_index = self.dashboard_service.findText(old_dashboard_service)
        if dashboard_index >= 0:
            self.dashboard_service.setCurrentIndex(dashboard_index)
        patients = self.controller.patients()
        self.patient_combo.clear()
        for patient in patients:
            self.patient_combo.addItem(patient["code_patient"], patient["id_patient"])
        old_stay_service = self.stay_service.currentText()
        self.stay_service.clear()
        self.stay_service.addItem("Choisir un service", None)
        for service in active:
            self.stay_service.addItem(service["nom"], service["id_service"])
        stay_service_index = self.stay_service.findText(old_stay_service)
        if stay_service_index > 0:
            self.stay_service.setCurrentIndex(stay_service_index)
        self._refresh_admission_beds()
        self.transfer_bed.clear()
        available = self.controller.beds(state="Disponible")
        for bed in available:
            self.transfer_bed.addItem(f"{bed['code_lit']} — {bed['service']}", bed["id_lit"])
        self._refresh_services()
        self._refresh_beds()
        self._refresh_stays()
        self._refresh_dashboard()

    def _refresh_services(self):
        """Rafraîchit le tableau des services."""
        self._fill_table(
            self.service_table, self.services,
            ["id_service", "nom", "categorie", "seuil_occupation", "actif"],
        )

    def _refresh_beds(self, *_):
        #Recharge la liste des lits selon les filtres de l'interface
        if not hasattr(self, "bed_table"):
            return
        service_id = self.bed_service.currentData()
        state = self.bed_state_filter.currentText()
        if state == "Tous":
            state = None
        rows = self.controller.beds(service_id, state, self.bed_search.text().strip() or None)
        self._fill_table(
            self.bed_table, rows,
            ["id_lit", "code_lit", "service", "etat", "motif_indisponibilite"],
        )

    def _refresh_admission_beds(self, *_):
        """Propose uniquement les lits disponibles du service sélectionné."""
        if not hasattr(self, "stay_bed"):
            return
        self.stay_bed.clear()
        service_id = self.stay_service.currentData()
        if not service_id:
            return
        for bed in self.controller.beds(service_id=service_id, state="Disponible"):
            self.stay_bed.addItem(
                f"{bed['code_lit']} — {bed['service']}", bed["id_lit"]
            )

    def _refresh_stays(self):
        #Rafraîchit le tableau des séjours."""
        self._fill_table(
            self.stay_table, self.controller.stays(),
            ["id_sejour", "code_patient", "service", "code_lit", "date_admission", "date_sortie", "statut"],
        )

    def _select_stay(self):
        #Place l'identifiant du séjour sélectionné dans le formulaire d'action."""
        row = self.stay_table.currentRow()
        if row >= 0:
            self.stay_id.setText(self.stay_table.item(row, 0).text())

    def _refresh_dashboard(self):
        """Met à jour les indicateurs, graphiques et alertes actives."""
        self.controller.alerts()
        data = self.controller.dashboard(
            self.dashboard_days.value(), self.dashboard_service.currentData()
        )
        totals = data["totals"]
        average = data["average_stay_days"]
        self.summary.setText(
            f"Total lits : {totals['total']}    Occupés : {totals['occupied']}    "
            f"Disponibles : {totals['available']}    Indisponibles : {totals['unavailable']}    "
            f"Admissions sur {self.dashboard_days.value()} jours : {data['admissions']}    "
            f"Sorties : {data['sorties']}    "
            f"Transferts : {data['transfers']}    Indisponibilité : {data['outage_hours']} h    "
            f"Occupation période : {data['period_occupancy'] if data['period_occupancy'] is not None else 'Non calculable'} %    "
            f"Durée moyenne : {average if average is not None else 'Non calculable'} jours    "
            f"Service le plus occupé : {data['top_service']['nom'] if data['top_service'] else 'Non calculable'}    "
            f"Points au-dessus du seuil : {len(data['threshold_periods'])}"
        )
        self._fill_table(
            self.dashboard_table, data["services"],
            ["nom", "total_lits", "occupes", "disponibles", "indisponibles", "taux"],
        )
        self._plot_occupancy(data["services"])
        self._plot_trend(data["series"])
        self._fill_table(
            self.threshold_table, data["threshold_periods"], ["date", "service", "taux"]
        )
        self._fill_table(
            self.alert_table, data["alerts"],
            ["date_alerte", "service", "type_alerte", "description", "regle"],
        )

    def _select_service(self):
    #Charge les champs du service sélectionné pour modification."""
        row = self.service_table.currentRow()
        if row < 0:
            return
        service_id = int(self.service_table.item(row, 0).text())
        service = next(
            (item for item in self.services if item["id_service"] == service_id), None
        )
        if not service:
            return
        self.selected_service_id = service_id
        self.service_name.setText(service["nom"])
        self.service_category.setText(service["categorie"])
        self.service_description.setText(service.get("description") or "")
        self.service_threshold.setValue(float(service["seuil_occupation"]))
        self.outage_threshold.setValue(int(service["seuil_indisponibilite"]))

    def _update_service(self):
        #Envoie les modifications du service sélectionné au contrôleur."""
        service_id = getattr(self, "selected_service_id", None)
        if not service_id:
            QMessageBox.information(self, "Sélection", "Sélectionnez un service.")
            return
        self._run_action(lambda: self.controller.update_service(
            service_id, self.service_name.text(), self.service_category.text(),
            self.service_threshold.value(), self.service_description.text(),
            self.outage_threshold.value(),
        ))

    def _deactivate_service(self):
        #Désactive le service sélectionné en conservant son historique."""
        service_id = getattr(self, "selected_service_id", None)
        if not service_id:
            QMessageBox.information(self, "Sélection", "Sélectionnez un service.")
            return
        self._run_action(lambda: self.controller.set_service_active(service_id, False))

    def _reactivate_service(self):
    #Réactive le service sélectionné."""
        service_id = getattr(self, "selected_service_id", None)
        if not service_id:
            QMessageBox.information(self, "Sélection", "Sélectionnez un service.")
            return
        self._run_action(lambda: self.controller.set_service_active(service_id, True))

    def _plot_occupancy(self, services):
        #Dessine un graphique comparant le taux instantané des services."""
        self.occupancy_chart.figure.clear()
        axis = self.occupancy_chart.figure.subplots()
        names = [row["nom"] for row in services]
        values = [row["taux"] or 0 for row in services]
        axis.bar(names, values, color="#007bc2")
        axis.set_ylim(0, 100)
        axis.set_ylabel("Occupation (%)")
        axis.set_title("Comparaison de l'occupation par service")
        axis.tick_params(axis="x", labelrotation=15)
        self.occupancy_chart.draw()

    def _plot_trend(self, series):
        #Dessine l'évolution quotidienne des taux d'occupation."""
        self.trend_chart.figure.clear()
        axis = self.trend_chart.figure.subplots()
        by_service = {}
        for row in series:
            by_service.setdefault(row["service"], ([], []))
            dates, values = by_service[row["service"]]
            dates.append(row["date"])
            values.append(row["taux"])
        for service, (dates, values) in by_service.items():
            axis.plot(dates, values, marker="o", label=service)
        axis.set_ylim(0, 100)
        axis.set_ylabel("Occupation (%)")
        axis.set_title("Évolution sur la période")
        if by_service:
            axis.legend(fontsize="small")
        self.trend_chart.figure.autofmt_xdate()
        self.trend_chart.draw()

    def _run_action(self, action):
        #Exécute une action métier, affiche les erreurs puis actualise l'interface."""
        try:
            action()
            self.refresh()
        except Exception as exc:
            QMessageBox.warning(self, "Opération impossible", str(exc))

    def _add_service(self):
        #Valide et transmet le formulaire de création de service."""
        self._run_action(lambda: self.controller.add_service(
            self.service_name.text(), self.service_category.text(),
            self.service_threshold.value(), self.service_description.text(),
            self.outage_threshold.value(),
        ))

    def _add_bed(self):
        #Valide et transmet le formulaire de création de lit."""
        service_id = self.bed_service.currentData()
        if not service_id:
            QMessageBox.warning(self, "Service requis", "Sélectionnez un service actif.")
            return
        self._run_action(lambda: self.controller.add_bed(
            self.bed_code.text(), service_id, self.bed_description.text()
        ))

    def _select_bed(self):
        #Charge les informations du lit sélectionné dans le formulaire."""
        row = self.bed_table.currentRow()
        if row < 0:
            return
        bed_id = int(self.bed_table.item(row, 0).text())
        bed = next((item for item in self.controller.beds() if item["id_lit"] == bed_id), None)
        if not bed:
            return
        self.selected_bed_id = bed_id
        self.bed_code.setText(bed["code_lit"])
        self.bed_description.setText(bed.get("description") or "")
        index = self.bed_service.findData(bed["id_service"])
        if index >= 0:
            self.bed_service.setCurrentIndex(index)

    def _update_bed(self):
        #Enregistre les modifications du lit sélectionné."""
        bed_id = getattr(self, "selected_bed_id", None)
        if not bed_id:
            QMessageBox.information(self, "Sélection", "Sélectionnez d'abord un lit.")
            return
        self._run_action(lambda: self.controller.update_bed(
            bed_id, self.bed_code.text(), self.bed_service.currentData(),
            self.bed_description.text(),
        ))

    def _set_unavailable(self):
        #Crée une période d'indisponibilité pour le lit sélectionné."""
        bed_id = getattr(self, "selected_bed_id", None)
        if not bed_id:
            QMessageBox.information(self, "Sélection", "Sélectionnez d'abord un lit.")
            return
        start = self.outage_start.dateTime().toPyDateTime()
        end = self.outage_end.dateTime().toPyDateTime()
        if end == start:
            end = None
        self._run_action(lambda: self.controller.set_bed_unavailable(
            bed_id, start, end, self.outage_reason.text()
        ))

    def _reopen_bed(self):
        #Met fin à l'indisponibilité du lit sélectionné."""
        bed_id = getattr(self, "selected_bed_id", None)
        if not bed_id:
            QMessageBox.information(self, "Sélection", "Sélectionnez d'abord un lit.")
            return
        self._run_action(lambda: self.controller.reopen_bed(bed_id))

    def _show_history(self):
        #Affiche l'historique des mouvements du lit choisi."""
        bed_id = getattr(self, "selected_bed_id", None)
        rows = self.controller.movement_history(bed_id)
        lines = [
            f"{row['date_debut']} – {row['date_fin'] or 'en cours'} | "
            f"{row['type_mouvement']} | {row['code_patient']} | "
            f"{row['service']} | {row['code_lit']}"
            for row in rows
        ]
        QMessageBox.information(
            self, "Historique des mouvements", "\n".join(lines) or "Aucun mouvement."
        )

    def _add_patient(self):
        #Crée une fiche de patient fictif à partir du code saisi."""
        self._run_action(lambda: self.controller.add_patient(self.patient_code.text()))

    def _admit(self):
        #Demande au contrôleur l'admission du patient dans le lit choisi."""
        patient_id = self.patient_combo.currentData()
        bed_id = self.stay_bed.currentData()
        if not patient_id or not bed_id:
            QMessageBox.warning(self, "Données manquantes", "Sélectionnez un patient et un lit disponible.")
            return
        self._run_action(lambda: self.controller.admit(patient_id, bed_id))

    def _discharge(self):
        #Clôture le séjour sélectionné dans le tableau ou saisi par identifiant."""
        self._run_action(lambda: self.controller.discharge(int(self.stay_id.text())))

    def _transfer(self):
        #ransfère le séjour vers le lit de destination sélectionné.
        destination = self.transfer_bed.currentData()
        if not destination:
            QMessageBox.warning(self, "Destination requise", "Aucun lit de destination disponible.")
            return
        self._run_action(lambda: self.controller.transfer(int(self.stay_id.text()), destination))

    def _simulate(self):
        #Lance un scénario fictif et affiche les capacités et alertes estimées.
        service_id = self.sim_service.currentData()
        if not service_id:
            QMessageBox.warning(self, "Service requis", "Sélectionnez un service.")
            return
        try:
            result = self.controller.simulate(
                self.sim_type.currentText(), service_id,
                self.sim_amount.value(), self.sim_days.value(),
            )
            self.simulation_result.setPlainText(
                f"Scénario : {result['scenario']}\n"
                f"Service : {result['service']}\n"
                f"Période : {result['period_days']} jours\n"
                f"Situation initiale : capacité {result['initial_capacity']}, "
                f"occupation {result['initial_rate'] if result['initial_rate'] is not None else 'Non calculable'} %\n"
                f"Situation simulée : capacité {result['simulated_capacity']}, "
                f"occupation {result['simulated_rate'] if result['simulated_rate'] is not None else 'Non calculable'} %\n"
                f"Différence capacité : {result['capacity_difference']}\n"
                f"Différence taux : {result['rate_difference'] if result['rate_difference'] is not None else 'Non calculable'}\n"
                f"Hypothèse : {result['note']}\n"
                f"Alertes : {', '.join(result['alerts']) or 'Aucune'}\n"
                "Les données réelles ne sont pas modifiées."
            )
        except Exception as exc:
            QMessageBox.warning(self, "Simulation impossible", str(exc))

    def _reset_demo(self):
        #Demande confirmation avant de remplacer les données par le jeu de démo.
        answer = QMessageBox.question(
            self,
            "Réinitialiser la démonstration",
            "Cette action remplacera toutes les données locales par le jeu fictif "
            "de démonstration. Continuer ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self._run_action(lambda: self.controller.reset_demo_data(confirmed=True))
