#!/usr/bin/env python3
"""
One-click setup script for FaceThree application.
This script handles the complete setup process including:
- Virtual environment creation
- Dependencies installation (including platform-specific packages)
- Database setup
- Directory structure creation
- System configuration
"""

import os
import sys
import subprocess
import platform
import venv
import shutil
from pathlib import Path

def print_step(message):
    """Print a formatted step message"""
    print(f"\n{'='*50}")
    print(f"STEP: {message}")
    print(f"{'='*50}\n")

def run_command(command, shell=True):
    """Run a command and handle errors"""
    try:
        subprocess.run(command, shell=shell, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error executing command: {command}")
        print(f"Error details: {e}")
        sys.exit(1)

def create_virtual_environment():
    """Create and activate virtual environment"""
    print_step("Creating Virtual Environment")
    
    venv_path = Path("venv")
    if venv_path.exists():
        print("Virtual environment already exists. Skipping creation.")
    else:
        print("Creating new virtual environment...")
        venv.create(venv_path, with_pip=True)
    
    # Determine the activation script path
    if platform.system() == "Windows":
        activate_script = venv_path / "Scripts" / "activate"
    else:
        activate_script = venv_path / "bin" / "activate"
    
    return str(activate_script)

def install_dependencies(activate_script):
    """Install required Python packages"""
    print_step("Installing Dependencies")
    
    # Determine python path
    if platform.system() == "Windows":
        python_path = "venv\\Scripts\\python"
    else:
        python_path = "venv/bin/python"
    
    # Check if we have a local wheels directory
    wheels_dir = Path("wheels")
    if wheels_dir.exists():
        print("Using local wheel packages...")
        # Install from local wheels
        for wheel_file in wheels_dir.glob("*.whl"):
            print(f"Installing {wheel_file.name}...")
            run_command(f'"{python_path}" -m pip install "{wheel_file}"')
    else:
        # Upgrade build tools first
        print("Upgrading build tools...")
        run_command(f'"{python_path}" -m pip install --upgrade pip setuptools wheel')

        # Install dependencies from requirements
        print("Installing required packages from requirements.txt...")
        run_command(f'"{python_path}" -m pip install -r requirements.txt')
    
    # Install additional system-specific packages
    if platform.system() == "Darwin":  # macOS
        print("Installing macOS-specific packages...")
        run_command(f'"{python_path}" -m pip install psutil')
        
        # Check for Apple Silicon
        if platform.machine() == "arm64":
            print("Detected Apple Silicon. Setting up Metal support...")
            run_command(f'"{python_path}" -m pip install torch torchvision --extra-index-url https://download.pytorch.org/whl/cpu')
    


def create_directories():
    """Create necessary directories"""
    print_step("Creating Directory Structure")
    
    directories = [
        'data/cache',
        'data/models',
        'data/faces',
        'logs',
        'src/core',
        'src/database',
        'src/face_recognition',
        'src/ui/dialogs',
        'src/utils',
        'tests',
        'docs/api',
        'docs/user_guide',
        'scripts'
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"Created directory: {directory}")

def setup_database():
    """Initialize the database"""
    print_step("Setting up Database")
    
    # Determine Python path
    if platform.system() == "Windows":
        python_path = "venv\\Scripts\\python"
    else:
        python_path = "venv/bin/python"
    
    # Run database setup script
    print("Initializing database...")
    run_command(f'"{python_path}" scripts/database_setup.py')

def create_run_script():
    """Create platform-specific run script"""
    print_step("Creating Run Script")
    
    if platform.system() == "Windows":
        # Create batch file for Windows
        with open("run_facethree.bat", "w") as f:
            f.write("@echo off\n")
            f.write('cd /d "%~dp0"\n')
            f.write("echo Starting FaceThree...\n")
            f.write('if exist "venv\\Scripts\\python.exe" (\n')
            f.write('    "venv\\Scripts\\python.exe" main.py\n')
            f.write(") else (\n")
            f.write("    python main.py\n")
            f.write(")\n")
            f.write("pause\n")
        os.chmod("run_facethree.bat", 0o755)
    else:
        # Create shell script for Unix-like systems
        with open("run_facethree.sh", "w") as f:
            f.write("#!/bin/bash\n")
            f.write("echo 'Starting FaceThree...'\n")
            f.write("source venv/bin/activate\n")
            if platform.system() == "Darwin":  # macOS
                f.write("KMP_DUPLICATE_LIB_OK=TRUE ")
            f.write("python main.py\n")
        os.chmod("run_facethree.sh", 0o755)

def create_installer():
    """Create platform-specific installer"""
    print_step("Creating Installer")
    
    if platform.system() == "Windows":
        # Create a simple Windows installer batch file
        with open("install_facethree.bat", "w") as f:
            f.write("@echo off\n")
            f.write("echo Installing FaceThree...\n")
            f.write("python setup.py\n")
            f.write("echo Installation complete!\n")
            f.write("echo You can now run FaceThree by double-clicking run_facethree.bat\n")
            f.write("pause\n")
        os.chmod("install_facethree.bat", 0o755)
    else:
        # Create a simple macOS/Linux installer script
        with open("install_facethree.sh", "w") as f:
            f.write("#!/bin/bash\n")
            f.write("echo 'Installing FaceThree...'\n")
            f.write("python3 setup.py\n")
            f.write("echo 'Installation complete!'\n")
            f.write("echo 'You can now run FaceThree by executing ./run_facethree.sh'\n")
        os.chmod("install_facethree.sh", 0o755)

def main():
    """Main setup function"""
    print("Starting FaceThree setup...")
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("Error: Python 3.8 or higher is required")
        sys.exit(1)
    
    # Create virtual environment
    activate_script = create_virtual_environment()
    
    # Install dependencies
    install_dependencies(activate_script)
    
    # Create directories
    create_directories()
    
    # Setup database
    setup_database()
    
    # Create run script
    create_run_script()
    
    # Create installer
    create_installer()
    
    print("\nSetup completed successfully!")
    print("\nTo run the application:")
    if platform.system() == "Windows":
        print("Double-click run_facethree.bat")
    else:
        print("./run_facethree.sh")
    
    print("\nFor new installations, users can run:")
    if platform.system() == "Windows":
        print("Double-click install_facethree.bat")
    else:
        print("./install_facethree.sh")

if __name__ == "__main__":
    main() 