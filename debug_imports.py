import sys
import traceback

try:
    print("Testing imports...")
    with open('debug.log', 'w') as f:
        f.write("Starting debug...\n")

        try:
            from flask import Flask
            f.write("Flask imported\n")
        except Exception as e:
            f.write(f"Flask import failed: {e}\n")
            traceback.print_exc(file=f)

        try:
            from config import Config
            f.write("Config imported\n")
        except Exception as e:
            f.write(f"Config import failed: {e}\n")
            traceback.print_exc(file=f)

        try:
            from extensions import db, login_manager
            f.write("Extensions imported\n")
        except Exception as e:
            f.write(f"Extensions import failed: {e}\n")
            traceback.print_exc(file=f)

        try:
            from routes.admin import admin_bp
            f.write("admin_bp imported\n")
        except Exception as e:
            f.write(f"admin_bp import failed: {e}\n")
            traceback.print_exc(file=f)

        try:
            from routes.auth import auth_bp
            f.write("auth_bp imported\n")
        except Exception as e:
            f.write(f"auth_bp import failed: {e}\n")
            traceback.print_exc(file=f)

        try:
            from routes.main import main_bp
            f.write("main_bp imported\n")
        except Exception as e:
            f.write(f"main_bp import failed: {e}\n")
            traceback.print_exc(file=f)

        try:
            from routes.owner import owner_bp
            f.write("owner_bp imported\n")
        except Exception as e:
            f.write(f"owner_bp import failed: {e}\n")
            traceback.print_exc(file=f)

        try:
            from seed import seed_data
            f.write("seed_data imported\n")
        except Exception as e:
            f.write(f"seed_data import failed: {e}\n")
            traceback.print_exc(file=f)

    print("Debug log written")

except Exception as e:
    print(f"Error: {e}")
    with open('debug.log', 'w') as f:
        traceback.print_exc(file=f)
