import sys
import traceback

print("Importing PyQt5...")
from PyQt5.QtWidgets import QApplication
print("Imported PyQt5.")

print("Importing pymysql...")
import pymysql
from src.config.config import DB_CONFIG

print("Testing database connection (with PyQt5 loaded)...")
try:
    print(f"Connecting to {DB_CONFIG['host']}:{DB_CONFIG['port']}...")
    conn = pymysql.connect(**DB_CONFIG)
    print("Connection successful!")
    conn.close()
    print("Connection closed.")
except Exception as e:
    print(f"Connection failed: {e}")
    traceback.print_exc()
    sys.exit(1)

print("Test complete.")
