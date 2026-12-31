## 5. System Design

### 5.1 Data Dictionary

The Data Dictionary defines the precise format and structure of the elements stored within the MySQL relational database.

#### Table: `users`
| Field Name | Data Type | Key | Null | Default | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | INT | Primary | No | Auto Increment | Unique identifier for each registered user. |
| `name` | VARCHAR(100) | Index | No | None | Full name of the user. |
| `face_image` | MEDIUMBLOB | - | Yes | None | Binary data of the cropped reference face image. |
| `created_at` | TIMESTAMP | Index | No | CURRENT_TIMESTAMP | Timestamp signifying when the user was registered. |

#### Table: `face_encodings`
| Field Name | Data Type | Key | Null | Default | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | INT | Primary | No | Auto Increment | Unique identifier for the encoding. |
| `user_id` | INT | Foreign (users.id) | No | None | Links the 128D embedding to its owner. |
| `encoding` | BLOB | - | No | None | Serialized numpy array holding the 128 floats of facial features. |
| `created_at` | TIMESTAMP | - | No | CURRENT_TIMESTAMP | Timestamp for the encoding generation. |

#### Table: `events`
| Field Name | Data Type | Key | Null | Default | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | INT | Primary | No | Auto Increment | Unique identifier for the event. |
| `name` | VARCHAR(100) | Index | No | None | Title of the event (e.g., "AI Lecture"). |
| `description` | TEXT | - | Yes | None | Optional detailed description of the event. |
| `created_at` | TIMESTAMP | Index | No | CURRENT_TIMESTAMP | Timestamp of when the event was created. |

#### Table: `attendance`
| Field Name | Data Type | Key | Null | Default | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `id` | INT | Primary | No | Auto Increment | Unique identifier for the logging occurrence. |
| `user_id` | INT | Foreign (users.id) | No | None | Identifies *who* attended. |
| `event_id` | INT | Foreign (events.id) | No | None | Identifies *what* event they attended. |
| `timestamp` | TIMESTAMP | Index | No | CURRENT_TIMESTAMP | Precise time the face was successfully linked. |

---

### 5.2 Screen Layouts & UI Design

The overall User Interface prioritizes intuitive controls and high functionality via `PyQt5`.

1. **Dashboard (Main Window):**
   - **Central Camera Feed:** Occupies the majority of the interface, rendering 640x480 video with real-time green/red bounding boxes over detected faces. 
   - **Control Panel:** Situated beneath or beside the active video stream, featuring a dropdown `Event Selector`.
   - **Primary Action Buttons:** Distinctly visible `Start/Stop Attendance` toggle, `Register New User` initiator, and `Admin Panel` access.
   - **Status Output:** Dynamic textual feedback confirming "Attendance recorded for [User]".

2. **Registration Prompt:**
   - Text input for the participant's name.
   - Separate secondary camera viewport guiding the user to "look up, down, left, right" with a visible circular progress indicator enforcing a 10-second capture baseline.

3. **Admin Panel:**
   - Data grid layout containing tabs to query specific date ranges or select specific events to observe real-time aggregated attendance.

---

### 5.3 Reports

The system extracts structured views to export reports detailing chronological attendance:
- **Daily Attendance Report:** Groups users marked present on `CURDATE()` for a nominated `event_id`.
- **User Specific Report:** Generates individual queries detailing the total percentage of a given user's check-ins alongside exact timestamps over the last 30 days.
- Export mechanics typically invoke Python's CSV processing to convert database tuples into standard administrative spreadsheets.

---

## 6. System Implementation

### 6.1 Module Implementation

#### 1. Hardware & Camera Module
Invokes OpenCV `cv2.VideoCapture(0)` to grab frames. Frames are dynamically resized and passed from the camera thread (`QTimer` in PyQt) into the face recognition processing pipeline.

#### 2. Deep Learning Detection (YuNet) Module
Rather than using heavy conventional Cascade Classifiers or DLib models, YuNet (`face_detection_yunet_2023mar.onnx`) is utilized. YuNet evaluates every frame, calculating multi-scale boxes containing probable facial elements and predicting 5 significant facial landmarks (eyes, nose, mouth corners), which are instrumental in spatial alignment.

#### 3. Face Recognition Extraction (SFace) Module
The cropped bounds and alignment metadata retrieved from YuNet are routed into `cv2.FaceRecognizerSF` using `face_recognition_sface_2021dec.onnx`. SFace runs internal neural networks to map the geometry and shading of the aligned face crop into a normalized 128-dimensional array (referred to as biometric embeddings).

#### 4. The Matching Core
Comparing two faces is mathematically equivalent to calculating Cosine Similarity or Euclidean (L2) Distance between two 128D arrays. The Python implementation computes the cosine distance using OpenCV's `match()` function. If the matched score surpasses a rigorous confidence threshold (e.g. > 0.363), it yields a definitive identification.

#### 5. Database Concurrency Implementation
Using `PyMySQL`, connections are opened persistently on launch. Upon a positive ID, an `INSERT` block creates a row in the `attendance` table. Subquery structures and application-level logic enforce composite unique constraints (one user, one event, per calendar date) blocking spam check-ins. For highly concurrent UI updates, long database queries and real-time biometric tracking run safely on asynchronous execution patterns.
