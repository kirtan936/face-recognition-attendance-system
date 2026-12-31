from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QWidget
)
from PyQt5.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QPainter, QColor, QPen

class LoadingSpinner(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(50, 50)
        self.angle = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.rotate)
        self.timer.start(50)  # Update every 50ms
        
    def rotate(self):
        self.angle = (self.angle + 10) % 360
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Set up the pen for drawing
        pen = QPen(QColor("#2196F3"))  # Blue color
        pen.setWidth(4)
        painter.setPen(pen)
        
        # Calculate the center and radius
        center = self.rect().center()
        radius = min(self.width(), self.height()) // 2 - 5
        
        # Draw the spinning arc
        painter.drawArc(center.x() - radius, center.y() - radius,
                       radius * 2, radius * 2,
                       self.angle * 16, 270 * 16)

class RegistrationDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Register New User")
        self.setModal(True)
        self.setMinimumWidth(400)
        
        # Create layout
        layout = QVBoxLayout()
        
        # Name input
        name_layout = QHBoxLayout()
        name_label = QLabel("Name:")
        self.name_input = QLineEdit()
        name_layout.addWidget(name_label)
        name_layout.addWidget(self.name_input)
        layout.addLayout(name_layout)
        
        # Loading spinner
        self.loading_spinner = LoadingSpinner()
        self.loading_spinner.hide()
        layout.addWidget(self.loading_spinner, alignment=Qt.AlignCenter)
        
        # Status label
        self.status_label = QLabel("Ready to register")
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)
        
        # Guidance label
        self.guidance_label = QLabel("")
        self.guidance_label.setStyleSheet("color: #2196F3; font-weight: bold; font-size: 14px;")
        self.guidance_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.guidance_label)
        
        # Captured angles label
        self.angles_label = QLabel("")
        self.angles_label.setStyleSheet("color: #4CAF50; font-size: 12px;")
        self.angles_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.angles_label)
        
        # Time remaining label
        self.time_label = QLabel("")
        self.time_label.setStyleSheet("color: #FF9800; font-size: 12px;")
        self.time_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.time_label)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.register_button = QPushButton("Register")
        self.register_button.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:disabled {
                background-color: #BDBDBD;
            }
        """)
        self.register_button.clicked.connect(self.start_registration)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #F44336;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #D32F2F;
            }
        """)
        self.cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(self.register_button)
        button_layout.addWidget(self.cancel_button)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # Store face recognition module reference
        self.face_recognition = None
    
    def set_face_recognition(self, face_recognition):
        self.face_recognition = face_recognition
    
    def start_registration(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Error", "Please enter a name")
            return
        
        self.register_button.setEnabled(False)
        self.name_input.setEnabled(False)
        self.status_label.setText("Registration in progress...")
        self.loading_spinner.show()
        
        # Start registration process
        success = self.face_recognition.register_face_with_multiple_images(
            None, name, self.update_progress
        )
        
        if success:
            self.loading_spinner.hide()
            QMessageBox.information(self, "Success", f"Successfully registered {name}")
            self.accept()
        else:
            self.loading_spinner.hide()
            QMessageBox.warning(self, "Error", "Failed to register user")
            self.register_button.setEnabled(True)
            self.name_input.setEnabled(True)
    
    def update_progress(self, progress, info):
        # Update guidance
        current_angle = info.get('current_angle', '')
        self.guidance_label.setText(f"Please move your face {current_angle}")
        
        # Update captured angles
        captured_angles = info.get('captured_angles', [])
        self.angles_label.setText(f"Captured angles: {', '.join(captured_angles)}")
        
        # Update time remaining
        remaining_time = info.get('remaining_time', 0)
        self.time_label.setText(f"Time remaining: {remaining_time:.1f}s")
        
        # Update status
        if progress >= 100:
            self.status_label.setText("Registration complete!")
        else:
            self.status_label.setText(f"Registration in progress... {progress:.1f}%") 