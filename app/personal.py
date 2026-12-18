from datetime import datetime
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from .extensions import db
from .models import Dream, Journal, Letter, SpecialDay

bp = Blueprint("personal", __name__)

SECTIONS = {
    "letters": ("Letters", Letter),
    "special-days": ("Special Days", SpecialDay),
    "dream-list": ("Dream List", Dream),
    "journal": ("Personal Journal", Journal),
}


def owned(model):
    return model.query.filter_by(user_id=current_user.id).order_by(model.id.desc()).all()


@bp.route("/personal/<section>", methods=["GET", "POST"])
@login_required
def section(section):
    if section not in SECTIONS:
        abort(404)
    title, model = SECTIONS[section]
    if request.method == "POST":
        name = request.form.get("title", "").strip()
        if len(name) < 1 or len(name) > 180:
            flash("A title of 1 to 180 characters is required.", "danger")
            return redirect(url_for("personal.section", section=section))
        if model is Letter:
            body = request.form.get("body", "").strip()
            if not body:
                flash("Letter text is required.", "danger")
            else:
                db.session.add(Letter(user_id=current_user.id, title=name, body=body))
        elif model is SpecialDay:
            try:
                day = datetime.strptime(request.form.get("day", ""), "%Y-%m-%d").date()
            except ValueError:
                flash("A valid date is required.", "danger")
                return redirect(url_for("personal.section", section=section))
            db.session.add(SpecialDay(user_id=current_user.id, title=name, day=day,
                                      notes=request.form.get("notes", "").strip()))
        elif model is Dream:
            db.session.add(Dream(user_id=current_user.id, title=name,
                                 details=request.form.get("details", "").strip()))
        else:
            body = request.form.get("body", "").strip()
            if not body:
                flash("Journal text is required.", "danger")
            else:
                db.session.add(Journal(user_id=current_user.id, title=name, body=body))
        db.session.commit()
        flash("Saved.", "success")
        return redirect(url_for("personal.section", section=section))
    return render_template("personal/section.html", section=section, title=title,
                           items=owned(model), model_name=model.__name__)


@bp.route("/personal/<section>/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(section, item_id):
    if section not in SECTIONS:
        abort(404)
    model = SECTIONS[section][1]
    item = db.session.get(model, item_id) or abort(404)
    if item.user_id != current_user.id:
        abort(403)
    db.session.delete(item)
    db.session.commit()
    flash("Deleted.", "success")
    return redirect(url_for("personal.section", section=section))
