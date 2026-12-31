import pymysql
from pymysql import Error
import cv2
import numpy as np
from src.config.config import DB_CONFIG
from datetime import datetime
from src.cache.cache_manager import CacheManager

class Database:
    def __init__(self):
        print("Database: Init started")
        self.connection = None
        print("Database: Initializing CacheManager")
        self.cache_manager = CacheManager()
        print("Database: Calling connect()")
        self.connect()
        print("Database: Calling create_tables()")
        self.create_tables()
        print("Database: Init finished")

    def connect(self):
        try:
            # pymysql uses 'cursorclass' to return dictionaries
            self.connection = pymysql.connect(
                **DB_CONFIG,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False
            )
            print("Successfully connected to MySQL database (pymysql)")
        except Error as e:
            print(f"Error connecting to MySQL database: {e}")
            raise # Re-raise to ensure we know if it fails

    def create_tables(self):
        try:
            # No need for dictionary=True here, it's set globally in connect
            # BUT for DDL we can use the default cursor, or just ignore the fact it returns dicts (doesn't matter for execute)
            cursor = self.connection.cursor()
            
            # Create users table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    face_image MEDIUMBLOB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_name (name),
                    INDEX idx_created_at (created_at)
                )
            """)
            
            # Ensure face_image column exists for older database versions
            try:
                cursor.execute("""
                    ALTER TABLE users ADD COLUMN face_image MEDIUMBLOB AFTER name
                """)
            except Error as e:
                # Error 1060: Duplicate column name
                if e.args[0] != 1060:
                    print(f"Warning checking users table schema: {e}")

            # Create face_encodings table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS face_encodings (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    encoding BLOB NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id)
                )
            """)

            # Create events table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    description TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_name (name),
                    INDEX idx_created_at (created_at)
                )
            """)

            # Create attendance table if it doesn't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS attendance (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    event_id INT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_event_id (event_id),
                    INDEX idx_timestamp (timestamp),
                    INDEX idx_user_timestamp (user_id, timestamp)
                )
            """)

            # Check if the unique constraint already exists
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.TABLE_CONSTRAINTS 
                WHERE CONSTRAINT_SCHEMA = DATABASE()
                AND CONSTRAINT_NAME = 'unique_attendance'
                AND TABLE_NAME = 'attendance'
            """)
            result = cursor.fetchone()
            # DictCursor returns dict, so access by key 'count' or use values() logic if query changes.
            # But wait, fetchone returns a DICT. So result['count'] or similar.
            # MySQL 'SELECT COUNT(*)' implies column name 'COUNT(*)' usually, but let's alias.
            # Aliased as 'count' above.
            constraint_exists = result['count'] > 0 if result else False
            
            # Add unique constraint if it doesn't exist
            if not constraint_exists:
                try:
                    # Create a function to extract date from timestamp if it doesn't exist
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS attendance_unique (
                            user_id INT NOT NULL,
                            event_id INT NOT NULL,
                            attendance_date DATE NOT NULL,
                            PRIMARY KEY (user_id, event_id, attendance_date)
                        )
                    """)
                    
                    # Create trigger to maintain uniqueness
                    cursor.execute("""
                        CREATE TRIGGER IF NOT EXISTS attendance_unique_check
                        BEFORE INSERT ON attendance
                        FOR EACH ROW
                        BEGIN
                            DECLARE existing INT;
                            SELECT COUNT(*) INTO existing
                            FROM attendance
                            WHERE user_id = NEW.user_id
                            AND event_id = NEW.event_id
                            AND DATE(timestamp) = DATE(NEW.timestamp);
                            
                            IF existing > 0 THEN
                                SIGNAL SQLSTATE '45000'
                                SET MESSAGE_TEXT = 'Duplicate attendance record';
                            END IF;
                        END
                    """)
                except Error as e:
                    print(f"Warning: Could not add unique constraint: {e}")
                    print("Will enforce uniqueness in application code")

            self.connection.commit()
            print("Database tables created successfully")
        except Error as e:
            print(f"Error creating tables: {e}")
        finally:
            cursor.close()

    def add_user(self, name, face_image):
        try:
            cursor = self.connection.cursor()
            # Convert image to binary data
            _, img_encoded = cv2.imencode('.jpg', face_image)
            binary_image = img_encoded.tobytes()
            
            query = "INSERT INTO users (name, face_image) VALUES (%s, %s)"
            cursor.execute(query, (name, binary_image))
            self.connection.commit()
            user_id = cursor.lastrowid
            
            # Invalidate users cache
            self.cache_manager.clear()  # Clear all cache as user list has changed
            return user_id
        except Error as e:
            print(f"Error adding user: {e}")
            return None
        finally:
            cursor.close()

    def get_all_users(self):
        # Try to get from cache first
        cached_users = self.cache_manager.get("all_users")
        if cached_users is not None:
            return cached_users

        cursor = None
        try:
            # Cursor is already DictCursor by connection default
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM users")
            users = cursor.fetchall()
            
            # Cache the results
            self.cache_manager.set("all_users", users)
            return users
        except Error as e:
            print(f"Error getting users: {e}")
            return []
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass

    def get_user(self, user_id):
        # Try to get from cache first
        cached_user = self.cache_manager.get_cached_user_profile(user_id)
        if cached_user is not None:
            return cached_user

        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
            user = cursor.fetchone()
            
            if user:
                # Cache the user profile
                self.cache_manager.cache_user_profile(user_id, user)
            return user
        except Error as e:
            print(f"Error getting user: {e}")
            return None
        finally:
            cursor.close()

    def add_event(self, name, description=""):
        try:
            cursor = self.connection.cursor()
            query = "INSERT INTO events (name, description) VALUES (%s, %s)"
            cursor.execute(query, (name, description))
            self.connection.commit()
            event_id = cursor.lastrowid
            
            # Invalidate events cache
            self.cache_manager.clear()
            return event_id
        except Error as e:
            print(f"Error adding event: {e}")
            return None
        finally:
            cursor.close()

    def get_all_events(self):
        # Try to get from cache first
        cached_events = self.cache_manager.get("all_events")
        if cached_events is not None:
            return cached_events

        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM events ORDER BY created_at DESC")
            events = cursor.fetchall()
            
            # Cache the results
            self.cache_manager.set("all_events", events)
            return events
        except Error as e:
            print(f"Error getting events: {e}")
            return []
        finally:
            cursor.close()

    def record_attendance(self, user_id, event_id):
        cursor = None
        try:
            cursor = self.connection.cursor()
            
            # Check if attendance already exists for today
            check_query = """
                SELECT id FROM attendance 
                WHERE user_id = %s AND event_id = %s 
                AND DATE(timestamp) = CURDATE()
            """
            cursor.execute(check_query, (user_id, event_id))
            existing = cursor.fetchone()
            
            if existing:
                return False  # User has already attended today
            
            # Record new attendance
            query = "INSERT INTO attendance (user_id, event_id) VALUES (%s, %s)"
            cursor.execute(query, (user_id, event_id))
            self.connection.commit()
            
            # Invalidate attendance cache for today
            today = datetime.now().strftime("%Y-%m-%d")
            self.cache_manager.invalidate_attendance_cache(today)
            return True
        except Error as e:
            print(f"Error recording attendance: {e}")
            return False
        finally:
            if cursor:
                try:
                    cursor.fetchall()  # Clear any unread results
                    cursor.close()
                except:
                    pass

    def delete_attendance(self, attendance_id):
        """Delete an attendance record by ID"""
        cursor = None
        try:
            cursor = self.connection.cursor()
            query = "DELETE FROM attendance WHERE id = %s"
            cursor.execute(query, (attendance_id,))
            self.connection.commit()
            
            # Invalidate attendance cache for today
            today = datetime.now().strftime("%Y-%m-%d")
            self.cache_manager.invalidate_attendance_cache(today)
            return True
        except Error as e:
            print(f"Error deleting attendance: {e}")
            return False
        finally:
            if cursor:
                try:
                    cursor.close()
                except:
                    pass  # Ignore errors when closing cursor

    def get_attendance_records(self, user_id=None, date=None, event_id=None):
        # For specific date queries, try cache first
        if date and not user_id and not event_id:
            cached_records = self.cache_manager.get_cached_attendance_records(date)
            if cached_records is not None:
                return cached_records

        cursor = None
        try:
            cursor = self.connection.cursor()
            query = """
                SELECT a.*, u.name, e.name as event_name
                FROM attendance a 
                JOIN users u ON a.user_id = u.id 
                JOIN events e ON a.event_id = e.id
                WHERE 1=1
            """
            params = []
            
            if user_id:
                query += " AND a.user_id = %s"
                params.append(user_id)
            if date:
                query += " AND DATE(a.timestamp) = %s"
                params.append(date)
            if event_id:
                query += " AND a.event_id = %s"
                params.append(event_id)
                
            query += " ORDER BY a.timestamp DESC"
            
            cursor.execute(query, tuple(params))
            records = cursor.fetchall()
            
            # Cache the results for date-specific queries
            if date and not user_id and not event_id:
                self.cache_manager.cache_attendance_records(date, records)
            
            return records
        except Error as e:
            print(f"Error getting attendance records: {e}")
            return []
        finally:
            if cursor:
                try:
                    cursor.fetchall()  # Clear any unread results
                    cursor.close()
                except:
                    pass

    def get_attendance_records_by_event(self, event_id):
        """Get attendance records for a specific event with user details"""
        cursor = self.connection.cursor()
        try:
            query = """
                SELECT a.user_id, u.name, a.event_id, e.name as event_name, a.timestamp
                FROM attendance a
                JOIN users u ON a.user_id = u.id
                JOIN events e ON a.event_id = e.id
                WHERE a.event_id = %s
                ORDER BY a.timestamp DESC
            """
            cursor.execute(query, (event_id,))
            return cursor.fetchall()
        finally:
            cursor.close()

    def delete_user(self, user_id):
        """Delete a user and all associated data"""
        cursor = None
        try:
            cursor = self.connection.cursor()
            
            # Delete attendance records first (due to foreign key constraint)
            cursor.execute("DELETE FROM attendance WHERE user_id = %s", (user_id,))
            
            # Delete user
            cursor.execute("DELETE FROM users WHERE id = %s", (user_id,))
            
            self.connection.commit()
            
            # Invalidate cache
            self.cache_manager.clear()
            return True
        except Error as e:
            print(f"Error deleting user: {e}")
            return False
        finally:
            if cursor:
                cursor.close()
            
    def delete_event(self, event_id):
        """Delete an event and all associated attendance records"""
        cursor = None
        try:
            cursor = self.connection.cursor()
            
            # Delete attendance records first (due to foreign key constraint)
            cursor.execute("DELETE FROM attendance WHERE event_id = %s", (event_id,))
            
            # Delete event
            cursor.execute("DELETE FROM events WHERE id = %s", (event_id,))
            
            self.connection.commit()
            
            # Invalidate cache
            self.cache_manager.clear()
            return True
        except Error as e:
            print(f"Error deleting event: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def close(self):
        # pymysql doesn't have is_connected(), just check if connection object exists and is open
        if self.connection and self.connection.open:
            self.connection.close()
            print("Database connection closed")

    def get_user_by_name(self, name):
        """Get a user by name"""
        cursor = self.connection.cursor()
        try:
            query = "SELECT * FROM users WHERE name = %s"
            cursor.execute(query, (name,))
            return cursor.fetchone()
        finally:
            cursor.close()

    def add_face_encoding(self, user_id, encoding):
        """Add a face encoding for a user"""
        try:
            cursor = self.connection.cursor()
            # Convert numpy array to bytes
            encoding_bytes = encoding.tobytes()
            
            # First, delete any existing encodings for this user
            cursor.execute("DELETE FROM face_encodings WHERE user_id = %s", (user_id,))
            
            # Insert new encoding
            query = "INSERT INTO face_encodings (user_id, encoding) VALUES (%s, %s)"
            cursor.execute(query, (user_id, encoding_bytes))
            self.connection.commit()
            
            # Clear cache
            self.cache_manager.clear()
            return True
        except Error as e:
            print(f"Error adding face encoding: {e}")
            return False
        finally:
            cursor.close()

    def get_face_encodings(self, user_id=None):
        """Get face encodings for a specific user or all users"""
        try:
            cursor = self.connection.cursor()
            if user_id is not None:
                cursor.execute("""
                    SELECT fe.*, u.name 
                    FROM face_encodings fe 
                    JOIN users u ON fe.user_id = u.id 
                    WHERE fe.user_id = %s
                """, (user_id,))
            else:
                cursor.execute("""
                    SELECT fe.*, u.name 
                    FROM face_encodings fe 
                    JOIN users u ON fe.user_id = u.id
                """)
            
            encodings = cursor.fetchall()
            
            # Convert bytes back to numpy arrays
            for encoding in encodings:
                encoding['encoding'] = np.frombuffer(encoding['encoding'], dtype=np.float32)
            
            return encodings
        except Error as e:
            print(f"Error getting face encodings: {e}")
            return []
        finally:
            cursor.close()

    def get_active_face_encodings(self):
        """Get all active face encodings with user information"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT fe.user_id, fe.encoding, u.name
                FROM face_encodings fe
                JOIN users u ON fe.user_id = u.id
            """)
            
            encodings = cursor.fetchall()
            
            # Convert bytes back to numpy arrays
            for encoding in encodings:
                encoding['encoding'] = np.frombuffer(encoding['encoding'], dtype=np.float32)
            
            return encodings
        except Error as e:
            print(f"Error getting active face encodings: {e}")
            return []
        finally:
            cursor.close()

    def get_event(self, event_id):
        """Get an event by ID"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT * FROM events WHERE id = %s", (event_id,))
            event = cursor.fetchone()
            return event
        except Error as e:
            print(f"Error getting event: {e}")
            return None
        finally:
            cursor.close()