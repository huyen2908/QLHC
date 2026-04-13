from datetime import datetime, timezone

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from forms import BookingForm, ReviewForm, SearchForm
from models import Booking, District, FishingPond, Payment, Review


main_bp = Blueprint("main", __name__)


@main_bp.app_context_processor
def inject_globals():
    return {"current_year": datetime.now(timezone.utc).year}


def _slot_capacity(pond):
    return min(pond.available_slots, pond.total_slots)


def _parse_minutes(time_value):
    cleaned = str(time_value or "").strip()
    hour, minute = cleaned.split(":", 1)
    return int(hour) * 60 + int(minute)


def _format_time(minutes_value):
    return f"{(minutes_value // 60) % 24:02d}:{minutes_value % 60:02d}"


def _requested_slot_times(start_time, duration_hours):
    start_minutes = _parse_minutes(start_time)
    return [_format_time(start_minutes + index * 60) for index in range(duration_hours)]


def _booking_occupies_slot(booking, slot_time):
    slot_minutes = _parse_minutes(slot_time)
    booking_start = _parse_minutes(booking.start_time)
    booking_end = booking_start + (booking.duration_hours or 1) * 60
    return booking_start <= slot_minutes < booking_end


def _slot_usage(pond_id, booking_date, slot_time, exclude_booking_id=None):
    confirmed_bookings = Booking.query.filter_by(
        pond_id=pond_id,
        booking_date=booking_date,
        status="confirmed",
    ).all()
    usage = 0
    for booking in confirmed_bookings:
        if exclude_booking_id is not None and booking.id == exclude_booking_id:
            continue
        if _booking_occupies_slot(booking, slot_time):
            usage += booking.slot_count
    return usage


def _remaining_slots(pond, booking_date, start_time, duration_hours, exclude_booking_id=None):
    slot_times = _requested_slot_times(start_time, duration_hours)
    remaining_by_slot = [
        _slot_capacity(pond) - _slot_usage(pond.id, booking_date, slot_time, exclude_booking_id=exclude_booking_id)
        for slot_time in slot_times
    ]
    return min(remaining_by_slot) if remaining_by_slot else _slot_capacity(pond)


def _build_time_slot_choices(pond):
    try:
        start_minutes = _parse_minutes(pond.open_time)
        end_minutes = _parse_minutes(pond.close_time)
    except (AttributeError, ValueError):
        fallback_slots = ["06:00", "06:30", "08:00", "10:00", "10:30", "12:00", "14:00", "16:00", "18:00"]
        return [(slot, slot) for slot in fallback_slots]

    if end_minutes <= start_minutes:
        end_minutes = start_minutes + 12 * 60

    choices = []
    current = start_minutes
    while current + 60 <= end_minutes:
        value = _format_time(current)
        choices.append((value, value))
        current += 30

    return choices or [("06:00", "06:00")]


def _is_valid_time_slot_for_pond(pond, start_time):
    try:
        start_minutes = _parse_minutes(start_time)
        open_minutes = _parse_minutes(pond.open_time)
        close_minutes = _parse_minutes(pond.close_time)
    except (AttributeError, IndexError, ValueError):
        return False
    return open_minutes <= start_minutes < close_minutes


def _can_finish_within_pond_hours(pond, start_time, duration_hours):
    try:
        start_minutes = _parse_minutes(start_time)
        close_minutes = _parse_minutes(pond.close_time)
    except (AttributeError, IndexError, ValueError):
        return False
    return start_minutes + duration_hours * 60 <= close_minutes


def _build_duration_choices(pond, start_time):
    if not start_time:
        return [(1, "1 giờ")]
    try:
        start_minutes = _parse_minutes(start_time)
        close_minutes = _parse_minutes(pond.close_time)
    except (AttributeError, IndexError, ValueError):
        return [(1, "1 giờ")]

    max_duration = max((close_minutes - start_minutes) // 60, 0)
    if max_duration < 1:
        return [(1, "1 giờ")]

    return [
        (hours, f"{hours} giờ")
        for hours in range(1, max_duration + 1)
    ]


@main_bp.route("/")
def index():
    featured_ponds = (
        FishingPond.query.filter_by(approved=True, featured=True)
        .order_by(FishingPond.created_at.desc())
        .limit(6)
        .all()
    )
    districts = District.query.order_by(District.name.asc()).all()
    featured_ponds_payload = [
        {
            "id": pond.id,
            "name": pond.name,
            "district": pond.district.name,
            "address": pond.address,
            "description": pond.description or "Chua co mo ta chi tiet.",
            "price_per_slot": pond.price_per_slot,
            "available_slots": pond.available_slots,
            "image": pond.primary_image,
            "detail_url": url_for("main.pond_detail", pond_id=pond.id),
        }
        for pond in featured_ponds
    ]
    return render_template(
        "main/index.html",
        featured_ponds=featured_ponds,
        featured_ponds_payload=featured_ponds_payload,
        districts=districts,
    )


@main_bp.route("/ponds")
def pond_list():
    form = SearchForm(request.args, meta={"csrf": False})
    form.district_id.choices = [(0, "Tat ca quan/huyen")] + [
        (district.id, district.name)
        for district in District.query.order_by(District.name.asc()).all()
    ]

    query = FishingPond.query.filter_by(approved=True)
    if form.name.data:
        query = query.filter(FishingPond.name.ilike(f"%{form.name.data.strip()}%"))
    if form.district_id.data:
        query = query.filter_by(district_id=form.district_id.data)
    if form.address.data:
        query = query.filter(FishingPond.address.ilike(f"%{form.address.data.strip()}%"))
    if form.fishing_type.data:
        query = query.filter(FishingPond.fishing_type.ilike(f"%{form.fishing_type.data.strip()}%"))
    if form.min_price.data is not None:
        query = query.filter(FishingPond.price_per_slot >= form.min_price.data)
    if form.max_price.data is not None:
        query = query.filter(FishingPond.price_per_slot <= form.max_price.data)

    ponds = query.order_by(FishingPond.featured.desc(), FishingPond.created_at.desc()).all()
    return render_template("main/pond_list.html", form=form, ponds=ponds)


@main_bp.route("/ponds/<int:pond_id>")
def pond_detail(pond_id):
    pond = FishingPond.query.get_or_404(pond_id)
    if not pond.approved and (not current_user.is_authenticated or current_user.id != pond.owner_id):
        flash("Ho cau nay chua duoc duyet.", "warning")
        return redirect(url_for("main.pond_list"))

    reviews = Review.query.filter_by(pond_id=pond.id).order_by(Review.created_at.desc()).all()

    form = None
    if current_user.is_authenticated and current_user.is_customer:
        form = ReviewForm()

    return render_template("main/pond_detail.html", pond=pond, reviews=reviews, form=form)


@main_bp.route("/ponds/<int:pond_id>/review", methods=["GET", "POST"])
@login_required
def submit_review(pond_id):
    if current_user.is_owner or current_user.is_admin:
        flash("Tai khoan nay khong co quyen danh gia.", "warning")
        return redirect(url_for("main.pond_detail", pond_id=pond_id))

    pond = FishingPond.query.get_or_404(pond_id)

    form = ReviewForm()
    if form.validate_on_submit():
        review = Review(
            user=current_user,
            pond=pond,
            rating=int(form.rating.data),
            comment=form.comment.data or "",
        )
        db.session.add(review)
        db.session.commit()
        flash("Danh gia cua ban da duoc dang thanh cong.", "success")
        return redirect(url_for("main.pond_detail", pond_id=pond_id))

    reviews = Review.query.filter_by(pond_id=pond.id).order_by(Review.created_at.desc()).all()
    return render_template("main/pond_detail.html", pond=pond, form=form, reviews=reviews)


@main_bp.route("/ponds/<int:pond_id>/book", methods=["GET", "POST"])
@login_required
def create_booking(pond_id):
    if current_user.is_owner or current_user.is_admin:
        flash("Tai khoan nay khong dung de dat cho nhu khach hang.", "warning")
        return redirect(url_for("main.pond_detail", pond_id=pond_id))

    pond = FishingPond.query.get_or_404(pond_id)
    if not pond.approved:
        flash("Ho cau chua san sang nhan dat cho.", "warning")
        return redirect(url_for("main.pond_detail", pond_id=pond_id))

    form = BookingForm()
    form.start_time.choices = _build_time_slot_choices(pond)
    selected_start_time = request.form.get("start_time") or (form.start_time.choices[0][0] if form.start_time.choices else "")
    form.duration_hours.choices = _build_duration_choices(pond, selected_start_time)
    if form.validate_on_submit():
        start_time = (form.start_time.data or "").strip()
        duration_hours = form.duration_hours.data

        if not _is_valid_time_slot_for_pond(pond, start_time):
            flash("Khung giờ này không hợp lệ với giờ mở cửa của hồ.", "warning")
            return render_template("main/booking.html", form=form, pond=pond)

        if not _can_finish_within_pond_hours(pond, start_time, duration_hours):
            flash("Khung giờ bạn chọn cộng với số tiếng câu đang vượt quá giờ đóng cửa của hồ. Bạn thử giảm số tiếng hoặc chọn giờ sớm hơn nhé.", "warning")
            return render_template("main/booking.html", form=form, pond=pond)

        remaining_slots = _remaining_slots(pond, form.booking_date.data, start_time, duration_hours)
        if form.slot_count.data > remaining_slots:
            flash("Trong khoảng thời gian bạn chọn đang có ít nhất một khung giờ không còn đủ chỗ. Bạn thử giảm số lượng chỗ, giảm số tiếng câu hoặc chọn giờ khác nhé.", "warning")
        else:
            total_price = pond.price_per_slot * form.slot_count.data * duration_hours
            booking = Booking(
                user=current_user,
                pond=pond,
                booking_date=form.booking_date.data,
                start_time=start_time,
                duration_hours=duration_hours,
                slot_count=form.slot_count.data,
                unit_price=pond.price_per_slot,
                total_price=total_price,
                status="pending",
                note=form.note.data,
            )
            payment = Payment(booking=booking, amount=total_price, method="cash", status="unpaid")
            db.session.add_all([booking, payment])
            db.session.commit()
            flash("Đã gửi yêu cầu đặt chỗ. Chủ hồ sẽ kiểm tra toàn bộ khung giờ bạn chọn trước khi xác nhận.", "success")
            return redirect(url_for("main.booking_history"))
    return render_template("main/booking.html", form=form, pond=pond)


@main_bp.route("/bookings")
@login_required
def booking_history():
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.created_at.desc()).all()
    return render_template("main/booking_history.html", bookings=bookings)


@main_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.user_id != current_user.id:
        flash("Ban khong co quyen thao tac voi don nay.", "danger")
        return redirect(url_for("main.booking_history"))

    if not booking.can_cancel:
        flash("Don dat cho khong con hop le de huy.", "warning")
        return redirect(url_for("main.booking_history"))

    if booking.status == "confirmed":
        booking.pond.available_slots = min(
            booking.pond.available_slots + booking.slot_count,
            booking.pond.total_slots,
        )
    booking.status = "cancelled"
    if booking.payment:
        booking.payment.status = "refunded"
    db.session.commit()
    flash("Da huy dat cho thanh cong.", "success")
    return redirect(url_for("main.booking_history"))
