## 4. System Analysis

### 4.1 Requirement Specification (With System Modules)

The Face Recognition Attendance System is conceptually divided into four fundamental modules:

1. **User Management Module:** Handles capturing multiple angles of a subject's face using YuNet for robust detection, evaluating those faces with SFace to generate an average 128-dimensional embedding, and inserting the user profile into the database.
2. **Event Management Module:** Enables an administrator or operator to define occasions (e.g., class sessions, corporate meetings) against which attendance will be recorded.
3. **Recognition Module:** Actively processes live camera feeds (up to 30 frames per second), detects faces in the vicinity, extracts embeddings, computes cosine similarity against stored biometric models, and uniquely identifies matched candidates. 
4. **Attendance Logging Module:** Correlates identified individuals to active events. It enforces logical rules (such as preventing duplicate check-ins for the same event on the same day) and writes timestamps to the `attendance` database table.

---

### 4.2 Use Case Diagram

A Use Case Diagram encapsulates the interaction between the system and its primary entity (the Administrator). 

```mermaid
usecaseDiagram
    actor Administrator as Admin
    
    package "Face Recognition Attendance System" {
        usecase "Register New User" as UC1
        usecase "Capture Facial Embeddings" as UC2
        usecase "Manage Events" as UC3
        usecase "Start Live Attendance" as UC4
        usecase "Recognize Faces" as UC5
        usecase "Record Timestamp" as UC6
        usecase "View/Export Reports" as UC7
    }
    
    Admin --> UC1
    Admin --> UC3
    Admin --> UC4
    Admin --> UC7
    
    UC1 ..> UC2 : <<includes>>
    UC4 ..> UC5 : <<includes>>
    UC5 ..> UC6 : <<includes>>
```
*(Note for the user: You can use the logic described above to redraw it in tools like Visio, Draw.io, or StarUML if needed physically).*

---

### 4.3 Activity Diagram

The Activity Diagram portrays the sequence of dynamic activities during the critical "Live Attendance" stage.

```mermaid
stateDiagram-v2
    [*] --> SelectEvent
    SelectEvent --> ActivateCamera
    
    ActivateCamera --> ReadFrame
    ReadFrame --> DetectFace
    
    state DetectFace {
        [*] --> ExtractBoundingBox
        ExtractBoundingBox --> AlignFaceCrop
        AlignFaceCrop --> Generate128DEmbedding
    }
    
    DetectFace --> CompareDatabase
    
    CompareDatabase --> IsMatchFound?
    IsMatchFound? --> RecordAttendance : Yes (Cosine Similarity > Threshold)
    IsMatchFound? --> ReadFrame : No Match
    
    RecordAttendance --> CheckDuplicate
    CheckDuplicate --> LogTimestamp : No Prior Record Today
    CheckDuplicate --> ReadFrame : Duplicate Avoided
    
    LogTimestamp --> DisplaySuccess
    DisplaySuccess --> ReadFrame
```

---

### 4.4 Class Diagram / System Flowchart

The system is developed using Object-Oriented paradigms. Below are the primary classes and their operational flow.

```mermaid
classDiagram
    class MainWindow {
        -face_recognition
        -db
        -camera_timer
        -attendance_active
        +show_registration_view()
        +start_registration()
        +toggle_attendance()
        +update_camera_feed()
    }
    
    class FaceRecognitionModule {
        -detector (YuNet)
        -recognizer (SFace)
        -active_encodings
        +start_camera()
        +detect_face(frame)
        +recognize_face(frame)
        +register_face_with_multiple_images()
    }
    
    class Database {
        -connection
        -cache_manager
        +connect()
        +create_tables()
        +add_user(name, image)
        +add_face_encoding(user_id, encoding)
        +record_attendance(user_id, event_id)
        +get_attendance_records()
    }
    
    MainWindow "1" *-- "1" FaceRecognitionModule : initializes
    MainWindow "1" *-- "1" Database : queries
    FaceRecognitionModule ..> Database : writes encodings
```

---

### 4.5 Data Flow Diagram (DFD)

#### 4.5.1 Context Level DFD (Level 0)
The Context Level DFD depicts the entire Face Recognition System as a single process interacting with external entities.

- **External Entities:** Administrator, Employee/Student (Physical Face).
- **Process [0.0]:** Face Recognition Attendance System.
- **Data Flows:**
  - Admin → System: System commands, Event configurations, Registration directives.
  - Student Face → System: Live video feed frames.
  - System → Admin: Status feedback, Attendance logs, Recognized identities.

#### 4.5.2 First Level DFD (Level 1)
Breaks down Process [0.0] into major sub-processes.
- **Process [1.0]: User Registration:** Takes camera frames and User Details. Outputs face encodings and metadata to the Database.
- **Process [2.0]: Event Management:** Takes Admin instructions. Outputs Event IDs to the Database.
- **Process [3.0]: Live Recognition:** Takes event ID and live camera frames. Outputs recognizable matching similarities.
- **Process [4.0]: Attendance Logging:** Takes identified user metadata and logs physical timestamps to the Database. 

#### 4.5.3 Second Level DFD (Level 2)
Focuses specifically on the **Live Recognition [3.0]** sub-process.
- **Process [3.1]: Frame Acquisition:** Extracts frames sequentially.
- **Process [3.2]: YuNet Face Detection:** Identifies facial bounding boxes.
- **Process [3.3]: SFace Feature Extraction:** Generates numerical embeddings.
- **Process [3.4]: Distance Calculation:** Computes cosine similarity between Process 3.3 and stored `face_encodings` from the Data Store. Outputs User ID if matched.

---

### 4.6 Entity Relationship (ER) Diagram

The relational architecture ensures referential integrity across users, their biometrics, and events.

```mermaid
erDiagram
    USERS {
        int id PK
        varchar name
        mediumblob face_image
        timestamp created_at
    }
    
    FACE_ENCODINGS {
        int id PK
        int user_id FK
        blob encoding
        timestamp created_at
    }
    
    EVENTS {
        int id PK
        varchar name
        text description
        timestamp created_at
    }
    
    ATTENDANCE {
        int id PK
        int user_id FK
        int event_id FK
        timestamp timestamp
    }
    
    USERS ||--o{ FACE_ENCODINGS : "has"
    USERS ||--o{ ATTENDANCE : "marks"
    EVENTS ||--o{ ATTENDANCE : "contains"
```
