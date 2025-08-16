#!/usr/bin/env python3
"""
Setup script for Shopify Insights Application
"""
import os
import sys
import subprocess
import platform

def check_python_version():
    if sys.version_info < (3, 8):
        print("Error: Python 3.8 or higher is required")
        sys.exit(1)
    print(f"Python version: {sys.version}")

def create_virtual_env():
    if not os.path.exists("venv"):
        print("Creating virtual environment...")
        subprocess.run([sys.executable, "-m", "venv", "venv"])
        print("Virtual environment created successfully")
    else:
        print("Virtual environment already exists")

def install_dependencies():
    print("Installing dependencies...")
    if platform.system() == "Windows":
        subprocess.run(["venv\\Scripts\\pip", "install", "-r", "requirements.txt"])
    else:
        subprocess.run(["venv/bin/pip", "install", "-r", "requirements.txt"])
    print("Dependencies installed successfully")

def create_env_file():
    if not os.path.exists(".env"):
        print("Creating .env file...")
        env_content = """# Database Configuration
DATABASE_URL=mysql://username:password@localhost:3306/shopify_insights
DB_HOST=localhost
DB_PORT=3306
DB_NAME=shopify_insights
DB_USER=username
DB_PASSWORD=password

# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here

# Application Configuration
APP_NAME=Shopify Insights Fetcher
DEBUG=True
LOG_LEVEL=INFO

# Scraping Configuration
SCRAPING_DELAY=2
MAX_RETRIES=3
REQUEST_TIMEOUT=30
USER_AGENT_ROTATION=True

# Browser Configuration
HEADLESS_BROWSER=True
BROWSER_TIMEOUT=30
"""
        with open(".env", "w") as f:
            f.write(env_content)
        print(".env file created successfully")
    else:
        print(".env file already exists")

def run_tests():
    print("Running basic tests...")
    if platform.system() == "Windows":
        subprocess.run(["venv\\Scripts\\python", "test_app.py"])
    else:
        subprocess.run(["venv/bin/python", "test_app.py"])

def main():
    print("Shopify Insights Application Setup")
    print("=" * 40)
    
    check_python_version()
    create_virtual_env()
    install_dependencies()
    create_env_file()
    run_tests()
    
    print("\nSetup completed successfully!")
    print("\nNext steps:")
    print("1. Update .env file with your database credentials")
    print("2. Set your OpenAI API key in .env file")
    print("3. Run the application: python run.py")
    print("4. Visit: http://localhost:8000/docs")

if __name__ == "__main__":
    main()
