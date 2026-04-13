from datetime import date, timedelta
from extensions import db
from app import create_app
from models import Booking, FishingActivity, Payment, User, FishingPond, FishType

app = create_app()

with app.app_context():
    # Get existing data
    customer = User.query.filter_by(username="khach1").first()
    owner_1 = User.query.filter_by(username="chuho1").first()
    owner_2 = User.query.filter_by(username="chuho2").first()
    ponds = FishingPond.query.all()
    fish_types = FishType.query.all()
    fish_type_map = {ft.name: ft for ft in fish_types}

    # Add more bookings
    booking4 = Booking(
        user=customer,
        pond=ponds[3],
        booking_date=date.today() + timedelta(days=7),
        start_time="08:00",
        slot_count=1,
        unit_price=ponds[3].price_per_slot,
        total_price=ponds[3].price_per_slot * 1,
        status="confirmed",
    )
    db.session.add(booking4)
    db.session.flush()

    db.session.add(
        Payment(
            booking=booking4,
            amount=booking4.total_price,
            method="cash",
            status="paid",
        )
    )

    booking5 = Booking(
        user=customer,
        pond=ponds[4],
        booking_date=date.today() + timedelta(days=10),
        start_time="10:00",
        slot_count=4,
        unit_price=ponds[4].price_per_slot,
        total_price=ponds[4].price_per_slot * 4,
        status="pending",
    )
    db.session.add(booking5)
    db.session.flush()

    db.session.add(
        Payment(
            booking=booking5,
            amount=booking5.total_price,
            method="cash",
            status="unpaid",
        )
    )

    # Add more fishing activities
    db.session.add_all(
        [
            FishingActivity(
                pond=ponds[3],
                fish_type=fish_type_map["Cá chép"],
                booking=booking4,
                customer_name="Phạm Văn Đức",
                activity_date=date.today() + timedelta(days=7),
                start_time="08:00",
                duration_hours=3,
                catch_weight=2.5,
                note="Buổi câu ngắn.",
            ),
            FishingActivity(
                pond=ponds[4],
                fish_type=fish_type_map["Cá mè"],
                customer_name="Hoàng Thị Lan",
                activity_date=date.today() - timedelta(days=3),
                start_time="07:00",
                duration_hours=4,
                catch_weight=3.2,
                note="Gia đình câu.",
            ),
            FishingActivity(
                pond=ponds[5],
                fish_type=fish_type_map["Cá trắm"],
                customer_name="Vũ Minh Tuấn",
                activity_date=date.today() - timedelta(days=4),
                start_time="06:30",
                duration_hours=5,
                catch_weight=4.0,
                note="Buổi câu nhóm.",
            ),
            FishingActivity(
                pond=ponds[6],
                fish_type=fish_type_map["Cá chép"],
                customer_name="Ngô Thị Hoa",
                activity_date=date.today() - timedelta(days=5),
                start_time="09:00",
                duration_hours=2,
                catch_weight=1.8,
                note="Khách vãng lai.",
            ),
        ]
    )

    db.session.commit()
    print("Đã thêm dữ liệu mẫu cho bookings và fishing activities.")
