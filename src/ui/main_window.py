import sys
import platform
import psutil
import time
import cv2
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QPushButton, QLabel, 
    QMessageBox, QHBoxLayout, QComboBox, QStatusBar, QLineEdit,
    QStackedWidget, QGridLayout, QFrame, QProgressBar, QGraphicsOpacityEffect
)
from PyQt5.QtCore import Qt, QTimer, QMetaObject, Q_ARG, pyqtSignal, pyqtSlot, QObject, QThread, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QImage, QPixmap, QPainter, QColor, QPen
from .admin_panel import AdminPanel
import threading
from PyQt5.QtWidgets import QApplication

class LoadingSpinner(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(40, 40)
        self.angle = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.rotate)
        self.timer.start(30)
        self.color = QColor("#2F54EB")
        
    def rotate(self):
        self.angle = (self.angle + 15) % 360
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(self.color)
        pen.setWidth(5)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        center = self.rect().center()
        radius = min(self.width(), self.height()) // 2 - 6
        painter.drawArc(center.x() - radius, center.y() - radius,
                       radius * 2, radius * 2,
                       self.angle * 16, 240 * 16)

class StatusToast(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumWidth(350)
        self.setMinimumHeight(45)
        self.hide()
        
        self.opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(0.0)
        
        self.fade_anim = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_anim.setDuration(300)
        
        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.timeout.connect(self.hide_toast)
        
    def show_message(self, text, message_type="success"):
        bg_color = "#52C41A" if message_type == "success" else "#FF4D4F"
        
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {bg_color};
                color: #FFFFFF;
                border-radius: 8px;
                padding: 10px 20px;
                font-family: 'Inter', 'Roboto', sans-serif;
                font-size: 15px;
                font-weight: bold;
            }}
        """)
        
        self.setText(text)
        self.show()
        
        if self.parent():
            pr = self.parent().rect()
            x = (pr.width() - self.width()) // 2
            y = pr.height() - self.height() - 20
            self.move(x, y)
            self.raise_()
            
        self.fade_anim.stop()
        self.fade_anim.setStartValue(self.opacity_effect.opacity())
        self.fade_anim.setEndValue(1.0)
        self.fade_anim.setEasingCurve(QEasingCurve.OutQuad)
        self.fade_anim.start()
        
        duration = 5000 if message_type == "success" else 2500
        self.hide_timer.start(duration)
        
    def hide_toast(self):
        self.fade_anim.stop()
        self.fade_anim.setStartValue(self.opacity_effect.opacity())
        self.fade_anim.setEndValue(0.0)
        self.fade_anim.setEasingCurve(QEasingCurve.InQuad)
        self.fade_anim.start()

class RegistrationWorker(QObject):
    finished = pyqtSignal(bool, str)
    progress = pyqtSignal(int, dict)
    
    def __init__(self, face_recognition, name):
        super().__init__()
        self.face_recognition = face_recognition
        self.name = name
        
    def run(self):
        success = self.face_recognition.register_face_with_multiple_images(
            None, self.name, self.handle_progress
        )
        self.finished.emit(success, self.name)
        
    def handle_progress(self, progress, info):
        self.progress.emit(progress, info)

class MainWindow(QMainWindow):
    def __init__(self, face_recognition, db):
        super().__init__()
        self.face_recognition = face_recognition
        self.db = db
        self.setWindowTitle("FaceThree - Face Recognition System")
        self.setMinimumSize(1024, 768)
        
        if not self.face_recognition.start_camera():
            QMessageBox.critical(self, "Error", "Failed to initialize camera")
            return
            
        central_widget = QWidget()
        central_widget.setObjectName("mainPage")
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(250)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 20, 0, 20)
        
        brand_label = QLabel("FaceThree")
        brand_label.setObjectName("sidebarTitle")
        brand_label.setAlignment(Qt.AlignCenter)
        sidebar_layout.addWidget(brand_label)
        sidebar_layout.addSpacing(30)
        
        self.nav_dash_btn = QPushButton("📷 Dashboard")
        self.nav_dash_btn.setProperty("class", "NavButton Active")
        self.nav_dash_btn.clicked.connect(self.show_main_view)
        sidebar_layout.addWidget(self.nav_dash_btn)
        
        self.nav_reg_btn = QPushButton("➕ Register User")
        self.nav_reg_btn.setProperty("class", "NavButton")
        self.nav_reg_btn.clicked.connect(self.show_registration_view)
        sidebar_layout.addWidget(self.nav_reg_btn)
        
        self.nav_admin_btn = QPushButton("⚙️ Admin Panel")
        self.nav_admin_btn.setProperty("class", "NavButton")
        self.nav_admin_btn.clicked.connect(self.show_admin_panel)
        sidebar_layout.addWidget(self.nav_admin_btn)
        
        sidebar_layout.addStretch()
        main_layout.addWidget(self.sidebar)
        
        # Stacked Widget
        self.stacked_widget = QStackedWidget()
        main_layout.addWidget(self.stacked_widget)
        
        # === Dashboard Page ===
        dashboard_page = QWidget()
        dashboard_page.setObjectName("mainPage")
        dash_layout = QVBoxLayout(dashboard_page)
        dash_layout.setContentsMargins(30, 30, 30, 30)
        dash_layout.setSpacing(20)
        
        top_bar = QHBoxLayout()
        title = QLabel("Dashboard")
        title.setProperty("class", "TitleLabel")
        top_bar.addWidget(title)
        top_bar.addStretch()
        
        event_label = QLabel("Active Event:")
        event_label.setProperty("class", "SubtitleLabel")
        top_bar.addWidget(event_label)
        
        self.event_combo = QComboBox()
        self.event_combo.setMinimumWidth(200)
        self.event_combo.currentIndexChanged.connect(self.on_event_changed)
        top_bar.addWidget(self.event_combo)
        dash_layout.addLayout(top_bar)
        
        self.camera_frame = QFrame()
        self.camera_frame.setProperty("class", "Card")
        cam_layout = QVBoxLayout(self.camera_frame)
        self.camera_label = QLabel()
        self.camera_label.setMinimumSize(640, 480)
        self.camera_label.setAlignment(Qt.AlignCenter)
        cam_layout.addWidget(self.camera_label)
        dash_layout.addWidget(self.camera_frame, stretch=1)
        
        # Initialize floating toast inside camera frame
        self.toast = StatusToast(self.camera_frame)
        
        action_bar = QHBoxLayout()
        self.status_label = QLabel("Ready")
        self.status_label.setProperty("class", "SubtitleLabel")
        action_bar.addWidget(self.status_label)
        action_bar.addStretch()
        
        self.start_button = QPushButton("Start Attendance")
        self.start_button.setProperty("class", "SuccessButton")
        self.start_button.setMinimumWidth(180)
        self.start_button.clicked.connect(self.toggle_attendance)
        action_bar.addWidget(self.start_button)
        dash_layout.addLayout(action_bar)
        
        # === Registration Page ===
        registration_page = QWidget()
        registration_page.setObjectName("registrationPage")
        reg_main_layout = QHBoxLayout(registration_page)
        reg_main_layout.setContentsMargins(30, 30, 30, 30)
        reg_main_layout.setSpacing(30)
        
        camera_section = QFrame()
        camera_section.setProperty("class", "Card")
        reg_cam_layout = QVBoxLayout(camera_section)
        
        reg_title = QLabel("Register Face")
        reg_title.setProperty("class", "TitleLabel")
        reg_title.setAlignment(Qt.AlignCenter)
        reg_cam_layout.addWidget(reg_title)
        
        self.registration_camera_label = QLabel()
        self.registration_camera_label.setMinimumSize(480, 480)
        self.registration_camera_label.setAlignment(Qt.AlignCenter)
        reg_cam_layout.addWidget(self.registration_camera_label)
        
        status_row = QHBoxLayout()
        self.loading_spinner = LoadingSpinner()
        self.loading_spinner.setFixedSize(30, 30)
        self.loading_spinner.hide()
        status_row.addWidget(self.loading_spinner)
        
        self.reg_status_label = QLabel("Ready to register")
        self.reg_status_label.setProperty("class", "SubtitleLabel")
        status_row.addWidget(self.reg_status_label, 1)
        reg_cam_layout.addLayout(status_row)
        
        self.reg_progress_bar = QProgressBar()
        self.reg_progress_bar.setRange(0, 0)
        self.reg_progress_bar.hide()
        reg_cam_layout.addWidget(self.reg_progress_bar)
        
        self.guidance_label = QLabel("")
        self.guidance_label.setStyleSheet("color: #2F54EB; font-weight: bold;")
        reg_cam_layout.addWidget(self.guidance_label)
        
        self.angles_label = QLabel("")
        self.angles_label.hide()
        reg_cam_layout.addWidget(self.angles_label)
        
        self.time_label = QLabel("")
        reg_cam_layout.addWidget(self.time_label)
        
        reg_main_layout.addWidget(camera_section, stretch=2)
        
        form_section = QFrame()
        form_section.setProperty("class", "Card")
        form_layout = QVBoxLayout(form_section)
        form_layout.setSpacing(20)
        
        form_title = QLabel("User Details")
        form_title.setProperty("class", "TitleLabel")
        form_layout.addWidget(form_title)
        
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter full name...")
        self.name_input.setMinimumHeight(40)
        
        label_name = QLabel("Full Name")
        label_name.setProperty("class", "SubtitleLabel")
        form_layout.addWidget(label_name)
        form_layout.addWidget(self.name_input)
        
        form_layout.addStretch()
        
        self.start_registration_button = QPushButton("Start Registration")
        self.start_registration_button.setProperty("class", "PrimaryButton")
        self.start_registration_button.setMinimumHeight(45)
        self.start_registration_button.clicked.connect(self.start_registration)
        form_layout.addWidget(self.start_registration_button)
        
        self.cancel_registration_button = QPushButton("Cancel")
        self.cancel_registration_button.setProperty("class", "DangerButton")
        self.cancel_registration_button.clicked.connect(self.show_main_view)
        form_layout.addWidget(self.cancel_registration_button)
        
        reg_main_layout.addWidget(form_section, stretch=1)
        
        self.stacked_widget.addWidget(dashboard_page)
        self.stacked_widget.addWidget(registration_page)
        
        # Init functionality
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.update_system_info()
        
        self.camera_timer = QTimer()
        self.camera_timer.timeout.connect(self.update_camera_feed)
        self.camera_timer.start(30)
        
        self.attendance_active = False
        self.current_event_id = None
        self.registration_active = False
        self.last_toast_time = {}
        
        self.load_events()

    def update_system_info(self):
        system = platform.system()
        processor = platform.processor()
        python_version = platform.python_version()
        gpu_info = "OpenCV DNN (CPU/GPU)"
        cpu_count = psutil.cpu_count()
        cpu_freq = psutil.cpu_freq()
        cpu_info = f"{cpu_count} cores @ {cpu_freq.current:.1f}MHz"
        memory = psutil.virtual_memory()
        memory_info = f"RAM: {memory.total / (1024**3):.1f}GB"
        system_info = (f"OS: {system} | CPU: {cpu_info} | GPU: {gpu_info} | Memory: {memory_info} | Python: {python_version}")
        self.status_bar.showMessage(system_info)
    
    def load_events(self):
        events = self.db.get_all_events()
        self.event_combo.clear()
        for event in events:
            self.event_combo.addItem(event['name'], event['id'])
        if events:
            self.current_event_id = events[0]['id']
            
    def on_event_changed(self, index):
        if index >= 0:
            self.current_event_id = self.event_combo.currentData()
            
    def show_main_view(self):
        self.stacked_widget.setCurrentIndex(0)
        self.registration_active = False
        
        self.nav_dash_btn.setProperty("class", "NavButton Active")
        self.nav_dash_btn.style().unpolish(self.nav_dash_btn)
        self.nav_dash_btn.style().polish(self.nav_dash_btn)
        
        self.nav_reg_btn.setProperty("class", "NavButton")
        self.nav_reg_btn.style().unpolish(self.nav_reg_btn)
        self.nav_reg_btn.style().polish(self.nav_reg_btn)
        
        self.name_input.setText("")
        self.name_input.setEnabled(True)
        self.start_registration_button.setEnabled(True)
        self.reg_status_label.setText("Ready to register")
        self.guidance_label.setText("")
        self.angles_label.setText("")
        self.time_label.setText("")
        self.loading_spinner.hide()
        self.reg_progress_bar.hide()
        
    def show_registration_view(self):
        self.stacked_widget.setCurrentIndex(1)
        
        self.nav_dash_btn.setProperty("class", "NavButton")
        self.nav_dash_btn.style().unpolish(self.nav_dash_btn)
        self.nav_dash_btn.style().polish(self.nav_dash_btn)
        
        self.nav_reg_btn.setProperty("class", "NavButton Active")
        self.nav_reg_btn.style().unpolish(self.nav_reg_btn)
        self.nav_reg_btn.style().polish(self.nav_reg_btn)
        
    def start_registration(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Error", "Please enter a name")
            return
            
        self.registration_active = True
        self.start_registration_button.setEnabled(False)
        self.name_input.setEnabled(False)
        self.reg_status_label.setText("Registration in progress...")
        self.loading_spinner.show()
        self.reg_progress_bar.show()
        
        self.registration_thread = QThread()
        self.registration_worker = RegistrationWorker(self.face_recognition, name)
        self.registration_worker.moveToThread(self.registration_thread)
        
        self.registration_thread.started.connect(self.registration_worker.run)
        self.registration_worker.finished.connect(self.finish_registration)
        self.registration_worker.progress.connect(self.update_registration_progress)
        self.registration_worker.finished.connect(self.registration_thread.quit)
        self.registration_worker.finished.connect(self.registration_worker.deleteLater)
        self.registration_thread.finished.connect(self.registration_thread.deleteLater)
        
        self.registration_thread.start()
        
    def finish_registration(self, success, name):
        self.loading_spinner.hide()
        self.reg_progress_bar.hide()
        self.registration_active = False
        
        if success:
            QMessageBox.information(self, "Success", f"Successfully registered {name}")
            self.show_main_view()
        else:
            QMessageBox.warning(self, "Error", "Failed to register user")
            self.start_registration_button.setEnabled(True)
            self.name_input.setEnabled(True)
            
    def update_registration_progress(self, progress, info):
        self.reg_progress_bar.show()
        QApplication.processEvents()
        
        current_angle = info.get('current_angle', '')
        remaining_time = info.get('remaining_time', 0)
        self.guidance_label.setText(f"Move your face {current_angle} • {remaining_time:.1f}s remaining")
        
        captured_angles = info.get('captured_angles', [])
        if captured_angles:
            self.angles_label.setText(f"Captured: {', '.join(captured_angles)}")
            self.angles_label.show()
            
        if progress >= 100:
            self.reg_status_label.setText("Registration complete!")
        else:
            self.reg_status_label.setText("Registering...")
            
    def toggle_attendance(self):
        if not self.current_event_id:
            QMessageBox.warning(self, "Warning", "Please select an event first")
            return
            
        self.attendance_active = not self.attendance_active
        if self.attendance_active:
            self.start_button.setText("Stop Attendance")
            self.start_button.setProperty("class", "DangerButton")
            self.start_button.style().unpolish(self.start_button)
            self.start_button.style().polish(self.start_button)
            self.status_label.setText("Taking attendance...")
        else:
            self.start_button.setText("Start Attendance")
            self.start_button.setProperty("class", "SuccessButton")
            self.start_button.style().unpolish(self.start_button)
            self.start_button.style().polish(self.start_button)
            self.status_label.setText("Ready")
            
    def update_camera_feed(self):
        frame = self.face_recognition.get_frame()
        if frame is None:
            return
            
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qt_image = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_image)
        
        if self.stacked_widget.currentIndex() == 0:
            self.camera_label.setPixmap(pixmap.scaled(self.camera_label.size(), Qt.KeepAspectRatio))
        else:
            self.registration_camera_label.setPixmap(pixmap.scaled(self.registration_camera_label.size(), Qt.KeepAspectRatio))
            
        if self.attendance_active and self.current_event_id and not self.registration_active:
            user_id, confidence = self.face_recognition.recognize_face(frame)
            if user_id:
                user = self.db.get_user(user_id)
                if user:
                    current_time = time.time()
                    last_time = self.last_toast_time.get(user_id, 0)
                    if current_time - last_time > 6.0:
                        result = self.db.record_attendance(user_id, self.current_event_id)
                        if result:
                            self.status_label.setText(f"Attendance recorded for {user['name']} ({confidence * 100:.1f}%)")
                            self.toast.show_message(f"Attendance recorded for {user['name']}", "success")
                        else:
                            self.status_label.setText(f"{user['name']} has already attended this event today")
                            self.toast.show_message(f"{user['name']} has already attended today", "error")
                        self.last_toast_time[user_id] = current_time
            elif confidence == -1.0:
                # Use confidence = -1.0 as a signal for Face Detected but NOT Recognized
                current_time = time.time()
                if current_time - self.last_toast_time.get('unrecognized', 0) > 4.0:
                    self.status_label.setText("Face not recognized")
                    self.toast.show_message("Face not recognized", "error")
                    self.last_toast_time['unrecognized'] = current_time
                        
    def show_admin_panel(self):
        dialog = AdminPanel(self)
        dialog.exec_()
        self.load_events()
        
    def closeEvent(self, event):
        if hasattr(self, 'registration_thread'):
            try:
                if self.registration_thread.isRunning():
                    self.registration_thread.quit()
                    self.registration_thread.wait(1000)
            except (RuntimeError, AttributeError):
                pass
        self.face_recognition.close()
        event.accept()