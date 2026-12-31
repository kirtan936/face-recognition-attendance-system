# FaceThree — Face Recognition Attendance System

A modern desktop face recognition attendance system built with **Python**, **PyQt5**, **OpenCV (YuNet & SFace)**, and **MySQL (PyMySQL)**.

## Key Features

- **Modern Clean Light Theme UI:** Sidebar navigation, card-based dashboard, and centralized QSS styling (`src/ui/styles.qss`).
- **Real-Time Face Detection & Recognition:** Uses OpenCV DNN ONNX models (**YuNet** for face detection and **SFace** for 128D face embeddings).
- **Natural Mirrored Camera Preview:** Horizontally flipped camera feed so left/right movement matches real-world expectations.
- **Live Status Feedback Toasts:** Smooth fade-in/fade-out notification overlays for attendance confirmation and unrecognized faces, with cooldown throttling.
- **Multi-Frame User Registration:** Captures multiple face frames over 10 seconds to build an averaged face embedding per user.
- **Admin Panel:** Tabbed interface (**Users**, **Events**, **Attendance**) with add/delete actions, event & date filters, multi-row deletion, and CSV export.
- **Environment-Based Configuration:** Database credentials are loaded from `.env` (see `.env.example`) so secrets are never committed to source control.

## Project Structure

```text
face-recognition-attendance-system/
├── main.py                         # Application entry point
├── setup.py                        # Setup script (venv, deps, DB, run scripts)
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variable template for MySQL
├── run_facethree.bat               # Windows launcher script
├── install_facethree.bat           # Windows installer wrapper
├── test_db.py                      # PyMySQL connection test
├── test_db_qt.py                   # PyQt5 + PyMySQL compatibility test
├── data/
│   └── models/                     # YuNet & SFace ONNX models
├── docs/                           # Project documentation (Parts 1–4)
├── scripts/
│   ├── database_setup.py           # Creates MySQL database and tables
│   ├── download_models.py          # Downloads YuNet & SFace ONNX models
│   └── setup.py                    # Lightweight setup script
└── src/
    ├── cache/                      # In-memory/file cache manager
    ├── config/config.py            # App & DB configuration (loads .env)
    ├── database/database.py        # MySQL database layer (PyMySQL)
    ├── face_recognition/           # YuNet detector & SFace recognizer module
    └── ui/
        ├── main_window.py          # Main window, dashboard, registration, toast
        ├── admin_panel.py          # Admin panel dialog (Users/Events/Attendance)
        └── styles.qss              # Global Clean Light Theme stylesheet
```

## Prerequisites

- **Python** 3.8 or higher (tested with Python 3.13)
- **MySQL** 5.7+ or **MariaDB** 10.3+
- **Webcam** (integrated or USB)

## Setup & Installation

### 1. Clone the repository

```bash
git clone https://github.com/kirtan936/face-recognition-attendance-system.git
cd face-recognition-attendance-system
```

*(Update the repository URL if you clone from a different fork or repo name.)*

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your local MySQL credentials:

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
```

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password_here
DB_NAME=facethree
```

### 3. Install dependencies

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

*(On macOS/Linux, use `source venv/bin/activate` and `python3` / `pip`.)*

### 4. Download models (if not present)

If `data/models/` does not already contain the ONNX models:

```powershell
.\venv\Scripts\python.exe scripts/download_models.py
```

### 5. Initialize the database

Make sure MySQL is running, then run:

```powershell
.\venv\Scripts\python.exe scripts/database_setup.py
```

You can verify database connectivity with:

```powershell
.\venv\Scripts\python.exe test_db.py
.\venv\Scripts\python.exe test_db_qt.py
```

## Running the Application

**Windows (PowerShell):**
```powershell
.\venv\Scripts\python.exe main.py
```
Or double-click `run_facethree.bat`.

**macOS / Linux:**
```bash
source venv/bin/activate
python main.py
```
*(On Apple Silicon Macs, if OpenMP errors occur, run `KMP_DUPLICATE_LIB_OK=TRUE python main.py`.)*

## Usage

1. **Register a User:** Open **Register User** in the sidebar, enter a full name, and click **Start Registration**.
2. **Create/Manage Events:** Open **Admin Panel → Events** to add events.
3. **Record Attendance:** On the **Dashboard**, select an active event and click **Start Attendance**. Recognized faces automatically record attendance once per event per day, with a floating status toast.
4. **Export / Manage Records:** Open **Admin Panel** to filter by event/date, delete selected rows, or export tables to CSV.

## Troubleshooting

- **Database connection errors:** Ensure MySQL is running and verify values in `.env`.
- **Camera not detected:** Ensure a webcam is connected and not in use by another app.
- **Missing models:** Run `scripts/download_models.py` to fetch `face_detection_yunet_2023mar.onnx` and `face_recognition_sface_2021dec.onnx` from OpenCV Zoo.

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.
