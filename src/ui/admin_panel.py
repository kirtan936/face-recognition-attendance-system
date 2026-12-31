import logging
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QTableWidget, QTableWidgetItem, QPushButton, QLabel,
    QMessageBox, QInputDialog, QFormLayout, QLineEdit, QDateEdit,
    QTimeEdit, QComboBox, QHeaderView, QFileDialog, QAbstractItemView, QFrame
)
from PyQt5.QtCore import Qt, QDate, QTime
from datetime import datetime
import csv
import os

logger = logging.getLogger(__name__)

class AdminPanel(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.db = parent.db
        self.setWindowTitle("Admin Panel")
        self.setMinimumSize(900, 650)
        self.setProperty("class", "Card")
        
        # Create main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)
        
        # Header title
        title_label = QLabel("Administration")
        title_label.setProperty("class", "TitleLabel")
        layout.addWidget(title_label)
        
        # Create tab widget
        tabs = QTabWidget()
        layout.addWidget(tabs)
        
        # ================= Users Tab =================
        users_tab = QWidget()
        users_layout = QVBoxLayout(users_tab)
        users_layout.setContentsMargins(15, 15, 15, 15)
        users_layout.setSpacing(15)
        
        # Users control bar
        users_ctrl = QHBoxLayout()
        users_ctrl.addStretch()
        
        add_user_btn = QPushButton("➕ Add User")
        add_user_btn.setProperty("class", "PrimaryButton")
        add_user_btn.clicked.connect(self.add_user)
        users_ctrl.addWidget(add_user_btn)
        
        delete_user_btn = QPushButton("🗑️ Delete Selected")
        delete_user_btn.setProperty("class", "DangerButton")
        delete_user_btn.clicked.connect(self.delete_selected_user)
        users_ctrl.addWidget(delete_user_btn)
        
        export_users_btn = QPushButton("📄 Export to CSV")
        export_users_btn.setProperty("class", "NavButton")
        export_users_btn.clicked.connect(lambda: self.export_table_to_csv(self.users_table, "users"))
        users_ctrl.addWidget(export_users_btn)
        
        users_layout.addLayout(users_ctrl)
        
        # Users table
        self.users_table = QTableWidget()
        self.users_table.setColumnCount(3)
        self.users_table.setHorizontalHeaderLabels(["ID", "Name", "Registration Date"])
        self.users_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.users_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.users_table.setShowGrid(False)
        self.users_table.verticalHeader().setVisible(False)
        users_layout.addWidget(self.users_table)
        
        tabs.addTab(users_tab, "Users")
        
        # ================= Events Tab =================
        events_tab = QWidget()
        events_layout = QVBoxLayout(events_tab)
        events_layout.setContentsMargins(15, 15, 15, 15)
        events_layout.setSpacing(15)
        
        events_ctrl = QHBoxLayout()
        events_ctrl.addStretch()
        
        add_event_btn = QPushButton("➕ Add Event")
        add_event_btn.setProperty("class", "PrimaryButton")
        add_event_btn.clicked.connect(self.add_event)
        events_ctrl.addWidget(add_event_btn)
        
        delete_event_btn = QPushButton("🗑️ Delete Selected")
        delete_event_btn.setProperty("class", "DangerButton")
        delete_event_btn.clicked.connect(self.delete_selected_event)
        events_ctrl.addWidget(delete_event_btn)
        
        export_events_btn = QPushButton("📄 Export to CSV")
        export_events_btn.setProperty("class", "NavButton")
        export_events_btn.clicked.connect(lambda: self.export_table_to_csv(self.events_table, "events"))
        events_ctrl.addWidget(export_events_btn)
        
        events_layout.addLayout(events_ctrl)
        
        self.events_table = QTableWidget()
        self.events_table.setColumnCount(4)
        self.events_table.setHorizontalHeaderLabels(["ID", "Name", "Description", "Created At"])
        self.events_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.events_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.events_table.setShowGrid(False)
        self.events_table.verticalHeader().setVisible(False)
        events_layout.addWidget(self.events_table)
        
        tabs.addTab(events_tab, "Events")
        
        # ================= Attendance Tab =================
        attendance_tab = QWidget()
        attendance_layout = QVBoxLayout(attendance_tab)
        attendance_layout.setContentsMargins(15, 15, 15, 15)
        attendance_layout.setSpacing(15)
        
        # Top filters
        filters_bar = QHBoxLayout()
        
        filters_bar.addWidget(QLabel("Event:"))
        self.attendance_event_combo = QComboBox()
        self.attendance_event_combo.setMinimumWidth(150)
        self.attendance_event_combo.currentIndexChanged.connect(self.load_attendance)
        filters_bar.addWidget(self.attendance_event_combo)
        
        filters_bar.addSpacing(20)
        
        filters_bar.addWidget(QLabel("Date:"))
        self.attendance_date = QDateEdit()
        self.attendance_date.setMinimumWidth(150)
        self.attendance_date.setDate(QDate.currentDate())
        self.attendance_date.dateChanged.connect(self.load_attendance)
        filters_bar.addWidget(self.attendance_date)
        
        filters_bar.addStretch()
        
        delete_attendance_btn = QPushButton("🗑️ Delete Selected")
        delete_attendance_btn.setProperty("class", "DangerButton")
        delete_attendance_btn.clicked.connect(self.delete_selected_attendance)
        filters_bar.addWidget(delete_attendance_btn)
        
        export_attendance_btn = QPushButton("📄 Export to CSV")
        export_attendance_btn.setProperty("class", "NavButton")
        export_attendance_btn.clicked.connect(lambda: self.export_table_to_csv(self.attendance_table, "attendance"))
        filters_bar.addWidget(export_attendance_btn)
        
        attendance_layout.addLayout(filters_bar)
        
        self.attendance_table = QTableWidget()
        self.attendance_table.setColumnCount(5)
        self.attendance_table.setHorizontalHeaderLabels(["ID", "User ID", "User Name", "Event Name", "Time"])
        self.attendance_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.attendance_table.setSelectionMode(QTableWidget.ExtendedSelection)
        self.attendance_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.attendance_table.setShowGrid(False)
        self.attendance_table.verticalHeader().setVisible(False)
        attendance_layout.addWidget(self.attendance_table)
        
        tabs.addTab(attendance_tab, "Attendance")
        
        # Load initial data
        self.load_users()
        self.load_events()
        self.load_attendance_events()
        self.load_attendance()
    
    def export_table_to_csv(self, table, data_type):
        default_filename = f"{data_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path, _ = QFileDialog.getSaveFileName(
            self, 
            f"Export {data_type.capitalize()} Data", 
            default_filename,
            "CSV Files (*.csv)"
        )
        
        if not file_path:
            return
            
        try:
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                header = []
                for col in range(table.columnCount()):
                    header.append(table.horizontalHeaderItem(col).text())
                writer.writerow(header)
                
                for row in range(table.rowCount()):
                    row_data = []
                    for col in range(table.columnCount()):
                        item = table.item(row, col)
                        row_data.append(item.text() if item else "")
                    writer.writerow(row_data)
                
            QMessageBox.information(self, "Export Successful", f"Data exported successfully to {os.path.basename(file_path)}")
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", f"Failed to export data: {str(e)}")
    
    def load_users(self):
        users = self.db.get_all_users()
        self.users_table.setRowCount(len(users))
        for i, user in enumerate(users):
            self.users_table.setItem(i, 0, QTableWidgetItem(str(user['id'])))
            self.users_table.setItem(i, 1, QTableWidgetItem(user['name']))
            created_at = user['created_at']
            if isinstance(created_at, datetime):
                created_at = created_at.strftime('%Y-%m-%d %H:%M:%S')
            self.users_table.setItem(i, 2, QTableWidgetItem(str(created_at)))
    
    def load_events(self):
        events = self.db.get_all_events()
        self.events_table.setRowCount(len(events))
        for i, event in enumerate(events):
            self.events_table.setItem(i, 0, QTableWidgetItem(str(event['id'])))
            self.events_table.setItem(i, 1, QTableWidgetItem(event['name']))
            self.events_table.setItem(i, 2, QTableWidgetItem(event.get('description', '')))
            created_at = event['created_at']
            if isinstance(created_at, datetime):
                created_at = created_at.strftime('%Y-%m-%d %H:%M:%S')
            self.events_table.setItem(i, 3, QTableWidgetItem(str(created_at)))
    
    def add_user(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Add User")
        dialog.setProperty("class", "Card")
        dialog.setMinimumWidth(300)
        
        layout = QFormLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        name_input = QLineEdit()
        layout.addRow(QLabel("Name:"), name_input)
        
        buttons = QHBoxLayout()
        ok_button = QPushButton("OK")
        ok_button.setProperty("class", "PrimaryButton")
        ok_button.clicked.connect(dialog.accept)
        
        cancel_button = QPushButton("Cancel")
        cancel_button.setProperty("class", "NavButton")
        cancel_button.clicked.connect(dialog.reject)
        
        buttons.addWidget(ok_button)
        buttons.addWidget(cancel_button)
        layout.addRow(buttons)
        
        if dialog.exec_() == QDialog.Accepted:
            name = name_input.text()
            if name:
                if self.db.add_user(name, None):
                    self.load_users()
                    QMessageBox.information(self, "Success", "User added successfully")
                else:
                    QMessageBox.warning(self, "Error", "Failed to add user")
            else:
                QMessageBox.warning(self, "Error", "Name is required")
    
    def add_event(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Add Event")
        dialog.setProperty("class", "Card")
        dialog.setMinimumWidth(300)
        
        layout = QFormLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        name_input = QLineEdit()
        description_input = QLineEdit()
        
        layout.addRow(QLabel("Name:"), name_input)
        layout.addRow(QLabel("Description:"), description_input)
        
        buttons = QHBoxLayout()
        ok_button = QPushButton("OK")
        ok_button.setProperty("class", "PrimaryButton")
        ok_button.clicked.connect(dialog.accept)
        
        cancel_button = QPushButton("Cancel")
        cancel_button.setProperty("class", "NavButton")
        cancel_button.clicked.connect(dialog.reject)
        
        buttons.addWidget(ok_button)
        buttons.addWidget(cancel_button)
        layout.addRow(buttons)
        
        if dialog.exec_() == QDialog.Accepted:
            name = name_input.text()
            description = description_input.text()
            if name:
                if self.db.add_event(name, description):
                    self.load_events()
                    QMessageBox.information(self, "Success", "Event added successfully")
                else:
                    QMessageBox.warning(self, "Error", "Failed to add event")
            else:
                QMessageBox.warning(self, "Error", "Event name is required")
    
    def delete_selected_user(self):
        selected_rows = self.users_table.selectedItems()
        if not selected_rows:
            QMessageBox.warning(self, "Warning", "Please select a user to delete")
            return
            
        rows = list(set(item.row() for item in selected_rows))
        msg = "Are you sure you want to delete this user?" if len(rows) == 1 else f"Are you sure you want to delete these {len(rows)} users?"
            
        reply = QMessageBox.question(self, 'Confirm Deletion', msg, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            for row in sorted(rows, reverse=True):
                try:
                    user_id = int(self.users_table.item(row, 0).text())
                    self.db.delete_user(user_id)
                    self.users_table.removeRow(row)
                except Exception as e:
                    QMessageBox.warning(self, "Error", f"Failed to delete user: {str(e)}")
            self.load_users()
    
    def delete_selected_event(self):
        selected_items = self.events_table.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Warning", "Please select an event to delete")
            return
        
        rows = set(item.row() for item in selected_items)
        reply = QMessageBox.question(
            self, 'Confirm Deletion',
            f'Are you sure you want to delete {len(rows)} selected event(s)?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            for row in sorted(rows, reverse=True):
                event_id = int(self.events_table.item(row, 0).text())
                if self.db.delete_event(event_id):
                    self.events_table.removeRow(row)
                else:
                    QMessageBox.warning(self, "Error", f"Failed to delete event {event_id}")
    
    def load_attendance_events(self):
        events = self.db.get_all_events()
        self.attendance_event_combo.clear()
        self.attendance_event_combo.addItem("All Events", None)
        for event in events:
            self.attendance_event_combo.addItem(event['name'], event['id'])
    
    def load_attendance(self):
        event_id = self.attendance_event_combo.currentData()
        date = self.attendance_date.date().toPyDate()
        records = self.db.get_attendance_records(event_id=event_id, date=date)
        
        self.attendance_table.setRowCount(len(records))
        for i, record in enumerate(records):
            user = self.db.get_user(record['user_id'])
            event = self.db.get_event(record['event_id'])
            self.attendance_table.setItem(i, 0, QTableWidgetItem(str(record['id'])))
            self.attendance_table.setItem(i, 1, QTableWidgetItem(str(record['user_id'])))
            self.attendance_table.setItem(i, 2, QTableWidgetItem(user['name'] if user else 'Unknown'))
            self.attendance_table.setItem(i, 3, QTableWidgetItem(event['name'] if event else 'Unknown'))
            
            timestamp = record['timestamp']
            if isinstance(timestamp, datetime):
                time_str = timestamp.strftime('%Y-%m-%d %H:%M:%S')
            else:
                time_str = str(timestamp)
            self.attendance_table.setItem(i, 4, QTableWidgetItem(time_str))
    
    def delete_selected_attendance(self):
        ranges = self.attendance_table.selectedRanges()
        selected_rows = set()
        
        for range_obj in ranges:
            for row in range(range_obj.topRow(), range_obj.bottomRow() + 1):
                selected_rows.add(row)
        
        if not selected_rows:
            QMessageBox.warning(self, "Warning", "Please select attendance record(s) to delete")
            return
        
        reply = QMessageBox.question(
            self, 'Confirm Deletion',
            f'Are you sure you want to delete {len(selected_rows)} selected attendance record(s)?',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            success_count = 0
            fail_count = 0
            
            for row in sorted(selected_rows, reverse=True):
                try:
                    item = self.attendance_table.item(row, 0)
                    if item is None:
                        continue
                    attendance_id = int(item.text())
                    if self.db.delete_attendance(attendance_id):
                        success_count += 1
                    else:
                        fail_count += 1
                        QMessageBox.warning(self, "Error", f"Failed to delete attendance record {attendance_id}")
                except (ValueError, AttributeError) as e:
                    fail_count += 1
                    continue
            
            if success_count > 0:
                QMessageBox.information(self, "Success", f"Successfully deleted {success_count} attendance record(s).")
            elif fail_count > 0:
                QMessageBox.warning(self, "Error", f"Failed to delete {fail_count} attendance record(s).")
            
            self.load_attendance()