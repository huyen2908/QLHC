import os
import sys

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

try:
    db_path = os.path.join('instance', 'fishing_ponds.db')
    if os.path.exists(db_path):
        os.remove(db_path)
        print("Database file deleted successfully")
    else:
        print("Database file does not exist")
except Exception as e:
    print(f"Error deleting database: {e}")
