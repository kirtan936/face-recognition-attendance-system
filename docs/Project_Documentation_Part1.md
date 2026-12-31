# Face Recognition Attendance System Documentation

## 1. Project Profile & Company Profile

**Project Name:** Face Recognition Attendance System (FaceThree)
**Domain:** Computer Vision, Artificial Intelligence, Database Management
**Platform:** Desktop Application (Windows/Linux/macOS)
**Language:** Python 3.8+
**Framework:** PyQt5 (GUI), OpenCV (Computer Vision), SFace (Face Recognition)

*(Note: Replace the "Company Profile" section with your specific college/institute details if required by your guidelines.)*
COMPANY/INSTITUTION PROFILE: 
This project was developed as part of an academic requirement. 

---

## 2. Introduction to Tools

The development of the Face Recognition Attendance System integrates several powerful open-source tools and libraries to achieve robust face detection, recognition, and graphical user interface delivery.

- **Python:** A high-level, interpreted programming language widely used in AI and data science due to its extensive ecosystem of scientific libraries.
- **PyQt5:** A comprehensive set of Python bindings for Qt v5. It is used to create a responsive, cross-platform graphical user interface for the application, handling everything from routing to threaded camera feeds.
- **OpenCV (cv2):** The Open Source Computer Vision Library is utilized for real-time camera capture, image processing, and rendering bounding boxes around detected faces.
- **YuNet (Face Detection):** A deep learning-based face detector (2023 version) provided as an ONNX model, running via OpenCV's DNN module for lightweight and robust detection.
- **SFace (Face Recognition):** A fast and accurate facial recognition model (2021 version) used to generate 128-dimensional face embeddings through OpenCV.
- **PyMySQL:** A pure-Python MySQL client library used to securely communicate with the backend database.
- **MySQL:** An open-source relational database management system used to store user profiles, facial encodings, events, and attendance records.

---

## 3. System Study (Requirement Analysis)

### 3.1 Existing System

In traditional attendance systems, records are maintained manually on paper registers or via ID card swiping (such as RFID or barcodes).
**Drawbacks of the Existing System:**
- **Time-Consuming:** Manual roll-calling takes a significant portion of class or event time.
- **Proxy Attendance:** It is easy for individuals to mark attendance for their absent peers (buddy punching).
- **Maintenance Loss:** Physical registers and ID cards are prone to loss, damage, or degradation over time.
- **Lack of Analytics:** Searching and summarizing historical attendance data is extremely tedious and prone to human calculation errors.

### 3.2 Proposed System

The proposed system automates the attendance process using contemporary facial recognition technology. It captures live video feeds, detects faces automatically, matches them against registered credentials using SFace embeddings, and logs their attendance in a MySQL database in real-time.

**Advantages of the Proposed System:**
- **Proxy Proof:** Facial features cannot be effectively forged or shared like ID cards, resolving proxy problems.
- **Speed and Efficiency:** A face can be identified and logged in milliseconds without requiring the user to physically interact with any hardware.
- **Data Integrity:** Centralized database storage ensures attendance logs cannot be easily tampered with, and simplifies report generation.

### 3.3 Scope of the Proposed System

The scope of this system is to act as an automated logging mechanism for organizational events, classes, or corporate check-ins. It is designed to run locally with an attached webcam and is capable of:
- Administering users via an encrypted dashboard.
- Capturing multi-angle facial reference images to establish robust 128D encodings.
- Tracking live camera feeds to sequentially identify participants and flag their entry for a specific event into a relational database.
- Delivering insights and reports on present versus absent individuals.

### 3.4 Aims and Objective

- **Aim:** To develop an intelligent, automated, and secure alternative to traditional attendance frameworks using computer vision.
- **Objective 1:** To implement an intuitive Graphical User Interface using PyQt5 that simplifies registration and tracking for administrators.
- **Objective 2:** To achieve high accuracy in varying light conditions using robust ONNX machine learning models (YuNet and SFace).
- **Objective 3:** To architect a highly structured database that correlates people, their biometric models, events, and their timestamped attendance occurrences efficiently.

### 3.5 Feasibility Study

#### 3.5.1 Operational Feasibility
The software requires minimal training for administrators. Operating the system simply entails selecting an event and toggling the "Start Attendance" button. The biometric nature of the system dictates that users must merely look at the camera, placing almost zero operational burden on the attendees. Thus, the system is operationally feasible.

#### 3.5.2 Technical Feasibility
The project utilizes well-documented, industry-standard technologies such as Python, OpenCV, and MySQL. It runs on commodity hardware (even systems lacking dedicated GPUs, via OpenCV's CPU optimization). The models invoked for face detection and identification natively consume standard webcam feeds, ensuring high technical feasibility.

#### 3.5.3 Economic Feasibility
Since all the primary libraries (Python, OpenCV, PyQt5, MySQL) are entirely open-source and free to use, there are zero licensing costs. The only hardware required is an inexpensive standard webcam and a typical Windows/Linux PC. Therefore, executing and maintaining this project is highly economically feasible.
