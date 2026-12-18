import os
import re
import uuid
from datetime import datetime
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from werkzeug.utils import secure_filename
from PIL import Image
from .auth import admin_required
from .extensions import db
from .models import CustomerThemeAssignment, SharedPage, Theme

bp = Blueprint("themes", __name__, url_prefix="/admin/themes")

TEMPLATES = {
    "luxury-romance": {"name": "Luxury Romance", "primary": "#641d32", "secondary": "#c7a66a", "background": "#f7f1e7", "text": "#141214", "accent": "#d9a7aa", "button": "#641d32", "heading": "Cormorant Garamond", "body": "Montserrat", "buttonStyle": "outlined", "radius": "2", "shadow": "soft", "animations": True},
    "minimal-elegance": {"name": "Minimal Elegance", "primary": "#78665a", "secondary": "#d8c8b8", "background": "#faf7f0", "text": "#463e38", "accent": "#b9aa9d", "button": "#78665a", "heading": "Cormorant Garamond", "body": "Montserrat", "buttonStyle": "solid", "radius": "8", "shadow": "none", "animations": False},
    "dark-premium": {"name": "Dark Premium", "primary": "#171719", "secondary": "#c2a46d", "background": "#242426", "text": "#f5f1e8", "accent": "#9e8761", "button": "#c2a46d", "heading": "Cormorant Garamond", "body": "Montserrat", "buttonStyle": "solid", "radius": "4", "shadow": "strong", "animations": True},
    "soft-romance": {"name": "Soft Romance", "primary": "#9b6870", "secondary": "#d9b1b5", "background": "#fff8f5", "text": "#4b383b", "accent": "#ead0d2", "button": "#9b6870", "heading": "Cormorant Garamond", "body": "Montserrat", "buttonStyle": "pill", "radius": "24", "shadow": "soft", "animations": True},
}
COLORS = {"primary", "secondary", "background", "text", "accent", "button"}
FONTS = {"Cormorant Garamond", "Montserrat", "Georgia", "Arial"}
BUTTON_STYLES = {"solid", "outlined", "pill"}
SHADOWS = {"none", "soft", "strong"}


def default_config(template_key):
    return dict(TEMPLATES.get(template_key, TEMPLATES["luxury-romance"]))


def validate_config(config):
    if not isinstance(config, dict):
        raise ValueError("Invalid theme configuration.")
    clean = {}
    for key in COLORS:
        value = config.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            raise ValueError("Invalid colour.")
        clean[key] = value
    clean["heading"] = config.get("heading")
    clean["body"] = config.get("body")
    if clean["heading"] not in FONTS or clean["body"] not in FONTS:
        raise ValueError("Invalid font.")
    clean["buttonStyle"] = config.get("buttonStyle")
    clean["shadow"] = config.get("shadow")
    if clean["buttonStyle"] not in BUTTON_STYLES or clean["shadow"] not in SHADOWS:
        raise ValueError("Invalid component setting.")
    try:
        radius = int(config.get("radius", 2))
    except (TypeError, ValueError):
        raise ValueError("Invalid border radius.")
    clean["radius"] = str(max(0, min(32, radius)))
    clean["animations"] = bool(config.get("animations", False))
    clean["backgroundImage"] = config.get("backgroundImage", "")
    if clean["backgroundImage"] and not re.fullmatch(r"themes/[A-Za-z0-9_.-]+", clean["backgroundImage"]):
        raise ValueError("Invalid background image.")
    clean["headerStyle"] = config.get("headerStyle", "standard")
    clean["footerStyle"] = config.get("footerStyle", "standard")
    if clean["headerStyle"] not in {"standard", "transparent", "minimal"} or clean["footerStyle"] not in {"standard", "minimal", "luxury"}:
        raise ValueError("Invalid layout setting.")
    return clean


@bp.route("")
@admin_required
def studio():
    return render_template("admin/theme_studio.html", themes=Theme.query.order_by(Theme.updated_at.desc()).all(),
                           templates=TEMPLATES, pages=SharedPage.query.order_by(SharedPage.title).all())


@bp.route("/save", methods=["POST"])
@admin_required
def save():
    try:
        config = validate_config(request.get_json(silent=True) or {})
        theme_id = request.args.get("id", type=int)
        theme = db.session.get(Theme, theme_id) if theme_id else None
        if theme:
            theme.configuration = config
            theme.updated_at = datetime.utcnow()
        else:
            theme = Theme(name=(request.args.get("name") or "Custom Theme").strip()[:120],
                          template_key=request.args.get("template", "luxury-romance"),
                          configuration=config, created_by=current_user.id)
            db.session.add(theme)
        db.session.commit()
        return {"id": theme.id, "published": theme.published}
    except (ValueError, KeyError) as error:
        return {"error": str(error)}, 400


@bp.route("/<int:theme_id>/publish", methods=["POST"])
@admin_required
def publish(theme_id):
    theme = db.session.get(Theme, theme_id)
    if not theme:
        return {"error": "Theme not found."}, 404
    theme.published = True
    db.session.commit()
    return {"published": theme.published}


@bp.route("/<int:theme_id>/duplicate", methods=["POST"])
@admin_required
def duplicate(theme_id):
    source = db.session.get(Theme, theme_id)
    if not source:
        return {"error": "Theme not found."}, 404
    theme = Theme(name=f"{source.name} Copy", template_key=source.template_key,
                  configuration=dict(source.configuration), published=False,
                  created_by=current_user.id)
    db.session.add(theme)
    db.session.commit()
    return redirect(url_for("themes.studio"))


@bp.route("/<int:theme_id>/delete", methods=["POST"])
@admin_required
def delete(theme_id):
    theme = db.session.get(Theme, theme_id)
    if not theme:
        return {"error": "Theme not found."}, 404
    db.session.delete(theme)
    db.session.commit()
    return redirect(url_for("themes.studio"))


@bp.route("/assign", methods=["POST"])
@admin_required
def assign():
    payload = request.get_json(silent=True) or {}
    page_id = payload.get("page_id")
    theme_id = payload.get("theme_id")
    page = db.session.get(SharedPage, int(page_id)) if page_id else None
    theme = db.session.get(Theme, int(theme_id)) if theme_id else None
    if not page or not theme or not theme.published:
        return {"error": "A published theme and valid page are required."}, 400
    assignment = CustomerThemeAssignment.query.filter_by(page_id=page.id).first()
    if assignment:
        assignment.theme_id = theme.id
    else:
        db.session.add(CustomerThemeAssignment(page_id=page.id, theme_id=theme.id))
    page.theme_id = theme.id
    db.session.commit()
    return {"ok": True}


@bp.route("/upload", methods=["POST"])
@admin_required
def upload():
    file = request.files.get("background")
    if not file or not file.filename:
        return {"error": "No file."}, 400
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in {"jpg", "jpeg", "png", "webp"}:
        return {"error": "Unsupported image."}, 400
    folder = os.path.join(current_app.config["UPLOAD_FOLDER"], "themes")
    os.makedirs(folder, exist_ok=True)
    name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    path = os.path.join(folder, name)
    file.save(path)
    try:
        with Image.open(path) as image:
            image.verify()
    except Exception:
        os.remove(path)
        return {"error": "Invalid image."}, 400
    return {"path": f"themes/{name}"}
