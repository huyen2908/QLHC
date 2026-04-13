from datetime import datetime, timezone
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import extract, func

from extensions import db
from forms import FishingActivityForm, PondFishTypeForm, PondForm, PondServiceForm
from models import (
    Booking,
    District,
    FishType,
    FishingActivity,
    FishingPond,
    Image,
    PondFishType,
    PondService,
    Review,
    Service,
)


owner_bp = Blueprint("owner", __name__, url_prefix="/owner")


def owner_required(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_owner:
            abort(403)
        return view_func(*args, **kwargs)

    return wrapper


def _district_choices():
    return [(district.id, district.name) for district in District.query.order_by(District.name.asc()).all()]


def _service_choices():
    return [
        (service.id, f"{service.name} - {service.default_price:,.0f} VND")
        for service in Service.query.order_by(Service.name.asc()).all()
    ]


def _owner_pond_choices():
    ponds = FishingPond.query.filter_by(owner_id=current_user.id).order_by(FishingPond.name.asc()).all()
    return [(pond.id, pond.name) for pond in ponds]


def _fish_type_choices():
    fish_types = FishType.query.order_by(FishType.name.asc()).all()
    return [(fish_type.id, fish_type.name) for fish_type in fish_types]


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
    return [_format_time(start_minutes + index * 60) for index in range(duration_hours or 1)]


def _booking_occupies_slot(booking, slot_time):
    slot_minutes = _parse_minutes(slot_time)
    booking_start = _parse_minutes(booking.start_time)
    booking_end = booking_start + (booking.duration_hours or 1) * 60
    return booking_start <= slot_minutes < booking_end


def _slot_usage_for_booking(booking, slot_time, exclude_booking_id=None):
    confirmed_bookings = Booking.query.filter_by(
        pond_id=booking.pond_id,
        booking_date=booking.booking_date,
        status="confirmed",
    ).all()
    usage = 0
    for confirmed_booking in confirmed_bookings:
        if exclude_booking_id is not None and confirmed_booking.id == exclude_booking_id:
            continue
        if _booking_occupies_slot(confirmed_booking, slot_time):
            usage += confirmed_booking.slot_count
    return usage


def _remaining_slots_for_booking(booking, exclude_booking_id=None):
    slot_times = _requested_slot_times(booking.start_time, booking.duration_hours)
    remaining_by_slot = [
        _slot_capacity(booking.pond) - _slot_usage_for_booking(booking, slot_time, exclude_booking_id=exclude_booking_id)
        for slot_time in slot_times
    ]
    return min(remaining_by_slot) if remaining_by_slot else _slot_capacity(booking.pond)


def _reject_conflicting_pending_bookings(reference_booking):
    conflicted_bookings = (
        Booking.query.filter(
            Booking.id != reference_booking.id,
            Booking.pond_id == reference_booking.pond_id,
            Booking.booking_date == reference_booking.booking_date,
            Booking.status == "pending",
        )
        .order_by(Booking.created_at.asc())
        .all()
    )
    for pending_booking in conflicted_bookings:
        overlaps = any(
            slot_time in _requested_slot_times(reference_booking.start_time, reference_booking.duration_hours)
            for slot_time in _requested_slot_times(pending_booking.start_time, pending_booking.duration_hours)
        )
        if overlaps and pending_booking.slot_count > _remaining_slots_for_booking(pending_booking):
            pending_booking.status = "rejected_capacity"
            if pending_booking.payment and pending_booking.payment.status != "paid":
                pending_booking.payment.status = "cancelled"


@owner_bp.route("/dashboard")
@owner_required
def dashboard():
    ponds = FishingPond.query.filter_by(owner_id=current_user.id).all()
    pond_ids = [pond.id for pond in ponds]
    bookings = Booking.query.filter(Booking.pond_id.in_(pond_ids)).all() if pond_ids else []
    activities = FishingActivity.query.filter(FishingActivity.pond_id.in_(pond_ids)).all() if pond_ids else []
    pond_fish_rows = PondFishType.query.filter(PondFishType.pond_id.in_(pond_ids)).all() if pond_ids else []

    confirmed_bookings = [booking for booking in bookings if booking.status == "confirmed"]
    pending_bookings = [booking for booking in bookings if booking.status == "pending"]
    total_revenue = sum(booking.total_price for booking in confirmed_bookings)
    total_fish_types = len({row.fish_type_id for row in pond_fish_rows})

    fish_type_summary = {}
    for row in pond_fish_rows:
        fish_type_summary[row.fish_type.name] = fish_type_summary.get(row.fish_type.name, 0) + row.quantity_estimate

    pond_activity_summary = [
        {"pond_name": pond.name, "activity_count": len(pond.fishing_activities)}
        for pond in ponds
    ]

    current_year = datetime.now(timezone.utc).year
    monthly_rows = (
        db.session.query(extract("month", Booking.booking_date), func.sum(Booking.total_price))
        .filter(
            Booking.pond_id.in_(pond_ids),
            Booking.status == "confirmed",
            extract("year", Booking.booking_date) == current_year,
        )
        .group_by(extract("month", Booking.booking_date))
        .all()
        if pond_ids
        else []
    )
    monthly_revenue = {int(month): float(total or 0) for month, total in monthly_rows}

    return render_template(
        "owner/dashboard.html",
        ponds=ponds,
        bookings=bookings,
        activities=activities,
        pending_bookings=pending_bookings,
        total_revenue=total_revenue,
        total_fish_types=total_fish_types,
        fish_type_summary=fish_type_summary,
        pond_activity_summary=pond_activity_summary,
        monthly_revenue=monthly_revenue,
    )


@owner_bp.route("/ponds")
@owner_required
def pond_management():
    ponds = FishingPond.query.filter_by(owner_id=current_user.id).order_by(FishingPond.created_at.desc()).all()
    return render_template("owner/pond_management.html", ponds=ponds)


@owner_bp.route("/ponds/create", methods=["GET", "POST"])
@owner_required
def create_pond():
    form = PondForm()
    form.district_id.choices = _district_choices()
    if form.validate_on_submit():
        pond = FishingPond(
            owner=current_user,
            district_id=form.district_id.data,
            name=form.name.data,
            address=form.address.data,
            description=form.description.data,
            phone=form.phone.data,
            open_time=form.open_time.data,
            close_time=form.close_time.data,
            fishing_type=form.fishing_type.data,
            price_per_slot=form.price_per_slot.data,
            total_slots=form.total_slots.data,
            available_slots=min(form.available_slots.data, form.total_slots.data),
            featured=form.featured.data,
            approved=False,
            status="open",
        )
        db.session.add(pond)
        db.session.flush()
        if form.image_url.data:
            db.session.add(Image(pond=pond, image_url=form.image_url.data, is_primary=True))
        db.session.commit()
        flash("Đã tạo hồ câu mới. Hệ thống sẽ cần duyệt trước khi hiển thị.", "success")
        return redirect(url_for("owner.pond_management"))
    return render_template("owner/pond_form.html", form=form, title="Thêm hồ câu")


@owner_bp.route("/ponds/<int:pond_id>/edit", methods=["GET", "POST"])
@owner_required
def edit_pond(pond_id):
    pond = FishingPond.query.get_or_404(pond_id)
    if pond.owner_id != current_user.id:
        abort(403)

    form = PondForm(obj=pond)
    form.district_id.choices = _district_choices()
    if form.validate_on_submit():
        pond.district_id = form.district_id.data
        pond.name = form.name.data
        pond.address = form.address.data
        pond.description = form.description.data
        pond.phone = form.phone.data
        pond.open_time = form.open_time.data
        pond.close_time = form.close_time.data
        pond.fishing_type = form.fishing_type.data
        pond.price_per_slot = form.price_per_slot.data
        pond.total_slots = form.total_slots.data
        pond.available_slots = min(form.available_slots.data, form.total_slots.data)
        pond.featured = form.featured.data
        if form.image_url.data:
            primary = next((image for image in pond.images if image.is_primary), None)
            if primary:
                primary.image_url = form.image_url.data
            else:
                db.session.add(Image(pond=pond, image_url=form.image_url.data, is_primary=True))
        db.session.commit()
        flash("Cập nhật hồ câu thành công.", "success")
        return redirect(url_for("owner.pond_management"))

    primary = next((image for image in pond.images if image.is_primary), None)
    if primary:
        form.image_url.data = primary.image_url
    return render_template("owner/pond_form.html", form=form, title="Cập nhật hồ câu", pond=pond)


@owner_bp.route("/ponds/<int:pond_id>/delete", methods=["POST"])
@owner_required
def delete_pond(pond_id):
    pond = FishingPond.query.get_or_404(pond_id)
    if pond.owner_id != current_user.id:
        abort(403)
    db.session.delete(pond)
    db.session.commit()
    flash("Đã xóa hồ câu.", "info")
    return redirect(url_for("owner.pond_management"))


@owner_bp.route("/ponds/<int:pond_id>/services", methods=["GET", "POST"])
@owner_required
def manage_services(pond_id):
    pond = FishingPond.query.get_or_404(pond_id)
    if pond.owner_id != current_user.id:
        abort(403)

    form = PondServiceForm()
    form.service_ids.choices = _service_choices()
    if form.validate_on_submit():
        selected_ids = set(form.service_ids.data)
        current_ids = {item.service_id for item in pond.services}

        for item in list(pond.services):
            if item.service_id not in selected_ids:
                db.session.delete(item)

        for service_id in selected_ids - current_ids:
            service = Service.query.get(service_id)
            db.session.add(
                PondService(
                    pond=pond,
                    service=service,
                    custom_price=service.default_price,
                    is_available=True,
                )
            )
        db.session.commit()
        flash("Cập nhật dịch vụ đi kèm thành công.", "success")
        return redirect(url_for("owner.pond_management"))

    form.service_ids.data = [item.service_id for item in pond.services]
    return render_template("owner/service_form.html", form=form, pond=pond)


@owner_bp.route("/fish-types")
@owner_required
def fish_types():
    pond_ids = [pond.id for pond in FishingPond.query.filter_by(owner_id=current_user.id).all()]
    rows = (
        PondFishType.query.filter(PondFishType.pond_id.in_(pond_ids))
        .order_by(PondFishType.created_at.desc())
        .all()
        if pond_ids
        else []
    )
    return render_template("owner/fish_types.html", rows=rows)


@owner_bp.route("/fish-types/create", methods=["GET", "POST"])
@owner_required
def create_fish_type():
    form = PondFishTypeForm()
    form.pond_id.choices = _owner_pond_choices()
    form.fish_type_id.choices = _fish_type_choices()
    if not form.pond_id.choices:
        flash("Bạn cần tạo hồ câu trước khi thêm loại cá.", "warning")
        return redirect(url_for("owner.pond_management"))

    if form.validate_on_submit():
        pond = FishingPond.query.get_or_404(form.pond_id.data)
        if pond.owner_id != current_user.id:
            abort(403)
        existing_row = PondFishType.query.filter_by(
            pond_id=pond.id, fish_type_id=form.fish_type_id.data
        ).first()
        if existing_row:
            flash("Loại cá này đã tồn tại trong hồ câu đã chọn.", "warning")
        else:
            db.session.add(
                PondFishType(
                    pond_id=pond.id,
                    fish_type_id=form.fish_type_id.data,
                    quantity_estimate=form.quantity_estimate.data,
                    note=form.note.data,
                )
            )
            db.session.commit()
            flash("Đã thêm loại cá cho hồ câu.", "success")
            return redirect(url_for("owner.fish_types"))
    return render_template("owner/fish_type_form.html", form=form, title="Thêm loại cá")


@owner_bp.route("/fish-types/<int:row_id>/edit", methods=["GET", "POST"])
@owner_required
def edit_fish_type(row_id):
    row = PondFishType.query.get_or_404(row_id)
    if row.pond.owner_id != current_user.id:
        abort(403)

    form = PondFishTypeForm(obj=row)
    form.pond_id.choices = _owner_pond_choices()
    form.fish_type_id.choices = _fish_type_choices()
    if form.validate_on_submit():
        pond = FishingPond.query.get_or_404(form.pond_id.data)
        if pond.owner_id != current_user.id:
            abort(403)
        duplicate = (
            PondFishType.query.filter_by(pond_id=pond.id, fish_type_id=form.fish_type_id.data)
            .filter(PondFishType.id != row.id)
            .first()
        )
        if duplicate:
            flash("Loại cá này đã tồn tại trong hồ câu đã chọn.", "warning")
        else:
            row.pond_id = pond.id
            row.fish_type_id = form.fish_type_id.data
            row.quantity_estimate = form.quantity_estimate.data
            row.note = form.note.data
            db.session.commit()
            flash("Đã cập nhật loại cá.", "success")
            return redirect(url_for("owner.fish_types"))
    return render_template("owner/fish_type_form.html", form=form, title="Cập nhật loại cá")


@owner_bp.route("/fish-types/<int:row_id>/delete", methods=["POST"])
@owner_required
def delete_fish_type(row_id):
    row = PondFishType.query.get_or_404(row_id)
    if row.pond.owner_id != current_user.id:
        abort(403)
    db.session.delete(row)
    db.session.commit()
    flash("Đã xóa loại cá khỏi hồ câu.", "info")
    return redirect(url_for("owner.fish_types"))


@owner_bp.route("/activities")
@owner_required
def activities():
    pond_ids = [pond.id for pond in FishingPond.query.filter_by(owner_id=current_user.id).all()]
    items = (
        FishingActivity.query.filter(FishingActivity.pond_id.in_(pond_ids))
        .order_by(FishingActivity.activity_date.desc(), FishingActivity.created_at.desc())
        .all()
        if pond_ids
        else []
    )
    return render_template("owner/activities.html", activities=items)


@owner_bp.route("/activities/create", methods=["GET", "POST"])
@owner_required
def create_activity():
    form = FishingActivityForm()
    form.pond_id.choices = _owner_pond_choices()
    form.fish_type_id.choices = _fish_type_choices()
    if not form.pond_id.choices:
        flash("Bạn cần tạo hồ câu trước khi thêm hoạt động câu.", "warning")
        return redirect(url_for("owner.pond_management"))

    if form.validate_on_submit():
        pond = FishingPond.query.get_or_404(form.pond_id.data)
        if pond.owner_id != current_user.id:
            abort(403)
        db.session.add(
            FishingActivity(
                pond_id=pond.id,
                fish_type_id=form.fish_type_id.data,
                customer_name=form.customer_name.data,
                activity_date=form.activity_date.data,
                start_time=form.start_time.data,
                duration_hours=form.duration_hours.data,
                catch_weight=form.catch_weight.data or 0,
                note=form.note.data,
            )
        )
        db.session.commit()
        flash("Đã thêm hoạt ��ộng câu mới.", "success")
        return redirect(url_for("owner.activities"))
    return render_template("owner/activity_form.html", form=form, title="Thêm hoạt động câu")


@owner_bp.route("/activities/<int:activity_id>/edit", methods=["GET", "POST"])
@owner_required
def edit_activity(activity_id):
    activity = FishingActivity.query.get_or_404(activity_id)
    if activity.pond.owner_id != current_user.id:
        abort(403)

    form = FishingActivityForm(obj=activity)
    form.pond_id.choices = _owner_pond_choices()
    form.fish_type_id.choices = _fish_type_choices()
    if form.validate_on_submit():
        pond = FishingPond.query.get_or_404(form.pond_id.data)
        if pond.owner_id != current_user.id:
            abort(403)
        activity.pond_id = pond.id
        activity.fish_type_id = form.fish_type_id.data
        activity.customer_name = form.customer_name.data
        activity.activity_date = form.activity_date.data
        activity.start_time = form.start_time.data
        activity.duration_hours = form.duration_hours.data
        activity.catch_weight = form.catch_weight.data or 0
        activity.note = form.note.data
        db.session.commit()
        flash("Đã cập nhật hoạt động câu.", "success")
        return redirect(url_for("owner.activities"))
    return render_template("owner/activity_form.html", form=form, title="Cập nhật hoạt động câu")


@owner_bp.route("/activities/<int:activity_id>/delete", methods=["POST"])
@owner_required
def delete_activity(activity_id):
    activity = FishingActivity.query.get_or_404(activity_id)
    if activity.pond.owner_id != current_user.id:
        abort(403)
    db.session.delete(activity)
    db.session.commit()
    flash("Đã xóa hoạt động câu.", "info")
    return redirect(url_for("owner.activities"))


@owner_bp.route("/bookings")
@owner_required
def bookings():
    owner_bookings = (
        Booking.query.join(FishingPond)
        .filter(FishingPond.owner_id == current_user.id)
        .order_by(Booking.booking_date.desc(), Booking.created_at.desc())
        .all()
    )
    return render_template("owner/bookings.html", bookings=owner_bookings)


@owner_bp.route("/bookings/<int:booking_id>/confirm", methods=["POST"])
@owner_required
def confirm_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.pond.owner_id != current_user.id:
        abort(403)
    if booking.status != "pending":
        flash("Đơn đặt chỗ này không còn ở trạng thái chờ xác nhận.", "warning")
        return redirect(url_for("owner.bookings"))
    remaining_slots = _remaining_slots_for_booking(booking, exclude_booking_id=booking.id)
    if booking.slot_count > remaining_slots:
        booking.status = "rejected_capacity"
        if booking.payment and booking.payment.status != "paid":
            booking.payment.status = "cancelled"
        db.session.commit()
        flash("Không thể xác nhận đơn vì khung giờ này không còn đủ chỗ. Đơn đã được từ chối.", "warning")
        return redirect(url_for("owner.bookings"))
    booking.pond.available_slots = max(booking.pond.available_slots - booking.slot_count, 0)
    booking.status = "confirmed"
    booking.confirmed_at = datetime.now(timezone.utc)
    if booking.payment:
        booking.payment.status = "paid"
        booking.payment.paid_at = datetime.now(timezone.utc)
    _reject_conflicting_pending_bookings(booking)
    db.session.commit()
    flash("Đã xác nhận đơn đặt chỗ.", "success")
    return redirect(url_for("owner.bookings"))


@owner_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@owner_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.pond.owner_id != current_user.id:
        abort(403)
    if booking.status == "confirmed":
        booking.pond.available_slots = min(
            booking.pond.available_slots + booking.slot_count,
            booking.pond.total_slots,
        )
    booking.status = "owner_cancelled"
    if booking.payment:
        booking.payment.status = "refunded"
    db.session.commit()
    flash("Đã hủy đơn đặt chỗ.", "warning")
    return redirect(url_for("owner.bookings"))


@owner_bp.route("/reviews")
@owner_required
def reviews():
    pond_ids = [pond.id for pond in FishingPond.query.filter_by(owner_id=current_user.id).all()]
    reviews = (
        Review.query.filter(Review.pond_id.in_(pond_ids))
        .order_by(Review.created_at.desc())
        .all()
        if pond_ids
        else []
    )
    return render_template("owner/reviews.html", reviews=reviews)



@owner_bp.route("/statistics")
@owner_required
def statistics():
    from datetime import datetime, timedelta

    date_from = request.args.get('date_from', (datetime.now() - timedelta(days=30)).date().isoformat())
    date_to = request.args.get('date_to', datetime.now().date().isoformat())
    group_by = request.args.get('group_by', 'month')

    date_from = datetime.fromisoformat(date_from).date()
    date_to = datetime.fromisoformat(date_to).date()

    pond_ids = [pond.id for pond in FishingPond.query.filter_by(owner_id=current_user.id).all()]

    # Total bookings
    total_bookings = Booking.query.filter(
        Booking.pond_id.in_(pond_ids),
        Booking.booking_date >= date_from,
        Booking.booking_date <= date_to
    ).count() if pond_ids else 0

    # Total hours
    total_hours = db.session.query(db.func.sum(FishingActivity.duration_hours)).filter(
        FishingActivity.pond_id.in_(pond_ids),
        FishingActivity.activity_date >= date_from,
        FishingActivity.activity_date <= date_to
    ).scalar() or 0

    # Total reviews
    total_reviews = Review.query.filter(
        Review.pond_id.in_(pond_ids),
        Review.created_at >= datetime.combine(date_from, datetime.min.time()),
        Review.created_at <= datetime.combine(date_to, datetime.max.time())
    ).count() if pond_ids else 0

    # Total revenue
    total_revenue = db.session.query(db.func.sum(Booking.total_price)).filter(
        Booking.pond_id.in_(pond_ids),
        Booking.status == 'confirmed',
        Booking.booking_date >= date_from,
        Booking.booking_date <= date_to
    ).scalar() or 0

    # Top ponds
    top_ponds = []
    if pond_ids:
        pond_revenues = db.session.query(
            FishingPond.name,
            db.func.sum(Booking.total_price).label('revenue')
        ).join(Booking).filter(
            Booking.pond_id.in_(pond_ids),
            Booking.status == 'confirmed',
            Booking.booking_date >= date_from,
            Booking.booking_date <= date_to
        ).group_by(FishingPond.id).order_by(db.desc('revenue')).limit(5).all()
        top_ponds = [{'name': name, 'revenue': revenue or 0} for name, revenue in pond_revenues]

    # Grouped data for chart
    grouped_labels = []
    grouped_values = []

    if pond_ids:
        if group_by == 'day':
            query = db.session.query(
                Booking.booking_date.label('date'),
                func.sum(Booking.total_price).label('revenue')
            ).filter(
                Booking.pond_id.in_(pond_ids),
                Booking.status == 'confirmed',
                Booking.booking_date >= date_from,
                Booking.booking_date <= date_to
            ).group_by(Booking.booking_date).order_by(Booking.booking_date)
        elif group_by == 'week':
            query = db.session.query(
                func.date_trunc('week', Booking.booking_date).label('date'),
                func.sum(Booking.total_price).label('revenue')
            ).filter(
                Booking.pond_id.in_(pond_ids),
                Booking.status == 'confirmed',
                Booking.booking_date >= date_from,
                Booking.booking_date <= date_to
            ).group_by(func.date_trunc('week', Booking.booking_date)).order_by(func.date_trunc('week', Booking.booking_date))
        elif group_by == 'month':
            query = db.session.query(
                extract('year', Booking.booking_date).label('year'),
                extract('month', Booking.booking_date).label('month'),
                func.sum(Booking.total_price).label('revenue')
            ).filter(
                Booking.pond_id.in_(pond_ids),
                Booking.status == 'confirmed',
                Booking.booking_date >= date_from,
                Booking.booking_date <= date_to
            ).group_by(extract('year', Booking.booking_date), extract('month', Booking.booking_date)).order_by(extract('year', Booking.booking_date), extract('month', Booking.booking_date))
        elif group_by == 'year':
            query = db.session.query(
                extract('year', Booking.booking_date).label('year'),
                func.sum(Booking.total_price).label('revenue')
            ).filter(
                Booking.pond_id.in_(pond_ids),
                Booking.status == 'confirmed',
                Booking.booking_date >= date_from,
                Booking.booking_date <= date_to
            ).group_by(extract('year', Booking.booking_date)).order_by(extract('year', Booking.booking_date))

        results = query.all()

        for result in results:
            if group_by == 'day':
                label = result.date.strftime('%d/%m/%Y')
                value = float(result.revenue or 0)
            elif group_by == 'week':
                label = f"Tuần {result.date.strftime('%W/%Y')}"
                value = float(result.revenue or 0)
            elif group_by == 'month':
                label = f"{int(result.month)}/{int(result.year)}"
                value = float(result.revenue or 0)
            elif group_by == 'year':
                label = str(int(result.year))
                value = float(result.revenue or 0)
            grouped_labels.append(label)
            grouped_values.append(value)

    return render_template("owner/statistics.html",
                          date_from=date_from,
                          date_to=date_to,
                          group_by=group_by,
                          total_bookings=total_bookings,
                          total_hours=total_hours,
                          total_reviews=total_reviews,
                          total_revenue=total_revenue,
                          top_ponds=top_ponds,
                          grouped_labels=grouped_labels,
                          grouped_values=grouped_values)

