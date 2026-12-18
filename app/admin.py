import os
import re
import secrets
import uuid
from datetime import datetime
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from werkzeug.utils import secure_filename
from PIL import Image, ImageOps
from .auth import admin_required
from .extensions import db
from .forms import LoginForm, PageForm
from .models import Enquiry, Memory, SharedLink, SharedPage, User

bp = Blueprint("admin", __name__, url_prefix="/admin")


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


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin.dashboard"))
        logout_user()
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.strip().lower()).first()
        if user and user.is_admin and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            return redirect(request.args.get("next") or url_for("admin.dashboard"))
        flash("Invalid administrator credentials.", "danger")
    return render_template("admin/login.html", form=form)


@bp.route("/logout", methods=["POST"])
@admin_required
def logout():
    logout_user()
    flash("Administrator logged out.", "info")
    return redirect(url_for("admin.login"))


@bp.route("/change-password", methods=["GET", "POST"])
@admin_required
def change_password():
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        if not current_user.check_password(current):
            flash("Current password is incorrect.", "danger")
        elif len(new) < 12 or len(new) > 128:
            flash("New password must be 12 to 128 characters.", "danger")
        elif new != confirm:
            flash("New passwords do not match.", "danger")
        else:
            current_user.set_password(new)
            db.session.commit()
            flash("Administrator password changed.", "success")
            return redirect(url_for("admin.dashboard"))
    return render_template("admin/change_password.html")

def slugify(value):
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return value or secrets.token_hex(4)


@bp.route("/")
@admin_required
def dashboard():
    stats = {
        "users": User.query.count(),
        "memories": Memory.query.count(),
        "pages": SharedPage.query.count(),
        "enquiries": Enquiry.query.count(),
    }
    return render_template("admin/dashboard.html", stats=stats)


@bp.route("/pages")
@admin_required
def pages():
    return render_template("admin/pages.html", pages=SharedPage.query.order_by(SharedPage.created_at.desc()).all())


@bp.route("/pages/new", methods=["GET", "POST"])
@admin_required
def create_page():
    form = PageForm()
    if form.validate_on_submit():
        slug = slugify(form.slug.data or form.title.data)
        if SharedPage.query.filter_by(slug=slug).first():
            flash("That URL slug is already in use.", "danger")
        else:
            expires = datetime.combine(form.expires_at.data, datetime.min.time()) if form.expires_at.data else None
            page = SharedPage(title=form.title.data.strip(), slug=slug, content=form.content.data,
                              published=form.published.data, expires_at=expires, created_by=current_user.id)
            db.session.add(page)
            db.session.commit()
            flash("Page created.", "success")
            return redirect(url_for("admin.pages"))
    return render_template("admin/page_form.html", form=form, page=None)


@bp.route("/pages/<int:page_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_page(page_id):
    page = db.session.get(SharedPage, page_id) or abort(404)
    form = PageForm(obj=page)
    if request.method == "POST" and form.validate_on_submit():
        slug = slugify(form.slug.data or form.title.data)
        existing = SharedPage.query.filter(SharedPage.slug == slug, SharedPage.id != page.id).first()
        if existing:
            flash("That URL slug is already in use.", "danger")
        else:
            page.title = form.title.data.strip()
            page.slug = slug
            page.content = form.content.data
            page.published = form.published.data
            page.expires_at = datetime.combine(form.expires_at.data, datetime.min.time()) if form.expires_at.data else None
            db.session.commit()
            flash("Page updated.", "success")
            return redirect(url_for("admin.pages"))
    return render_template("admin/page_form.html", form=form, page=page)


@bp.route("/pages/<int:page_id>/delete", methods=["POST"])
@admin_required
def delete_page(page_id):
    page = db.session.get(SharedPage, page_id) or abort(404)
    db.session.delete(page)
    db.session.commit()
    flash("Page deleted.", "success")
    return redirect(url_for("admin.pages"))


@bp.route("/pages/<int:page_id>/publish", methods=["POST"])
@admin_required
def toggle_publish(page_id):
    page = db.session.get(SharedPage, page_id) or abort(404)
    page.published = not page.published
    db.session.commit()
    flash("Page publication updated.", "success")
    return redirect(url_for("admin.pages"))


@bp.route("/pages/<int:page_id>/link", methods=["POST"])
@admin_required
def create_link(page_id):
    page = db.session.get(SharedPage, page_id) or abort(404)
    link = SharedLink(page_id=page.id, token=secrets.token_urlsafe(32))
    db.session.add(link)
    db.session.commit()
    flash("Unique sharing link generated.", "success")
    return redirect(url_for("admin.pages"))


@bp.route("/links/<int:link_id>/toggle", methods=["POST"])
@admin_required
def toggle_link(link_id):
    link = db.session.get(SharedLink, link_id) or abort(404)
    link.active = not link.active
    db.session.commit()
    return redirect(url_for("admin.pages"))


@bp.route("/users")
@admin_required
def users():
    return render_template("admin/users.html", users=User.query.order_by(User.created_at.desc()).all())


@bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def change_role(user_id):
    user = db.session.get(User, user_id) or abort(404)
    if user.id == current_user.id:
        flash("You cannot change your own role.", "danger")
        return redirect(url_for("admin.users"))
    role = request.form.get("role")
    if role in {"user", "admin"}:
        user.role = role
        db.session.commit()
        flash("User role updated.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/enquiries")
@admin_required
def enquiries():
    return render_template("admin/enquiries.html", enquiries=Enquiry.query.order_by(Enquiry.created_at.desc()).all())


@bp.route("/media/upload", methods=["GET", "POST"])
@admin_required
def upload_media():
    if request.method == "POST":
        file = request.files.get("file")
        if not file or not file.filename:
            flash("Choose a file.", "danger")
        else:
            ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
            if ext not in {"jpg", "jpeg", "png", "webp", "gif", "mp4", "webm", "mov"}:
                flash("Unsupported file type.", "danger")
            else:
                name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
                path = os.path.join(current_app.config["UPLOAD_FOLDER"], name)
                file.save(path)
                if ext in {"jpg", "jpeg", "png", "webp"}:
                    optimize_image(path)
                flash("Media uploaded.", "success")
    return render_template("admin/upload.html")
