#!/usr/bin/env python3
"""
Setup script for FaceThree application.
Handles installation, database setup, and environment configuration.
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def check_python_version():
    """Check if Python version meets requirements"""
    if sys.version_info < (3, 8):
        print("Error: Python 3.8 or higher is required")
        sys.exit(1)

def create_directories():
    """Create necessary directories if they don't exist"""
    directories = [
        'data/cache',
        'data/models',
        'data/faces',
        'logs'
    ]
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)

def install_dependencies():
    """Install Python dependencies"""
    print("Installing dependencies...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

def setup_database():
    """Initialize the database"""
    print("Setting up database...")
    subprocess.check_call([sys.executable, "scripts/database_setup.py"])

def main():
    """Main setup function"""
    print("Starting FaceThree setup...")
    
    # Check Python version
    check_python_version()
    
    # Create directories
    create_directories()
    
    # Install dependencies
    install_dependencies()
    
    # Setup database
    setup_database()
    
    print("\nSetup completed successfully!")
    print("\nTo run the application:")
    if platform.system() == 'Darwin':  # macOS
        print("KMP_DUPLICATE_LIB_OK=TRUE python main.py")
    else:
        print("python main.py")

if __name__ == "__main__":
    main() 