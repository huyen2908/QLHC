from app import create_app
from models import User, Role
from extensions import db

app = create_app()

with app.app_context():
    # Check if admin exists
    admin = User.query.filter_by(username='admin').first()
    if admin:
        print("Admin already exists")
    else:
        # Check if role admin exists
        role_admin = Role.query.filter_by(name='admin').first()
        if not role_admin:
            role_admin = Role(name='admin', description='Quản trị hệ thống')
            db.session.add(role_admin)
            db.session.commit()
        
        admin = User(
            full_name="Quản Trị Viên",
            username="admin",
            email="admin@hocauhn.vn",
            phone="0900000000",
            role=role_admin,
        )
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print("Admin created")
