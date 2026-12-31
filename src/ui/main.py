import tkinter as tk
from tkinter import ttk, messagebox
import tkinter.simpledialog as simpledialog
import cv2
from PIL import Image, ImageTk
import threading
import time
from src.database.database import Database
from src.face_recognition.face_recognition_module import FaceRecognitionModule
from src.config.config import CAMERA_WIDTH, CAMERA_HEIGHT

class NameInputDialog:
    def __init__(self, parent):
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Registration")
        self.dialog.geometry("300x150")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + parent.winfo_width()/2 - 150,
            parent.winfo_rooty() + parent.winfo_height()/2 - 75))
        
        # Add label
        label = tk.Label(self.dialog, text="Enter your name:")
        label.pack(pady=10)
        
        # Add entry
        self.entry = tk.Entry(self.dialog)
        self.entry.pack(pady=10)
        self.entry.focus_set()
        
        # Add buttons
        button_frame = tk.Frame(self.dialog)
        button_frame.pack(pady=10)
        
        ok_button = tk.Button(button_frame, text="OK", width=10, 
                            command=self.ok_clicked)
        ok_button.pack(side=tk.LEFT, padx=5)
        
        cancel_button = tk.Button(button_frame, text="Cancel", width=10,
                                command=self.cancel_clicked)
        cancel_button.pack(side=tk.LEFT, padx=5)
        
        # Handle enter key
        self.entry.bind('<Return>', lambda e: self.ok_clicked())
        # Handle escape key
        self.dialog.bind('<Escape>', lambda e: self.cancel_clicked())
        
        # Make dialog modal
        self.dialog.wait_window()
    
    def ok_clicked(self):
        self.result = self.entry.get()
        self.dialog.destroy()
    
    def cancel_clicked(self):
        self.dialog.destroy()

class EventInputDialog:
    def __init__(self, parent):
        self.result = None
        
        # Create dialog window
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Add New Event")
        self.dialog.geometry("400x200")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center the dialog
        self.dialog.geometry("+%d+%d" % (
            parent.winfo_rootx() + parent.winfo_width()/2 - 200,
            parent.winfo_rooty() + parent.winfo_height()/2 - 100))
        
        # Add name label and entry
        name_label = tk.Label(self.dialog, text="Event Name:")
        name_label.pack(pady=5)
        
        self.name_entry = tk.Entry(self.dialog, width=40)
        self.name_entry.pack(pady=5)
        
        # Add description label and text
        desc_label = tk.Label(self.dialog, text="Event Description:")
        desc_label.pack(pady=5)
        
        self.desc_text = tk.Text(self.dialog, width=40, height=4)
        self.desc_text.pack(pady=5)
        
        # Add buttons
        button_frame = tk.Frame(self.dialog)
        button_frame.pack(pady=10)
        
        ok_button = tk.Button(button_frame, text="OK", width=10, 
                            command=self.ok_clicked)
        ok_button.pack(side=tk.LEFT, padx=5)
        
        cancel_button = tk.Button(button_frame, text="Cancel", width=10,
                                command=self.cancel_clicked)
        cancel_button.pack(side=tk.LEFT, padx=5)
        
        # Handle enter key
        self.name_entry.bind('<Return>', lambda e: self.ok_clicked())
        # Handle escape key
        self.dialog.bind('<Escape>', lambda e: self.cancel_clicked())
        
        # Make dialog modal
        self.dialog.wait_window()
    
    def ok_clicked(self):
        name = self.name_entry.get().strip()
        description = self.desc_text.get("1.0", tk.END).strip()
        if name:
            self.result = (name, description)
        self.dialog.destroy()
    
    def cancel_clicked(self):
        self.dialog.destroy()

class AdminPanel:
    def __init__(self, parent, db):
        self.window = tk.Toplevel(parent)
        self.window.title("Admin Panel")
        self.window.geometry("800x600")
        self.db = db
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.window)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Users tab
        self.users_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.users_frame, text="Users")
        self.setup_users_tab()
        
        # Events tab
        self.events_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.events_frame, text="Events")
        self.setup_events_tab()
        
        # Attendance tab
        self.attendance_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.attendance_frame, text="Attendance")
        self.setup_attendance_tab()
        
    def setup_users_tab(self):
        # Create button frame
        button_frame = ttk.Frame(self.users_frame)
        button_frame.pack(pady=10)
        
        # Add delete button
        delete_btn = ttk.Button(button_frame, text="Delete Selected User", command=self.delete_selected_user)
        delete_btn.pack(side='left', padx=5)
        
        # Add refresh button
        refresh_btn = ttk.Button(button_frame, text="Refresh", command=self.load_users)
        refresh_btn.pack(side='left', padx=5)
        
        # Create treeview for users
        columns = ('ID', 'Name', 'Created At')
        self.users_tree = ttk.Treeview(self.users_frame, columns=columns, show='headings')
        
        # Set column headings
        for col in columns:
            self.users_tree.heading(col, text=col)
            self.users_tree.column(col, width=100)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(self.users_frame, orient='vertical', command=self.users_tree.yview)
        self.users_tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack widgets
        self.users_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Load users
        self.load_users()
        
    def setup_events_tab(self):
        # Create button frame
        button_frame = ttk.Frame(self.events_frame)
        button_frame.pack(pady=10)
        
        # Add delete button
        delete_btn = ttk.Button(button_frame, text="Delete Selected Event", command=self.delete_selected_event)
        delete_btn.pack(side='left', padx=5)
        
        # Add refresh button
        refresh_btn = ttk.Button(button_frame, text="Refresh", command=self.load_events)
        refresh_btn.pack(side='left', padx=5)
        
        # Create treeview for events
        columns = ('ID', 'Name', 'Description', 'Created At')
        self.events_tree = ttk.Treeview(self.events_frame, columns=columns, show='headings')
        
        # Set column headings
        for col in columns:
            self.events_tree.heading(col, text=col)
            self.events_tree.column(col, width=100)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(self.events_frame, orient='vertical', command=self.events_tree.yview)
        self.events_tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack widgets
        self.events_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Load events
        self.load_events()
        
    def setup_attendance_tab(self):
        # Create top frame for controls
        control_frame = ttk.Frame(self.attendance_frame)
        control_frame.pack(fill='x', pady=10)
        
        # Add event selection label and combobox
        ttk.Label(control_frame, text="Select Event:").pack(side='left', padx=5)
        self.event_combobox = ttk.Combobox(control_frame, state='readonly')
        self.event_combobox.pack(side='left', padx=5)
        
        # Add refresh button
        refresh_btn = ttk.Button(control_frame, text="Refresh", command=self.load_attendance)
        refresh_btn.pack(side='left', padx=5)
        
        # Create treeview for attendance
        columns = ('User ID', 'User Name', 'Event ID', 'Event Name', 'Timestamp')
        self.attendance_tree = ttk.Treeview(self.attendance_frame, columns=columns, show='headings')
        
        # Set column headings
        for col in columns:
            self.attendance_tree.heading(col, text=col)
            self.attendance_tree.column(col, width=100)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(self.attendance_frame, orient='vertical', command=self.attendance_tree.yview)
        self.attendance_tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack widgets
        self.attendance_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Bind event selection change
        self.event_combobox.bind('<<ComboboxSelected>>', lambda e: self.load_attendance())
        
        # Load events into combobox
        self.load_event_list()
        
    def load_users(self):
        # Clear existing items
        for item in self.users_tree.get_children():
            self.users_tree.delete(item)
            
        # Get users from database
        users = self.db.get_all_users()
        
        # Add users to treeview
        for user in users:
            self.users_tree.insert('', 'end', values=(
                user['id'],
                user['name'],
                user['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            ))
            
    def load_events(self):
        # Clear existing items
        for item in self.events_tree.get_children():
            self.events_tree.delete(item)
            
        # Get events from database
        events = self.db.get_all_events()
        
        # Add events to treeview
        for event in events:
            self.events_tree.insert('', 'end', values=(
                event['id'],
                event['name'],
                event['description'],
                event['created_at'].strftime('%Y-%m-%d %H:%M:%S')
            ))
            
    def load_event_list(self):
        """Load events into the combobox"""
        events = self.db.get_all_events()
        # Add "All Events" option
        event_list = [("All Events", None)]
        event_list.extend([(f"{event['name']} (ID: {event['id']})", event['id']) for event in events])
        
        # Store event IDs for later use
        self.event_ids = [event[1] for event in event_list]
        # Set only the display values in the combobox
        self.event_combobox['values'] = [event[0] for event in event_list]
        
        # Select "All Events" by default
        if self.event_combobox['values']:
            self.event_combobox.set(self.event_combobox['values'][0])
            
    def load_attendance(self):
        """Load attendance records for the selected event"""
        # Clear existing items
        for item in self.attendance_tree.get_children():
            self.attendance_tree.delete(item)
        
        # Get selected event index and corresponding event ID
        selected_index = self.event_combobox.current()
        if selected_index < 0:  # No selection
            return
            
        selected_event_id = self.event_ids[selected_index]
        
        # Get attendance records from database
        if selected_event_id is None:  # "All Events" selected
            records = self.db.get_attendance_records()
        else:
            records = self.db.get_attendance_records_by_event(selected_event_id)
        
        # Add records to treeview
        for record in records:
            self.attendance_tree.insert('', 'end', values=(
                record['user_id'],
                record['name'],
                record['event_id'],
                record['event_name'],
                record['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
            ))
            
    def delete_selected_user(self):
        selected_item = self.users_tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a user to delete")
            return
            
        # Get user ID from selected item
        user_id = self.users_tree.item(selected_item[0])['values'][0]
        
        # Confirm deletion
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this user? This will also delete all their attendance records."):
            if self.db.delete_user(user_id):
                messagebox.showinfo("Success", "User deleted successfully")
                self.load_users()  # Refresh the list
            else:
                messagebox.showerror("Error", "Failed to delete user")
                
    def delete_selected_event(self):
        selected_item = self.events_tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select an event to delete")
            return
            
        # Get event ID from selected item
        event_id = self.events_tree.item(selected_item[0])['values'][0]
        
        # Confirm deletion
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this event? This will also delete all associated attendance records."):
            if self.db.delete_event(event_id):
                messagebox.showinfo("Success", "Event deleted successfully")
                self.load_events()  # Refresh the list
            else:
                messagebox.showerror("Error", "Failed to delete event")

class AttendanceSystem:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Face Recognition Attendance System")
        self.root.geometry("800x600")
        
        # Initialize database
        self.db = Database()
        
        # Initialize face recognition module with database
        self.face_recognition = FaceRecognitionModule(self.db)
        
        # Initialize camera
        self.camera = None
        self.is_camera_active = False
        self.is_attendance_active = False
        
        # Initialize current event ID
        self.current_event_id = None
        
        # Create UI
        self.create_ui()
        
        # Start camera
        self.start_camera()
        
    def create_ui(self):
        # Create main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Camera frame
        self.camera_frame = ttk.Label(main_frame)
        self.camera_frame.grid(row=0, column=0, padx=5, pady=5)
        
        # Control frame
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=0, column=1, padx=5, pady=5, sticky=(tk.N, tk.S))
        
        # Event selection frame
        event_frame = ttk.LabelFrame(control_frame, text="Event Selection")
        event_frame.pack(pady=5, fill=tk.X)
        
        # Event dropdown
        self.event_var = tk.StringVar()
        self.event_dropdown = ttk.Combobox(event_frame, textvariable=self.event_var, state="readonly")
        self.event_dropdown.pack(pady=5, fill=tk.X)
        self.event_dropdown.bind('<<ComboboxSelected>>', self.on_event_selected)
        
        # Add Event button
        self.add_event_button = ttk.Button(event_frame, text="Add New Event", 
                                         command=self.add_new_event)
        self.add_event_button.pack(pady=5)
        
        # Buttons
        self.register_button = ttk.Button(control_frame, text="Register New User", 
                                        command=self.start_registration)
        self.register_button.pack(pady=5)
        
        self.attendance_button = ttk.Button(control_frame, text="Take Attendance", 
                                          command=self.start_attendance)
        self.attendance_button.pack(pady=5)
        
        # Admin Panel button
        self.admin_panel_button = ttk.Button(control_frame, text="Admin Panel", 
                                             command=self.show_admin_panel)
        self.admin_panel_button.pack(pady=5)
        
        # Status label
        self.status_label = ttk.Label(control_frame, text="Initializing...")
        self.status_label.pack(pady=5)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(control_frame, 
                                          variable=self.progress_var,
                                          maximum=100)
        self.progress_bar.pack(pady=5, fill=tk.X)
        
        # Update event list
        self.update_event_list()
        
    def update_event_list(self):
        """Update the event dropdown with current events"""
        events = self.db.get_all_events()
        if events:
            self.event_dropdown['values'] = [event['name'] for event in events]
            if not self.current_event_id and events:
                self.current_event_id = events[0]['id']
                self.event_var.set(events[0]['name'])
        else:
            self.event_dropdown['values'] = []
            self.current_event_id = None
            self.event_var.set('')
            
    def on_event_selected(self, event):
        """Handle event selection from dropdown"""
        selected_name = self.event_var.get()
        events = self.db.get_all_events()
        selected_event = next((e for e in events if e['name'] == selected_name), None)
        if selected_event:
            self.current_event_id = selected_event['id']
            self.status_label.config(text=f"Selected event: {selected_name}")
            
    def add_new_event(self):
        """Show dialog to add a new event"""
        dialog = EventInputDialog(self.root)
        if dialog.result:
            name, description = dialog.result
            if self.db.add_event(name, description):
                self.update_event_list()
                messagebox.showinfo("Success", f"Event '{name}' added successfully!")
            else:
                messagebox.showerror("Error", "Failed to add event")
                
    def start_camera(self):
        """Start the camera"""
        try:
            # Initialize camera
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                messagebox.showerror("Camera Error", "Failed to open camera")
                return
            
            self.is_camera_active = True
            self.status_label.config(text="Camera initialized")
            
            # Start camera preview
            self.start_camera_preview()
            
        except Exception as e:
            messagebox.showerror("Camera Error", f"Failed to initialize camera: {str(e)}")
        
    def start_camera_preview(self):
        """Start the camera preview thread"""
        if self.face_recognition is None:
            messagebox.showerror("Error", "Face recognition module not initialized")
            return
            
        try:
            # Try to initialize camera
            if not self.face_recognition.start_camera():
                messagebox.showerror("Camera Error", 
                    "Failed to initialize camera. Please check:\n"
                    "1. Camera permissions in System Settings\n"
                    "2. Camera is not in use by another application\n"
                    "3. Camera is properly connected")
                return
                
            # Test camera by reading a frame
            frame = self.face_recognition.get_frame()
            if frame is None:
                messagebox.showerror("Camera Error", 
                    "Camera initialized but failed to capture frame.\n"
                    "Please check camera connection and permissions.")
                self.face_recognition.stop_camera()
                return
                
            self.is_camera_active = True
            self.camera_thread = threading.Thread(target=self.update_camera_preview)
            self.camera_thread.daemon = True
            self.camera_thread.start()
            
        except Exception as e:
            messagebox.showerror("Camera Error", 
                f"Error initializing camera: {str(e)}\n"
                "Please check camera permissions and connection.")
            return
        
    def update_camera_preview(self):
        """Update the camera preview frame"""
        try:
            self.status_label.config(text="Ready")
            
            # Set lower resolution for preview to improve performance
            self.face_recognition.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.face_recognition.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            # Reduce frame rate for preview
            self.face_recognition.camera.set(cv2.CAP_PROP_FPS, 15)
            
            last_update = time.time()
            frame_count = 0
            fps_start_time = time.time()
            
            while self.is_camera_active:
                try:
                    current_time = time.time()
                    
                    # Only update every 66ms (approximately 15 fps)
                    if current_time - last_update < 0.066:
                        time.sleep(0.001)  # Short sleep to prevent CPU hogging
                        continue
                    
                    ret, frame = self.face_recognition.camera.read()
                    if ret and frame is not None:
                        # Convert frame to RGB for display
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        
                        # Resize for display (already at lower resolution)
                        frame_rgb = cv2.resize(frame_rgb, (CAMERA_WIDTH, CAMERA_HEIGHT))
                        
                        # Only detect faces every 3rd frame to improve performance
                        frame_count += 1
                        if frame_count % 3 == 0:
                            faces = self.face_recognition.detect_face(frame)
                            if faces:
                                for (x1, y1, x2, y2) in faces:
                                    # Scale coordinates to match the resized frame
                                    scale_x = CAMERA_WIDTH / frame.shape[1]
                                    scale_y = CAMERA_HEIGHT / frame.shape[0]
                                    x1_scaled = int(x1 * scale_x)
                                    y1_scaled = int(y1 * scale_y)
                                    x2_scaled = int(x2 * scale_x)
                                    y2_scaled = int(y2 * scale_y)
                                    
                                    # Draw a more prominent green box around the face
                                    # Outer thicker box for better visibility
                                    cv2.rectangle(frame_rgb, (x1_scaled, y1_scaled), (x2_scaled, y2_scaled), (0, 255, 0), 3)
                                    # Inner white box for contrast
                                    cv2.rectangle(frame_rgb, (x1_scaled+2, y1_scaled+2), (x2_scaled-2, y2_scaled-2), (255, 255, 255), 1)
                                    
                                    # Add "FACE DETECTED" label
                                    label_bg_width = 120
                                    label_bg_height = 20
                                    label_x = x1_scaled
                                    label_y = y1_scaled - 25  # Position above the face
                                    
                                    # If label would go off the top of the frame, put it below the face instead
                                    if label_y < 0:
                                        label_y = y2_scaled + 5
                                    
                                    # Draw label background
                                    cv2.rectangle(frame_rgb, (label_x, label_y), (label_x + label_bg_width, label_y + label_bg_height), (0, 200, 0), -1)
                                    # Draw label text
                                    cv2.putText(frame_rgb, "FACE DETECTED", (label_x + 5, label_y + 15), 
                                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
                        
                        # Convert to PhotoImage
                        try:
                            image = Image.fromarray(frame_rgb)
                            self.preview_frame = ImageTk.PhotoImage(image=image)
                            self.camera_frame.configure(image=self.preview_frame)
                        except Exception as e:
                            print(f"Error converting frame: {e}")
                            continue
                        
                        last_update = current_time
                    else:
                        time.sleep(0.1)  # Wait a bit if frame capture failed
                    
                    # Calculate and display FPS every second
                    if current_time - fps_start_time >= 1.0:
                        fps = frame_count / (current_time - fps_start_time)
                        self.status_label.config(text=f"FPS: {fps:.1f}")
                        frame_count = 0
                        fps_start_time = current_time
                    
                except Exception as e:
                    print(f"Error in preview: {e}")
                    time.sleep(0.1)
                    
        except Exception as e:
            self.status_label.config(text=f"Camera error: {str(e)}")
            messagebox.showerror("Error", f"Camera preview failed: {str(e)}")
            
    def start_registration(self):
        """Start the registration process"""
        if self.face_recognition is None:
            messagebox.showerror("Error", "Face recognition module not initialized")
            return
            
        self.status_label.config(text="Registration in progress...")
        self.progress_var.set(0)
        self.register_button.state(['disabled'])
        
        # Start registration in a separate thread
        thread = threading.Thread(target=self.registration_process)
        thread.daemon = True
        thread.start()
        
    def registration_process(self):
        """Handle the registration process"""
        # Create a comprehensive progress window
        progress_window = tk.Toplevel(self.root)
        progress_window.title("User Registration")
        progress_window.geometry("400x300")
        progress_window.transient(self.root)
        progress_window.grab_set()
        
        # Center the window
        progress_window.geometry("+%d+%d" % (
            self.root.winfo_rootx() + self.root.winfo_width()/2 - 200,
            self.root.winfo_rooty() + self.root.winfo_height()/2 - 150))
        
        # Create main frame
        main_frame = ttk.Frame(progress_window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Add title
        title_label = ttk.Label(main_frame, text="User Registration", font=("Arial", 14, "bold"))
        title_label.pack(pady=(0, 15))
        
        # Add progress bar with a more visible style
        progress_var = tk.DoubleVar()
        progress_bar = ttk.Progressbar(main_frame, length=350, mode='determinate', variable=progress_var)
        progress_bar.pack(pady=10, fill=tk.X)
        
        # Add percentage label
        percentage_label = ttk.Label(main_frame, text="0%", font=("Arial", 12))
        percentage_label.pack(pady=5)
        
        # Add status label
        status_label = ttk.Label(main_frame, text="Initializing registration...", wraplength=350)
        status_label.pack(pady=10)
        
        # Add detail label
        detail_label = ttk.Label(main_frame, text="", wraplength=350)
        detail_label.pack(pady=5)
        
        # Add cancel button
        cancel_button = ttk.Button(main_frame, text="Cancel", command=lambda: progress_window.destroy())
        cancel_button.pack(pady=15)
        
        # Function to update progress
        def update_progress(progress, status_text="", detail_text=""):
            if progress_window.winfo_exists():
                progress_var.set(progress)
                percentage_label.config(text=f"{int(progress)}%")
                if status_text:
                    status_label.config(text=status_text)
                if detail_text:
                    detail_label.config(text=detail_text)
                progress_window.update_idletasks()  # Force update
        
        # Pause camera preview if running
        was_preview_running = self.is_camera_active
        if was_preview_running:
            self.is_camera_active = False
        
        try:
            # Step 1: Get user name (10%)
            update_progress(0, "Step 1/4: Enter user information", "Please enter the user's name")
            
            # Get user name
            name_dialog = NameInputDialog(self.root)
            name = name_dialog.result
            
            if not name:
                progress_window.destroy()
                return
            
            # Step 2: Check if user exists (20%)
            update_progress(10, "Step 2/4: Verifying user", f"Checking if user '{name}' already exists")
            
            # Check if user name already exists
            existing_user = self.db.get_user_by_name(name)
            if existing_user:
                messagebox.showinfo("User Exists", 
                    f"User '{name}' is already registered in the system.\n" +
                    "Please use a different name.")
                progress_window.destroy()
                return
            
            # Step 3: Face capture (30-90%)
            update_progress(20, "Step 3/4: Capturing face images", 
                           "Look at the camera and move your head slightly to capture different angles")
            
            # Generate a unique user ID
            users = self.db.get_all_users()
            user_id = max([u['id'] for u in users], default=0) + 1
            
            # Define progress callback for face capture
            def capture_progress_callback(progress, info=None):
                if progress_window.winfo_exists():
                    # Scale progress from 20% to 90%
                    scaled_progress = 20 + (progress * 0.7)
                    current_angle = info.get('current_angle', '') if info else ""
                    captured_angles = info.get('captured_angles', []) if info else []
                    
                    # Update the UI with more detailed information
                    update_progress(scaled_progress, 
                                   f"Step 3/4: Capturing face images ({int(progress)}%)",
                                   f"Capturing {current_angle} angle\nCaptured: {', '.join(captured_angles)}")
                    
                    # Force update the window
                    progress_window.update_idletasks()
            
            # Register face with multiple images
            if not self.face_recognition.register_face_with_multiple_images(user_id, name, capture_progress_callback):
                raise Exception("Failed to register face. Please try again.")
            
            # Step 4: Saving user data (90-100%)
            update_progress(90, "Step 4/4: Saving user data", "Processing captured images and saving to database")
            
            # Get the first face image for database storage
            face_img = self.face_recognition.known_faces[-1][1] if self.face_recognition.known_faces else None
            
            if face_img is not None:
                # Save user data
                if self.db.add_user(name, face_img):
                    update_progress(100, "Registration Complete!", f"User {name} registered successfully!")
                    messagebox.showinfo("Success", 
                        f"User {name} registered successfully!\n" +
                        f"User ID: {user_id}\n" +
                        f"Captured multiple angles for better recognition")
                else:
                    raise Exception("Failed to save user data")
            else:
                raise Exception("No face image available for storage")
                
        except Exception as e:
            messagebox.showerror("Registration Error", str(e))
            progress_window.destroy()
            return
        finally:
            # Resume camera preview if it was running
            if was_preview_running:
                self.is_camera_active = True
                self.camera_thread = threading.Thread(target=self.update_camera_preview)
                self.camera_thread.daemon = True
                self.camera_thread.start()
            
            # Re-enable register button
            self.register_button.state(['!disabled'])
            self.status_label.config(text="Ready")
            
            # Close progress window after a short delay
            if progress_window.winfo_exists():
                progress_window.after(2000, progress_window.destroy)
            
    def start_attendance(self):
        """Start the attendance process"""
        if self.face_recognition is None:
            messagebox.showerror("Error", "Face recognition module not initialized")
            return
            
        if not self.current_event_id:
            messagebox.showerror("Error", "Please select an event first")
            return
            
        self.status_label.config(text="Taking attendance...")
        self.attendance_button.state(['disabled'])
        
        # Start attendance in a separate thread
        thread = threading.Thread(target=self.attendance_process)
        thread.daemon = True
        thread.start()
        
    def attendance_process(self):
        """Handle the attendance process"""
        try:
            ret, frame = self.face_recognition.camera.read()
            if ret and frame is not None:
                # Convert BGR to RGB for face recognition
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Use the advanced recognition system
                user_id, confidence = self.face_recognition.recognize_face(rgb_frame)
                
                if user_id is not None and confidence >= 0.6:  # Minimum confidence threshold
                    # Get user from database
                    users = self.db.get_all_users()
                    user = next((u for u in users if u['id'] == user_id), None)
                    
                    if user:
                        # Record attendance with current event
                        if self.db.record_attendance(user['id'], self.current_event_id):
                            # Get performance metrics
                            metrics = self.face_recognition.get_performance_metrics()
                            avg_time = metrics['avg_recognition_time']
                            
                            messagebox.showinfo("Success", 
                                f"Attendance recorded for {user['name']}\n" +
                                f"Event: {self.event_var.get()}\n" +
                                f"Confidence: {confidence:.2f}\n" +
                                f"Recognition Time: {avg_time:.3f}s")
                        else:
                            messagebox.showerror("Error", "Failed to record attendance")
                    else:
                        messagebox.showerror("Error", "User not found in database")
                else:
                    messagebox.showerror("Error", 
                        f"Face not recognized with sufficient confidence.\n" +
                        f"Best match confidence: {confidence:.2f}")
            else:
                messagebox.showerror("Error", "Failed to capture image for attendance")
                    
        except Exception as e:
            messagebox.showerror("Error", f"Attendance process failed: {str(e)}")
        finally:
            self.status_label.config(text="Ready")
            self.attendance_button.state(['!disabled'])
            
    def show_attendance(self):
        """Show attendance records"""
        records = self.db.get_attendance_records()
        
        # Create attendance window
        attendance_window = tk.Toplevel(self.root)
        attendance_window.title("Attendance Records")
        attendance_window.geometry("800x400")
        
        # Create treeview
        tree = ttk.Treeview(attendance_window, columns=("Name", "Event", "Time"), show="headings")
        tree.heading("Name", text="Name")
        tree.heading("Event", text="Event")
        tree.heading("Time", text="Time")
        tree.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        # Add records
        for record in records:
            tree.insert("", tk.END, values=(record['name'], record['event_name'], record['timestamp']))
            
    def show_admin_panel(self):
        """Show admin panel with user data"""
        admin_panel = AdminPanel(self.root, self.db)
        
    def on_closing(self):
        """Handle application closing"""
        self.is_camera_active = False
        if self.camera_thread:
            self.camera_thread.join(timeout=1.0)
        if self.face_recognition:
            self.face_recognition.stop_camera()
        self.db.close()
        self.root.destroy()
        
    def run(self):
        """Run the application"""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

if __name__ == "__main__":
    app = AttendanceSystem()
    app.run() 