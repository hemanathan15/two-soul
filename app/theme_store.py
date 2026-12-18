import os
import re
import uuid
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename
from PIL import Image
from .auth import admin_required
from .extensions import db
from .models import StoreTheme, UserTheme

bp = Blueprint("theme_store", __name__)

THEMES = [
    ("romantic-pink", "Romantic Pink", "Pink gradients, hearts and romantic animations.", "Romance", False, {"primary":"#d95d85","secondary":"#f7b7c9","background":"#fff5f8","text":"#4a2633","accent":"#ffdce6","font":"Cormorant Garamond","buttonStyle":"pill","cardStyle":"glass","animations":True}),
    ("luxury-black", "Luxury Black", "Black and gold premium design.", "Luxury", True, {"primary":"#171719","secondary":"#c6a15b","background":"#242426","text":"#f7f1e7","accent":"#9b7b46","font":"Cormorant Garamond","buttonStyle":"solid","cardStyle":"premium","animations":True}),
    ("lavender-dream", "Lavender Dream", "Soft purple and pastel colors.", "Pastel", False, {"primary":"#7b68a6","secondary":"#c9b9df","background":"#f8f5ff","text":"#493e64","accent":"#e8def8","font":"Georgia","buttonStyle":"pill","cardStyle":"soft","animations":True}),
    ("minimal-elegance", "Minimal Elegance", "Clean white and cream design.", "Minimal", False, {"primary":"#78665a","secondary":"#d8c8b8","background":"#faf7f0","text":"#463e38","accent":"#ece4da","font":"Montserrat","buttonStyle":"solid","cardStyle":"flat","animations":False}),
    ("midnight-galaxy", "Midnight Galaxy", "Dark theme with stars and glowing effects.", "Dark", True, {"primary":"#17142f","secondary":"#8c78d5","background":"#090817","text":"#f0edff","accent":"#4d3f87","font":"Georgia","buttonStyle":"pill","cardStyle":"glass","animations":True}),
    ("vintage-memories", "Vintage Memories", "Old paper, scrapbook and vintage photo frames.", "Vintage", False, {"primary":"#76533d","secondary":"#c89d73","background":"#f1e6d1","text":"#4b392d","accent":"#dcbf96","font":"Georgia","buttonStyle":"outlined","cardStyle":"scrapbook","animations":False}),
    ("ocean-blue", "Ocean Blue", "Blue gradients and ocean-inspired design.", "Nature", False, {"primary":"#176b87","secondary":"#64b5d1","background":"#effbff","text":"#17394a","accent":"#bee7f2","font":"Montserrat","buttonStyle":"pill","cardStyle":"glass","animations":True}),
    ("sunset-love", "Sunset Love", "Orange, pink and sunset gradients.", "Romance", False, {"primary":"#b44b67","secondary":"#ed9367","background":"#fff4ef","text":"#55333a","accent":"#ffc2a8","font":"Cormorant Garamond","buttonStyle":"pill","cardStyle":"soft","animations":True}),
    ("friendship-forever", "Friendship Forever", "Colorful and cheerful friendship theme.", "Friendship", False, {"primary":"#4d7cba","secondary":"#f2b84b","background":"#fffdf3","text":"#334155","accent":"#75c7a2","font":"Montserrat","buttonStyle":"pill","cardStyle":"soft","animations":True}),
    ("royal-gold", "Royal Gold", "Elegant gold, dark brown and premium styling.", "Luxury", True, {"primary":"#3a2418","secondary":"#c8a45d","background":"#fbf7ed","text":"#35291f","accent":"#e6d19d","font":"Cormorant Garamond","buttonStyle":"solid","cardStyle":"premium","animations":False}),
]


def seed_themes():
    for slug, name, description, category, premium, config in THEMES:
        if not StoreTheme.query.filter_by(theme_slug=slug).first():
            db.session.add(StoreTheme(theme_name=name, theme_slug=slug, description=description,
                                      category=category, is_premium=premium,
                                      preview_image=f"theme-store/{slug}.svg", configuration=config))
    db.session.commit()


@bp.route("/theme-store")
@login_required
def store():
    seed_themes()
    search = request.args.get("q", "").strip().lower()
    category = request.args.get("category", "")
    query = StoreTheme.query.filter_by(is_active=True)
    if search:
        query = query.filter((StoreTheme.theme_name.ilike(f"%{search}%")) | (StoreTheme.description.ilike(f"%{search}%")))
    if category:
        query = query.filter_by(category=category)
    themes = query.order_by(StoreTheme.theme_name).all()
    selection = UserTheme.query.filter_by(user_id=current_user.id).order_by(UserTheme.selected_at.desc()).first()
    categories = [row[0] for row in db.session.query(StoreTheme.category).filter_by(is_active=True).distinct().order_by(StoreTheme.category)]
    return render_template("theme_store/store.html", themes=themes, categories=categories,
                           selected_id=selection.theme_id if selection else None)


@bp.route("/theme-store/<slug>/preview")
@login_required
def preview(slug):
    theme = StoreTheme.query.filter_by(theme_slug=slug, is_active=True).first_or_404()
    return render_template("theme_store/preview.html", theme=theme)


@bp.route("/theme-store/<slug>/apply", methods=["POST"])
@login_required
def apply(slug):
    theme = StoreTheme.query.filter_by(theme_slug=slug, is_active=True).first_or_404()
    payload = request.get_json(silent=True) or {}
    allowed = {"primary","secondary","background","text","font","buttonStyle","cardStyle","animations",
               "animationsEnabled","landingStyle","loaderStyle","animationSpeed","particlesEnabled"}
    custom = {}
    for key, value in payload.items():
        if key not in allowed:
            continue
        if key in {"primary","secondary","background","text"} and isinstance(value, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            custom[key] = value
        elif key == "font" and value in {"Cormorant Garamond","Montserrat","Georgia","Arial"}:
            custom[key] = value
        elif key == "buttonStyle" and value in {"solid","outlined","pill"}:
            custom[key] = value
        elif key == "cardStyle" and value in {"glass","premium","soft","flat","scrapbook"}:
            custom[key] = value
        elif key == "animations" and isinstance(value, bool):
            custom[key] = value
        elif key in {"animationsEnabled","particlesEnabled"} and isinstance(value, bool):
            custom[key] = value
        elif key == "landingStyle" and value in {"cinematic","hearts","minimal"}:
            custom[key] = value
        elif key == "loaderStyle" and value in {"heart","logo","dots","circle","cinematic"}:
            custom[key] = value
        elif key == "animationSpeed" and value in {"slow","normal","fast"}:
            custom[key] = value
    selection = UserTheme.query.filter_by(user_id=current_user.id).first()
    if selection:
        selection.theme_id = theme.id
        selection.custom_settings = custom
        from datetime import datetime
        selection.selected_at = datetime.utcnow()
    else:
        db.session.add(UserTheme(user_id=current_user.id, theme_id=theme.id, custom_settings=custom))
    db.session.commit()
    return {"ok": True}


@bp.route("/theme-store/reset", methods=["POST"])
@login_required
def reset():
    selection = UserTheme.query.filter_by(user_id=current_user.id).first()
    if selection:
        selection.custom_settings = {}
        db.session.commit()
    return {"ok": True}


@bp.route("/animation-settings", methods=["GET", "POST"])
@login_required
def animation_settings():
    selection = UserTheme.query.filter_by(user_id=current_user.id).first()
    defaults = {"animationsEnabled": True, "landingStyle": "cinematic", "loaderStyle": "heart",
                "animationSpeed": "normal", "particlesEnabled": True}
    if request.method == "POST":
        custom = dict(selection.custom_settings or {}) if selection else {}
        custom["animationsEnabled"] = request.form.get("animationsEnabled") == "1"
        custom["landingStyle"] = request.form.get("landingStyle", "cinematic")
        custom["loaderStyle"] = request.form.get("loaderStyle", "heart")
        custom["animationSpeed"] = request.form.get("animationSpeed", "normal")
        custom["particlesEnabled"] = request.form.get("particlesEnabled") == "1"
        if selection:
            selection.custom_settings = custom
        elif selection is None:
            theme = StoreTheme.query.filter_by(theme_slug="romantic-pink", is_active=True).first()
            if theme:
                db.session.add(UserTheme(user_id=current_user.id, theme_id=theme.id, custom_settings=custom))
        db.session.commit()
        flash("Animation settings saved.", "success")
        return redirect(url_for("theme_store.animation_settings"))
    settings = dict(defaults)
    if selection and selection.custom_settings:
        settings.update(selection.custom_settings)
    return render_template("theme_store/animation_settings.html", settings=settings)


@bp.route("/admin/theme-store")
@admin_required
def admin_store():
    seed_themes()
    edit_id = request.args.get("edit", type=int)
    editing = db.session.get(StoreTheme, edit_id) if edit_id else None
    return render_template("admin/theme_store.html", themes=StoreTheme.query.order_by(StoreTheme.theme_name).all(), editing=editing)


@bp.route("/admin/theme-store/save", methods=["POST"])
@admin_required
def admin_save():
    theme_id = request.form.get("id", type=int)
    theme = db.session.get(StoreTheme, theme_id) if theme_id else StoreTheme()
    slug = re.sub(r"[^a-z0-9]+", "-", request.form.get("theme_name", "").lower()).strip("-")
    if not slug:
        return {"error": "Theme name is required."}, 400
    existing = StoreTheme.query.filter(StoreTheme.theme_slug == slug, StoreTheme.id != (theme.id if theme_id else 0)).first()
    if existing:
        return {"error": "A theme with this name already exists."}, 400
    theme.theme_name = request.form.get("theme_name", "").strip()[:120]
    theme.theme_slug = slug
    theme.description = request.form.get("description", "").strip()
    theme.category = request.form.get("category", "Romance").strip()[:50]
    theme.is_premium = request.form.get("is_premium") == "1"
    theme.is_active = request.form.get("is_active") == "1"
    if not theme.configuration:
        theme.configuration = dict(THEMES[0][5])
    file = request.files.get("preview")
    if file and file.filename:
        ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
        if ext not in {"jpg","jpeg","png","webp","svg"}:
            return {"error": "Unsupported preview image."}, 400
        folder = os.path.join(current_app.config["UPLOAD_FOLDER"], "theme-store")
        os.makedirs(folder, exist_ok=True)
        name = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
        path = os.path.join(folder, name)
        file.save(path)
        if ext != "svg":
            try:
                Image.open(path).verify()
            except Exception:
                os.remove(path)
                return {"error": "Invalid preview image."}, 400
        theme.preview_image = f"theme-store/{name}"
    db.session.add(theme)
    db.session.commit()
    flash("Theme saved.", "success")
    return redirect(url_for("theme_store.admin_store"))


@bp.route("/admin/theme-store/<int:theme_id>/toggle", methods=["POST"])
@admin_required
def admin_toggle(theme_id):
    theme = db.session.get(StoreTheme, theme_id) or abort(404)
    theme.is_active = not theme.is_active
    db.session.commit()
    return redirect(url_for("theme_store.admin_store"))


@bp.route("/admin/theme-store/<int:theme_id>/delete", methods=["POST"])
@admin_required
def admin_delete(theme_id):
    theme = db.session.get(StoreTheme, theme_id) or abort(404)
    if UserTheme.query.filter_by(theme_id=theme.id).first():
        flash("Theme cannot be deleted while selected by users.", "danger")
        return redirect(url_for("theme_store.admin_store"))
    db.session.delete(theme)
    db.session.commit()
    return redirect(url_for("theme_store.admin_store"))
