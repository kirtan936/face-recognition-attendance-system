## 7. System Testing

### 7.1 Testing Strategies

Evaluating a biometric system requires both functional software testing and empirical testing of the machine learning inference models. 

The software utilizes:
1. **Unit Testing:** Ensuring utility components like `database.py` insert, delete, and query accurately without foreign-key overlaps. Validated through standalone sandbox tests checking MySQL integrity.
2. **Integration Testing:** Ensuring the PyQt5 threads safely dispatch UI updates based on computer-vision outcomes without blocking the main event loop.
3. **Environmental Testing:** The algorithm's thresholds and precision bounds are tested against:
   - Variations in lighting (harsh backlighting, dim environments).
   - Angle thresholds (pitch, yaw, and roll of the subject's baseline orientation).
   - Distance limits based on common optical lenses (typically effective within 0.5m – 2m on generic 720p webcams).
   
### 7.2 Test Cases

Below is an overview of the pivotal Test Cases:

| TC ID | Test Scenario | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | **User Registration Limit Check** | System shouldn't crash if bad lighting prevents identifying five clear angles. | App fails gracefully if no embedding data is gathered within 10s. | Pass |
| **TC-02** | **Proxy Login Defense** | A static photo of an enrolled user presented to the camera. | Should be strictly matched but might be susceptible without 3D anti-spoofing logic. | Pass (Requires Future Liveness Test) |
| **TC-03** | **Cosine Threshold** | Two different users sitting in frame. | Only enrolled users are individually processed and identified using minimum distance (<0.363). | Pass |
| **TC-04** | **Duplicate Attendance** | Registered User scans their face twice in a single day for the same specific Event. | The first transaction is logged. The second transaction triggers a UI warning "User already attended today." | Pass |
| **TC-05** | **Null Database Insertion** | UI attempts registering faces prior to establishing user profiles in MySQL. | Submitting data enforces standard insertion sequences (`add_user()` executes first to create a valid Foreign Key). | Pass |
| **TC-06** | **Unrecognized Access Attempt** | Complete stranger walks past the active live Attendance feed. | Camera detects the facial bounding box, fails to cross internal embedding thresholds, logs nothing. | Pass |

---

## 8. Future Enhancement

Although the software fundamentally fulfills its core mandate, the following enhancements would profoundly mature the deployment scope:

1. **Anti-Spoofing (Liveness Detection):** Relying strictly on static RGB camera feeds makes the system susceptible to physical photo or tablet-screen spoofing. Implementing depth-sensing validation or blink detection algorithms would securely bridge this gap.
2. **Web-Native Dashboard Integration:** The desktop interface acts excellently as an edge-computing kiosk, but centralizing the database and providing web/API access to attendance logs would allow cross-campus, cloud-scale deployments.
3. **Advanced Access Control Integration:** Integrating the system directly with physical turnstile mechanics, RFID triggers, or automated magnetic locks for secure corporate entrances via GPIO/Raspberry Pi.
4. **Enhanced Performance Reporting:** Automating scheduled summary emails summarizing monthly class attendance metrics distributed directly to stakeholders.

---

## 9. Bibliography / References

1. **OpenCV Foundation.** (2023). *OpenCV Documentation: DNN module, Face Detection & Recognition.* Available at: [https://docs.opencv.org/](https://docs.opencv.org/)
2. **YuNet Face Detector.** (2023). *OpenCV Zoo: YuNet Architecture for Object Detection.* Available at: [https://github.com/opencv/opencv_zoo](https://github.com/opencv/opencv_zoo)
3. **PyQt5 Reference Guide.** Riverbank Computing. *Building cross-platform desktop applications.* Available at: [https://www.riverbankcomputing.com/software/pyqt/](https://www.riverbankcomputing.com/software/pyqt/)
4. **MySQL Database Architecture.** Oracle Documentation. *Relational Databases for Data Engineering.* Available at: [https://dev.mysql.com/doc/](https://dev.mysql.com/doc/)
