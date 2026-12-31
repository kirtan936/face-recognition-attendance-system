"""
Main entry point for the FaceThree application.
"""
import os
import sys
print("Starting imports...")
from PyQt5.QtWidgets import QApplication
print("PyQt5 imported.")
from src.ui.main_window import MainWindow
print("MainWindow imported.")
from src.face_recognition.face_recognition_module import FaceRecognitionModule
from src.database.database import Database

def main():
    try:
        app = QApplication(sys.argv)
        
        # Load global stylesheet relative to this file
        try:
            styles_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src", "ui", "styles.qss")
            with open(styles_path, "r", encoding="utf-8") as f:
                app.setStyleSheet(f.read())
            print("Loaded global stylesheet.")
        except Exception as e:
            print(f"Failed to load stylesheet: {e}")
            
        # Initialize database
        print("Initializing database...")
        db = Database()
        
        # Initialize face recognition module
        print("Initializing face recognition...")
        face_recognition = FaceRecognitionModule(db)
        
        # Load known faces from database
        print("Loading registered faces...")
        users = db.get_all_users()
        face_recognition.load_known_faces(users)
        
        # Create and show main window
        print("Creating main window...")
        window = MainWindow(face_recognition, db)
        window.show()
        print("Starting event loop...")
        
        # Start the application event loop
        sys.exit(app.exec_())
    except Exception as e:
        import traceback
        traceback.print_exc()
        input("Press Enter to close...")

if __name__ == "__main__":
    main() 