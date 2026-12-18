import secrets
import os
from datetime import datetime
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from .extensions import db
from .forms import EnquiryForm
from .models import CustomerThemeAssignment, Enquiry, Memory, SharedLink, SharedPage

bp = Blueprint("public", __name__)


@bp.route("/")
def home():
    return render_template("public/home.html")


@bp.route("/<page>")
def site_page(page):
    pages = {"story", "memories", "gallery", "letters", "special-days", "dream-list", "journal", "contact"}
    if page not in pages:
        abort(404)
    return render_template("public/site_page.html", page=page)


@bp.route("/p/<token>", methods=["GET", "POST"])
def shared_page(token):
    link = SharedLink.query.filter_by(token=token, active=True).first_or_404()
    if link.expires_at and link.expires_at <= datetime.utcnow():
        abort(404)
    page = link.page
    if not page.published or (page.expires_at and page.expires_at <= datetime.utcnow()):
        abort(404)
    assignment = CustomerThemeAssignment.query.filter_by(page_id=page.id).first()
    theme = assignment.theme if assignment and assignment.theme.published else (page.theme if page.theme and page.theme.published else None)
    theme_config = theme.configuration if theme else None
    form = EnquiryForm()
    if request.method == "POST":
        if form.validate_on_submit():
            db.session.add(Enquiry(page_id=page.id, name=form.name.data.strip(),
                                   email=form.email.data.strip().lower(), message=form.message.data.strip()))
            db.session.commit()
            flash("Thank you. Your enquiry has been received.", "success")
            return redirect(url_for("public.shared_page", token=token))
    return render_template("public/shared_page.html", page=page, form=form, theme_config=theme_config)


@bp.route("/published-memories")
def published_memories():
    page = request.args.get("page", 1, type=int)
    pagination = Memory.query.filter_by(privacy="public").order_by(Memory.memory_date.desc()).paginate(
        page=page, per_page=12, error_out=False)
    return render_template("memories/public.html", memories=pagination.items, pagination=pagination)


@bp.route("/offline")
def offline():
    return render_template("offline.html")


@bp.route("/sw.js")
def service_worker():
    return send_from_directory(os.path.join(current_app.root_path, "static"), "sw.js",
                               mimetype="application/javascript")


@bp.app_errorhandler(404)
def not_found(error):
    return render_template("errors/404.html"), 404
