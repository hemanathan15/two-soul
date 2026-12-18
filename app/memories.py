import os
import secrets
import uuid
from datetime import date, datetime
from sqlalchemy import extract
from PIL import Image, ImageOps
from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename
from .extensions import db
from .forms import MemoryForm
from .models import Journal, Letter, Memory, MemoryMedia, MemoryShare, SpecialDay, User

bp = Blueprint("memories", __name__, url_prefix="/memories")
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif", "mp4", "webm", "mov"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def optimize_image(path):
    try:
        with Image.open(path) as image:
            image = ImageOps.contain(image, (1600, 1600))
            if image.mode not in {"RGB", "L"}:
                image = image.convert("RGB")
            image.save(path, quality=82, optimize=True)
            thumb = os.path.join(os.path.dirname(path), f"thumb_{os.path.basename(path)}")
            image.thumbnail((480, 480))
            image.save(thumb, quality=78, optimize=True)
    except (OSError, ValueError):
        return


def can_view(memory):
    if memory.owner_id == current_user.id:
        return True
    if memory.privacy == "public":
        return True
    return memory.privacy == "shared" and current_user in memory.shared_with


@bp.route("/")
@login_required
def index():
    date_filter = request.args.get("date")
    query = Memory.query.filter(
        (Memory.owner_id == current_user.id) |
        ((Memory.privacy == "shared") & Memory.shared_with.any(id=current_user.id))
    )
    if date_filter:
        try:
            day = datetime.strptime(date_filter, "%Y-%m-%d").date()
            query = query.filter(Memory.memory_date == day)
        except ValueError:
            flash("Invalid date filter.", "warning")
    pagination = query.order_by(Memory.memory_date.desc().nullslast()).paginate(
        page=request.args.get("page", 1, type=int), per_page=12, error_out=False)
    return render_template("memories/index.html", memories=pagination.items, pagination=pagination)


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    form = MemoryForm()
    if form.validate_on_submit():
        memory = Memory(owner_id=current_user.id, title=form.title.data.strip(),
                        description=form.description.data.strip(), memory_date=form.memory_date.data,
                        location=form.location.data.strip() if form.location.data else None,
                        privacy=form.privacy.data, favourite=form.favourite.data, category=form.category.data)
        if memory.privacy == "shared" and form.shared_emails.data:
            emails = {email.strip().lower() for email in form.shared_emails.data.split(",") if email.strip()}
            memory.shared_with.extend(User.query.filter(User.email.in_(emails)).all())
        db.session.add(memory)
        db.session.flush()
        file = form.media.data
        if file and file.filename:
            if not allowed_file(file.filename):
                db.session.rollback()
                flash("Unsupported media type.", "danger")
                return render_template("memories/form.html", form=form, memory=None)
            name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            path = os.path.join(current_app.config["UPLOAD_FOLDER"], name)
            file.save(path)
            if name.rsplit(".", 1)[1].lower() in {"jpg", "jpeg", "png", "webp"}:
                optimize_image(path)
            media_type = "video" if name.rsplit(".", 1)[1].lower() in {"mp4", "webm", "mov"} else "photo"
            memory.media_url = name
            memory.media_type = media_type
            db.session.add(MemoryMedia(memory_id=memory.id, filename=name, media_type=media_type))
        db.session.commit()
        flash("Memory added.", "success")
        return redirect(url_for("memories.index"))
    return render_template("memories/form.html", form=form, memory=None)


@bp.route("/<int:memory_id>")
@login_required
def detail(memory_id):
    memory = db.session.get(Memory, memory_id) or abort(404)
    if not can_view(memory):
        abort(403)
    return render_template("memories/detail.html", memory=memory)


@bp.route("/<int:memory_id>/edit", methods=["GET", "POST"])
@login_required
def edit(memory_id):
    memory = db.session.get(Memory, memory_id) or abort(404)
    if memory.owner_id != current_user.id:
        abort(403)
    form = MemoryForm(obj=memory)
    if form.validate_on_submit():
        memory.title = form.title.data.strip()
        memory.description = form.description.data.strip()
        memory.memory_date = form.memory_date.data
        memory.location = form.location.data.strip() if form.location.data else None
        memory.privacy = form.privacy.data
        memory.favourite = form.favourite.data
        memory.category = form.category.data
        memory.shared_with.clear()
        if memory.privacy == "shared" and form.shared_emails.data:
            emails = {email.strip().lower() for email in form.shared_emails.data.split(",") if email.strip()}
            memory.shared_with.extend(User.query.filter(User.email.in_(emails)).all())
        file = form.media.data
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Unsupported media type.", "danger")
                return render_template("memories/form.html", form=form, memory=memory)
            name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
            path = os.path.join(current_app.config["UPLOAD_FOLDER"], name)
            file.save(path)
            if name.rsplit(".", 1)[1].lower() in {"jpg", "jpeg", "png", "webp"}:
                optimize_image(path)
            media_type = "video" if name.rsplit(".", 1)[1].lower() in {"mp4", "webm", "mov"} else "photo"
            memory.media_url = name
            memory.media_type = media_type
            db.session.add(MemoryMedia(memory_id=memory.id, filename=name, media_type=media_type))
        db.session.commit()
        flash("Memory updated.", "success")
        return redirect(url_for("memories.detail", memory_id=memory.id))
    return render_template("memories/form.html", form=form, memory=memory)


@bp.route("/<int:memory_id>/delete", methods=["POST"])
@login_required
def delete(memory_id):
    memory = db.session.get(Memory, memory_id) or abort(404)
    if memory.owner_id != current_user.id:
        abort(403)
    for media in memory.media:
        path = os.path.join(current_app.config["UPLOAD_FOLDER"], media.filename)
        if os.path.isfile(path):
            os.remove(path)
    db.session.delete(memory)
    db.session.commit()
    flash("Memory deleted.", "success")
    return redirect(url_for("memories.index"))


@bp.route("/uploads/<filename>")
@login_required
def uploaded_file(filename):
    lookup = filename[6:] if filename.startswith("thumb_") else filename
    media = MemoryMedia.query.filter_by(filename=lookup).first_or_404()
    if filename.startswith("thumb_") and not os.path.isfile(os.path.join(current_app.config["UPLOAD_FOLDER"], filename)):
        filename = lookup
    if not can_view(media.memory):
        abort(403)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)


def memory_card(memory):
    media = memory.media[0] if memory.media else None
    category = memory.category or ("video" if (media and media.media_type == "video") else "photo" if media else "memory")
    filename = media.filename if media else memory.media_url
    return {"id": memory.id, "kind": "memory", "title": memory.title,
            "description": memory.description or "", "date": memory.memory_date,
            "category": category, "filename": filename, "media_type": media.media_type if media else memory.media_type,
            "favourite": memory.is_favourite}


@bp.route("/on-this-day")
@login_required
def on_this_day():
    selected = request.args.get("date")
    try:
        target = datetime.strptime(selected, "%Y-%m-%d").date() if selected else date.today()
    except ValueError:
        flash("Invalid date.", "danger")
        target = date.today()
    category = request.args.get("category", "all")
    year = request.args.get("year", type=int)

    memories = Memory.query.filter(
        Memory.owner_id == current_user.id,
        Memory.memory_date.isnot(None),
        extract("month", Memory.memory_date) == target.month,
        extract("day", Memory.memory_date) == target.day,
        extract("year", Memory.memory_date) < target.year
    ).order_by(Memory.memory_date.desc()).all()
    cards = [memory_card(m) for m in memories]

    letters = Letter.query.filter(Letter.user_id == current_user.id,
                                  extract("month", Letter.created_at) == target.month,
                                  extract("day", Letter.created_at) == target.day,
                                  extract("year", Letter.created_at) < target.year).order_by(Letter.created_at.desc()).all()
    cards.extend({"id": x.id, "kind": "letter", "title": x.title, "description": x.body,
                  "date": x.created_at.date(), "category": "letter", "filename": None,
                  "media_type": None, "favourite": False} for x in letters)

    journals = Journal.query.filter(Journal.user_id == current_user.id,
                                    extract("month", Journal.created_at) == target.month,
                                    extract("day", Journal.created_at) == target.day,
                                    extract("year", Journal.created_at) < target.year).order_by(Journal.created_at.desc()).all()
    cards.extend({"id": x.id, "kind": "journal", "title": x.title, "description": x.body,
                  "date": x.created_at.date(), "category": "note", "filename": None,
                  "media_type": None, "favourite": False} for x in journals)

    special = SpecialDay.query.filter(SpecialDay.user_id == current_user.id,
                                      extract("month", SpecialDay.day) == target.month,
                                      extract("day", SpecialDay.day) == target.day,
                                      extract("year", SpecialDay.day) < target.year).all()
    cards.extend({"id": x.id, "kind": "special", "title": x.title, "description": x.notes or "",
                  "date": x.day, "category": "note", "filename": None,
                  "media_type": None, "favourite": False} for x in special)

    if category != "all":
        cards = [c for c in cards if c["category"] == category]
    if year:
        cards = [c for c in cards if c["date"].year == year]
    cards.sort(key=lambda c: c["date"], reverse=True)
    return render_template("memories/on_this_day.html", cards=cards, target=target,
                           category=category, year=year)


@bp.route("/<int:memory_id>/detail", methods=["GET"])
@login_required
def memory_detail(memory_id):
    memory = db.session.get(Memory, memory_id) or abort(404)
    if memory.owner_id != current_user.id:
        abort(403)
    card = memory_card(memory)
    card["date"] = card["date"].isoformat()
    card["description"] = memory.description or ""
    card["location"] = memory.location or ""
    return jsonify(card)


@bp.route("/<int:memory_id>/favourite", methods=["POST"])
@login_required
def toggle_favourite(memory_id):
    memory = db.session.get(Memory, memory_id) or abort(404)
    if memory.owner_id != current_user.id:
        abort(403)
    memory.is_favourite = not memory.is_favourite
    db.session.commit()
    return {"favourite": memory.is_favourite}


@bp.route("/<int:memory_id>/share", methods=["POST"])
@login_required
def share_memory(memory_id):
    memory = db.session.get(Memory, memory_id) or abort(404)
    if memory.owner_id != current_user.id:
        abort(403)
    share = MemoryShare.query.filter_by(memory_id=memory.id, active=True).first()
    if not share:
        share = MemoryShare(memory_id=memory.id, token=secrets.token_urlsafe(32))
        db.session.add(share)
        db.session.commit()
    return {"url": url_for("memories.view_shared_memory", token=share.token, _external=True)}


@bp.route("/shared/<token>")
def view_shared_memory(token):
    share = MemoryShare.query.filter_by(token=token, active=True).first_or_404()
    if share.expires_at and share.expires_at <= datetime.utcnow():
        abort(404)
    return render_template("memories/shared.html", memory=share.memory)


@bp.route("/shared/<token>/media/<filename>")
def shared_media(token, filename):
    share = MemoryShare.query.filter_by(token=token, active=True).first_or_404()
    if share.expires_at and share.expires_at <= datetime.utcnow():
        abort(404)
    media = next((m for m in share.memory.media if m.filename == filename), None)
    if not media:
        abort(404)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)


@bp.route("/shared/<token>/download")
def download_shared_memory(token):
    share = MemoryShare.query.filter_by(token=token, active=True).first_or_404()
    if share.expires_at and share.expires_at <= datetime.utcnow():
        abort(404)
    media = share.memory.media[0] if share.memory.media else None
    if not media:
        abort(404)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], media.filename, as_attachment=True)
