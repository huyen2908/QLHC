from datetime import date, timedelta

from extensions import db
from models import (
    Booking,
    District,
    FishType,
    FishingPond,
    FishingActivity,
    Image,
    Payment,
    PondFishType,
    PondService,
    Review,
    Role,
    Service,
    User,
)


DISTRICTS = [
    "Ba Đình",
    "Hoàn Kiếm",
    "Đống Đa",
    "Hai Bà Trưng",
    "Cầu Giấy",
    "Thanh Xuân",
    "Hoàng Mai",
    "Long Biên",
    "Hà Đông",
    "Nam Từ Liêm",
    "Bắc Từ Liêm",
    "Tây Hồ",
    "Sóc Sơn",
    "Đông Anh",
    "Gia Lâm",
    "Thanh Trì",
    "Hoài Đức",
    "Quốc Oai",
    "Chương Mỹ",
    "Thường Tín",
    "Phú Xuyên",
    "Sơn Tây",
    "Ba Vì",
    "Mỹ Đức",
    "Ứng Hòa",
]

DEFAULT_FISH_TYPES = [
    ("Cá trắm", "Loại cá phổ biến tại hồ câu dịch vụ"),
    ("Cá mè", "Loại cá số lượng lớn, dễ gặp"),
    ("Cá rô phi", "Phù hợp câu giải trí"),
    ("Cá chép", "Loại cá được nhiều khách ưa chuộng"),
]


def seed_data():
    # Create all tables first
    db.create_all()

    if Role.query.first():
        existing_fish_names = {item.name for item in FishType.query.all()}
        missing_fish_types = [
            FishType(name=name, description=description)
            for name, description in DEFAULT_FISH_TYPES
            if name not in existing_fish_names
        ]
        if missing_fish_types:
            db.session.add_all(missing_fish_types)
            db.session.commit()
        return

    roles = {
        "admin": Role(name="admin", description="Quản trị hệ thống"),
        "owner": Role(name="owner", description="Chủ hồ câu"),
        "customer": Role(name="customer", description="Người đặt chỗ"),
    }
    db.session.add_all(roles.values())

    districts = [District(name=name, description=f"Khu vực {name}, Hà Nội") for name in DISTRICTS]
    db.session.add_all(districts)

    services = [
        Service(name="Cho thuê cần câu", description="Cho thuê cần câu theo giờ", default_price=50000),
        Service(name="Bán mồi cần câu", description="Mồi cần câu và phụ kiện", default_price=30000),
        Service(name="Đồ ăn uống", description="Phục vụ tại chỗ", default_price=80000),
        Service(name="Bãi gửi xe", description="Giữ xe máy và ô tô", default_price=10000),
    ]
    db.session.add_all(services)
    fish_types = [FishType(name=name, description=description) for name, description in DEFAULT_FISH_TYPES]
    db.session.add_all(fish_types)
    db.session.flush()

    admin = User(
         full_name="Quản Trị Viên",
         username="admin",
         email="admin@hocauhn.vn",
         phone="0900000000",
         role=roles["admin"],
    )
    admin.set_password("admin123")

    owner_1 = User(
        full_name="Nguyễn Văn Chủ Hồ",
        username="chuho1",
        email="owner1@hocauhn.vn",
        phone="0911111111",
        role=roles["owner"],
    )
    owner_1.set_password("owner123")

    owner_2 = User(
        full_name="Trần Thị Chủ Hồ",
        username="chuho2",
        email="owner2@hocauhn.vn",
        phone="0922222222",
        role=roles["owner"],
    )
    owner_2.set_password("owner123")

    customer = User(
        full_name="Lê Văn Người Dùng",
        username="khach1",
        email="user1@hocauhn.vn",
        phone="0933333333",
        role=roles["customer"],
    )
    customer.set_password("user123")

    db.session.add_all([admin,owner_1, owner_2, customer])
    db.session.flush()

    district_map = {district.name: district for district in districts}
    service_map = {service.name: service for service in services}
    fish_type_map = {fish_type.name: fish_type for fish_type in fish_types}

    ponds = [
        FishingPond(
            owner=owner_1,
            district=district_map["Cầu Giấy"],
            name="Hồ Câu Yên Hòa",
            address="Số 12 phố Yên Hòa, Cầu Giấy, Hà Nội",
            description="Không gian thoáng, phù hợp câu giải trí cuối tuần.",
            phone="0988000111",
            open_time="05:30",
            close_time="21:00",
            fishing_type="Câu đơn, câu dài",
            price_per_slot=150000,
            total_slots=40,
            available_slots=24,
            featured=True,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_1,
            district=district_map["Long Biên"],
            name="Hồ Câu Sinh Thái Long Biên",
            address="Ngõ 88 Việt Hùng, Long Biên, Hà Nội",
            description="Hồ câu gia đình có dịch vụ ăn uống và bãi đỗ xe.",
            phone="0988000222",
            open_time="06:00",
            close_time="22:00",
            fishing_type="Câu tự nhiên",
            price_per_slot=180000,
            total_slots=55,
            available_slots=37,
            featured=True,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_2,
            district=district_map["Hà Đông"],
            name="Hồ Câu Hà Đông Riverside",
            address="Đường Tố Hữu, Hà Đông, Hà Nội",
            description="Có khu câu thì đấu và khu dành cho người mới.",
            phone="0988000333",
            open_time="05:00",
            close_time="20:30",
            fishing_type="Câu dài, câu thì đấu",
            price_per_slot=200000,
            total_slots=60,
            available_slots=45,
            featured=False,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_2,
            district=district_map["Sóc Sơn"],
            name="Hồ Câu Sinh Thái Sóc Sơn",
            address="Xã Phú Minh, Sóc Sơn, Hà Nội",
            description="Hồ sinh thái với không gian yên tĩnh, gần khu vui chơi cuối tuần.",
            phone="0988000444",
            open_time="06:30",
            close_time="18:30",
            fishing_type="Câu thư giãn",
            price_per_slot=120000,
            total_slots=35,
            available_slots=35,
            featured=False,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_1,
            district=district_map["Thanh Xuân"],
            name="Hồ Câu Thanh Xuân",
            address="Phố Thanh Xuân Bắc, Thanh Xuân, Hà Nội",
            description="Hồ có dịch vụ hoàn chỉnh, gần trung tâm thành phố.",
            phone="0988000555",
            open_time="05:00",
            close_time="21:30",
            fishing_type="Câu đơn, câu dài",
            price_per_slot=160000,
            total_slots=50,
            available_slots=28,
            featured=True,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_2,
            district=district_map["Hoàng Mai"],
            name="Hồ Câu Hoàng Mai Paradise",
            address="Đường Nguyễn Xiển, Hoàng Mai, Hà Nội",
            description="Hồ lớn với nhiều loại cá, dịch vụ ăn uống đa dạng.",
            phone="0988000666",
            open_time="05:30",
            close_time="21:00",
            fishing_type="Câu tự nhiên",
            price_per_slot=175000,
            total_slots=65,
            available_slots=42,
            featured=True,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_1,
            district=district_map["Đống Đa"],
            name="Hồ Câu Đống Đa",
            address="Phố Nguyễn Chí Thanh, Đống Đa, Hà Nội",
            description="Hồ nhỏ xinh đẹp, thích hợp cho gia đình.",
            phone="0988000777",
            open_time="06:00",
            close_time="20:00",
            fishing_type="Câu thư giãn",
            price_per_slot=140000,
            total_slots=30,
            available_slots=18,
            featured=False,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_2,
            district=district_map["Tây Hồ"],
            name="Hồ Câu Tây Hồ Mekong",
            address="Đường Nguyễn Hữu Thọ, Tây Hồ, Hà Nội",
            description="Hồ sang trọng với phong cảnh đẹp, phục vụ VIP.",
            phone="0988000888",
            open_time="07:00",
            close_time="18:00",
            fishing_type="Câu cao cấp",
            price_per_slot=250000,
            total_slots=40,
            available_slots=25,
            featured=False,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_1,
            district=district_map["Nam Từ Liêm"],
            name="Hồ Câu Nam Từ Liêm",
            address="Đường Lê Quang Đạo, Nam Từ Liêm, Hà Nội",
            description="Hồ mới với tiện nghi hiện đại, gần khu đô thị.",
            phone="0988000999",
            open_time="05:30",
            close_time="21:00",
            fishing_type="Câu đơn",
            price_per_slot=155000,
            total_slots=45,
            available_slots=32,
            featured=False,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_2,
            district=district_map["Bắc Từ Liêm"],
            name="Hồ Câu Bắc Từ Liêm Xanh",
            address="Đường Phạm Văn Đồng, Bắc Từ Liêm, Hà Nội",
            description="Hồ có không gian xanh mát, phục vụ toàn ngày.",
            phone="0988001111",
            open_time="06:00",
            close_time="21:30",
            fishing_type="Câu tự nhiên",
            price_per_slot=165000,
            total_slots=50,
            available_slots=35,
            featured=True,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_1,
            district=district_map["Gia Lâm"],
            name="Hồ Câu Gia Lâm Mây",
            address="Xã Yên Thạch, Gia Lâm, Hà Nội",
            description="Hồ vừa và nhỏ, lý tưởng cho gia đình đầu tuần.",
            phone="0988001222",
            open_time="05:45",
            close_time="20:00",
            fishing_type="Câu thư giãn",
            price_per_slot=130000,
            total_slots=25,
            available_slots=15,
            featured=False,
            approved=True,
            status="open",
        ),
        FishingPond(
            owner=owner_2,
            district=district_map["Thanh Trì"],
            name="Hồ Câu Thanh Trì Thiên Đường",
            address="Xã Thạch Bằng, Thanh Trì, Hà Nội",
            description="Hồ lớn với cảnh đẹp, dịch vụ cao cấp.",
            phone="0988001333",
            open_time="06:00",
            close_time="21:00",
            fishing_type="Câu cao cấp",
            price_per_slot=200000,
            total_slots=55,
            available_slots=40,
            featured=True,
            approved=True,
            status="open",
        ),
    ]
    db.session.add_all(ponds)
    db.session.flush()

    db.session.add_all(
        [
            Image(pond=ponds[0], image_url="https://images.unsplash.com/photo-1493246507139-91e8fad9978e?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[1], image_url="https://images.unsplash.com/photo-1505142468610-359e7d316be0?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[2], image_url="https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[3], image_url="https://images.unsplash.com/photo-1472214103451-9374bd1c798e?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[4], image_url="https://images.unsplash.com/photo-1439405326854-014607f694d7?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[5], image_url="https://images.unsplash.com/photo-1505142468610-359e7d316be0?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[6], image_url="https://images.unsplash.com/photo-1439066615861-d1af74d74000?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[7], image_url="https://images.unsplash.com/photo-1470114716159-e389f8712fda?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[8], image_url="https://images.unsplash.com/photo-1493246507139-91e8fad9978e?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[9], image_url="https://images.unsplash.com/photo-1505142468610-359e7d316be0?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[10], image_url="https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1200&q=80", is_primary=True),
            Image(pond=ponds[11], image_url="https://images.unsplash.com/photo-1472214103451-9374bd1c798e?auto=format&fit=crop&w=1200&q=80", is_primary=True),
        ]
    )

    # db.session.add_all(
    #     [
    #         PondService(pond=ponds[0], service=service_map["Cho thuê cần câu"], custom_price=50000),
    #         PondService(pond=ponds[0], service=service_map["Bán mồi cần câu"], custom_price=30000),
    #         PondService(pond=ponds[0], service=service_map["Đồ ăn uống"], custom_price=100000),
    #         PondService(pond=ponds[1], service=service_map["Cho thuê cần câu"], custom_price=60000),
    #         PondService(pond=ponds[1], service=service_map["Bãi gửi xe"], custom_price=10000),
    #         PondService(pond=ponds[2], service=service_map["Bán mồi cần câu"], custom_price=35000),
    #         PondService(pond=ponds[2], service=service_map["Đồ ăn uống"], custom_price=90000),
    #         PondService(pond=ponds[2], service=service_map["Bãi gửi xe"], custom_price=15000),
    #         PondService(pond=ponds[3], service=service_map["Bán mồi cần câu"], custom_price=25000),
    #         PondService(pond=ponds[4], service=service_map["Cho thuê cần câu"], custom_price=55000),
    #         PondService(pond=ponds[4], service=service_map["Đồ ăn uống"], custom_price=80000),
    #         PondService(pond=ponds[5], service=service_map["Cho thuê cần câu"], custom_price=65000),
    #         PondService(pond=ponds[5], service=service_map["Bán mồi cần câu"], custom_price=40000),
    #         PondService(pond=ponds[6], service=service_map["Đồ ăn uống"], custom_price=70000),
    #         PondService(pond=ponds[7], service=service_map["Cho thuê cần câu"], custom_price=80000),
    #         PondService(pond=ponds[8], service=service_map["Bán mồi cần câu"], custom_price=32000),
    #         PondService(pond=ponds[9], service=service_map["Cho thuê cần câu"], custom_price=58000),
    #         PondService(pond=ponds[9], service=service_map["Đồ ăn uống"], custom_price=85000),
    #         PondService(pond=ponds[10], service=service_map["Bán mồi cần câu"], custom_price=28000),
    #         PondService(pond=ponds[10], service=service_map["Bãi gửi xe"], custom_price=12000),
    #         PondService(pond=ponds[11], service=service_map["Cho thuê cần câu"], custom_price=75000),
    #         PondService(pond=ponds[11], service=service_map["Đồ ăn uống"], custom_price=120000),
    #     ]
    # )
    db.session.add_all(
        [
            PondFishType(pond=ponds[0], fish_type=fish_type_map["Cá trắm"], quantity_estimate=120),
            PondFishType(pond=ponds[0], fish_type=fish_type_map["Cá mè"], quantity_estimate=90),
            PondFishType(pond=ponds[1], fish_type=fish_type_map["Cá rô phi"], quantity_estimate=150),
            PondFishType(pond=ponds[1], fish_type=fish_type_map["Cá chép"], quantity_estimate=70),
            PondFishType(pond=ponds[2], fish_type=fish_type_map["Cá trắm"], quantity_estimate=110),
            PondFishType(pond=ponds[2], fish_type=fish_type_map["Cá rô phi"], quantity_estimate=130),
            PondFishType(pond=ponds[3], fish_type=fish_type_map["Cá chép"], quantity_estimate=60),
            PondFishType(pond=ponds[4], fish_type=fish_type_map["Cá mè"], quantity_estimate=100),
            PondFishType(pond=ponds[5], fish_type=fish_type_map["Cá trắm"], quantity_estimate=140),
            PondFishType(pond=ponds[5], fish_type=fish_type_map["Cá rô phi"], quantity_estimate=160),
            PondFishType(pond=ponds[6], fish_type=fish_type_map["Cá chép"], quantity_estimate=80),
            PondFishType(pond=ponds[7], fish_type=fish_type_map["Cá mè"], quantity_estimate=120),
            PondFishType(pond=ponds[8], fish_type=fish_type_map["Cá trắm"], quantity_estimate=95),
            PondFishType(pond=ponds[9], fish_type=fish_type_map["Cá trắm"], quantity_estimate=130),
            PondFishType(pond=ponds[9], fish_type=fish_type_map["Cá rô phi"], quantity_estimate=110),
            PondFishType(pond=ponds[10], fish_type=fish_type_map["Cá chép"], quantity_estimate=75),
            PondFishType(pond=ponds[10], fish_type=fish_type_map["Cá mè"], quantity_estimate=85),
            PondFishType(pond=ponds[11], fish_type=fish_type_map["Cá trắm"], quantity_estimate=150),
            PondFishType(pond=ponds[11], fish_type=fish_type_map["Cá rô phi"], quantity_estimate=140),
        ]
    )

    booking = Booking(
        user=customer,
        pond=ponds[0],
        booking_date=date.today() + timedelta(days=3),
        start_time="07:00",
        slot_count=2,
        unit_price=ponds[0].price_per_slot,
        total_price=ponds[0].price_per_slot * 2,
        status="confirmed",
    )
    db.session.add(booking)
    db.session.flush()

    db.session.add(
        Payment(
            booking=booking,
            amount=booking.total_price,
            method="cash",
            status="paid",
        )
    )

    db.session.add_all(
        [
            Review(user=customer, pond=ponds[0], rating=5, comment="Hồ câu rất đẹp, dịch vụ tốt, sẽ quay lại lần sau!"),
            Review(user=customer, pond=ponds[0], rating=4, comment="Dịch vụ ổn, bãi gửi xe tiện lợi."),
        ]
    )
    db.session.add_all(
        [
            FishingActivity(
                pond=ponds[0],
                fish_type=fish_type_map["Cá trắm"],
                booking=booking,
                customer_name="Lê Văn Người Dùng",
                activity_date=date.today(),
                start_time="06:30",
                duration_hours=4,
                catch_weight=3.5,
                note="Buổi câu sáng cuối tuần.",
            ),
            FishingActivity(
                pond=ponds[0],
                fish_type=fish_type_map["Cá mè"],
                customer_name="Nguyễn Văn An",
                activity_date=date.today(),
                start_time="08:00",
                duration_hours=3,
                catch_weight=2.1,
                note="Khách quen của hồ.",
            ),
            FishingActivity(
                pond=ponds[2],
                fish_type=fish_type_map["Cá rô phi"],
                customer_name="Trần Minh Khoa",
                activity_date=date.today() - timedelta(days=1),
                start_time="07:15",
                duration_hours=5,
                catch_weight=4.2,
                note="Hoạt động nhóm 2 người.",
            ),
        ]
    )

    booking2 = Booking(
        user=customer,
        pond=ponds[1],
        booking_date=date.today() + timedelta(days=2),
        start_time="06:00",
        slot_count=3,
        unit_price=ponds[1].price_per_slot,
        total_price=ponds[1].price_per_slot * 3,
        status="confirmed",
    )
    db.session.add(booking2)
    db.session.flush()

    db.session.add(
        Payment(
            booking=booking2,
            amount=booking2.total_price,
            method="cash",
            status="paid",
        )
    )

    booking3 = Booking(
        user=customer,
        pond=ponds[2],
        booking_date=date.today() + timedelta(days=5),
        start_time="09:00",
        slot_count=2,
        unit_price=ponds[2].price_per_slot,
        total_price=ponds[2].price_per_slot * 2,
        status="confirmed",
    )
    db.session.add(booking3)
    db.session.flush()

    db.session.add(
        Payment(
            booking=booking3,
            amount=booking3.total_price,
            method="cash",
            status="paid",
        )
    )

    db.session.add_all(
        [
            FishingActivity(
                pond=ponds[1],
                fish_type=fish_type_map["Cá rô phi"],
                booking=booking2,
                customer_name="Lê Văn Người Dùng",
                activity_date=date.today() + timedelta(days=2),
                start_time="06:00",
                duration_hours=6,
                catch_weight=5.0,
                note="Buổi câu dài ngày.",
            ),
            FishingActivity(
                pond=ponds[1],
                fish_type=fish_type_map["Cá chép"],
                booking=booking2,
                customer_name="Nguyễn Thị Bình",
                activity_date=date.today() + timedelta(days=2),
                start_time="07:30",
                duration_hours=4,
                catch_weight=3.8,
                note="Khách mới.",
            ),
            FishingActivity(
                pond=ponds[2],
                fish_type=fish_type_map["Cá trắm"],
                booking=booking3,
                customer_name="Trần Minh Khoa",
                activity_date=date.today() + timedelta(days=5),
                start_time="09:00",
                duration_hours=5,
                catch_weight=4.5,
                note="Hoạt động cuối tuần.",
            ),
            FishingActivity(
                pond=ponds[3],
                fish_type=fish_type_map["Cá chép"],
                customer_name="Phạm Văn Đức",
                activity_date=date.today() - timedelta(days=2),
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
        ]
    )

    # ponds[0].available_slots -= booking.slot_count
    db.session.commit()
