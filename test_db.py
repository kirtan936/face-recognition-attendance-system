import sys
import traceback
import pymysql
from src.config.config import DB_CONFIG

print("Testing database connection...")
print(f"Python version: {sys.version}")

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
