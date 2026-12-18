from datetime import datetime
from sqlalchemy.dialects.postgresql import JSONB
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db, login_manager

memory_shares = db.Table(
    "memory_shares",
    db.Column("memory_id", db.Integer, db.ForeignKey("memory.id"), primary_key=True),
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    memories = db.relationship("Memory", back_populates="owner", lazy="dynamic")
    shared_memories = db.relationship("Memory", secondary=memory_shares, back_populates="shared_with")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Memory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text)
    memory_date = db.Column(db.Date)
    location = db.Column(db.String(255))
    privacy = db.Column(db.String(20), nullable=False, default="private")
    is_favourite = db.Column(db.Boolean, nullable=False, default=False)
    category = db.Column(db.String(30), nullable=False, default="memory")
    media_url = db.Column(db.String(255))
    media_type = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    owner = db.relationship("User", back_populates="memories")
    media = db.relationship("MemoryMedia", back_populates="memory", cascade="all, delete-orphan")
    shared_with = db.relationship("User", secondary=memory_shares, back_populates="shared_memories")
    shares = db.relationship("MemoryShare", back_populates="memory", cascade="all, delete-orphan")

    @property
    def favourite(self):
        return self.is_favourite

    @favourite.setter
    def favourite(self, value):
        self.is_favourite = bool(value)


class MemoryMedia(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    memory_id = db.Column(db.Integer, db.ForeignKey("memory.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    media_type = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    memory = db.relationship("Memory", back_populates="media")


class MemoryShare(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    memory_id = db.Column(db.Integer, db.ForeignKey("memory.id"), nullable=False)
    token = db.Column(db.String(64), unique=True, index=True, nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)
    expires_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    memory = db.relationship("Memory", back_populates="shares")


class Letter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user = db.relationship("User")


class SpecialDay(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    day = db.Column(db.Date, nullable=False)
    notes = db.Column(db.Text)
    user = db.relationship("User")


class Dream(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    details = db.Column(db.Text)
    achieved = db.Column(db.Boolean, nullable=False, default=False)
    user = db.relationship("User")


class Journal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user = db.relationship("User")


class SharedPage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    slug = db.Column(db.String(120), unique=True, index=True)
    content = db.Column(db.Text)
    published = db.Column(db.Boolean, nullable=False, default=False)
    expires_at = db.Column(db.DateTime)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    theme_id = db.Column(db.Integer, db.ForeignKey("theme.id"))

    links = db.relationship("SharedLink", back_populates="page", cascade="all, delete-orphan")
    creator = db.relationship("User")
    theme = db.relationship("Theme")


structured_json = db.JSON().with_variant(JSONB(), "postgresql")


class Theme(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    template_key = db.Column(db.String(50), nullable=False, default="luxury-romance")
    configuration = db.Column(structured_json, nullable=False, default=dict)
    published = db.Column(db.Boolean, nullable=False, default=False)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    creator = db.relationship("User")
    settings = db.relationship("ThemeSetting", back_populates="theme", cascade="all, delete-orphan")


class ThemeSetting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    theme_id = db.Column(db.Integer, db.ForeignKey("theme.id"), nullable=False)
    key = db.Column(db.String(80), nullable=False)
    value = db.Column(structured_json, nullable=False)
    theme = db.relationship("Theme", back_populates="settings")


class CustomerThemeAssignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    page_id = db.Column(db.Integer, db.ForeignKey("shared_page.id"), nullable=False, unique=True)
    theme_id = db.Column(db.Integer, db.ForeignKey("theme.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    page = db.relationship("SharedPage")
    theme = db.relationship("Theme")


class StoreTheme(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    theme_name = db.Column(db.String(120), nullable=False)
    theme_slug = db.Column(db.String(120), unique=True, index=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    preview_image = db.Column(db.String(255))
    category = db.Column(db.String(50), nullable=False, default="Romance")
    is_premium = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    configuration = db.Column(structured_json, nullable=False, default=dict)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    selections = db.relationship("UserTheme", back_populates="theme", cascade="all, delete-orphan")


class UserTheme(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    theme_id = db.Column(db.Integer, db.ForeignKey("store_theme.id"), nullable=False)
    custom_settings = db.Column(structured_json, nullable=False, default=dict)
    selected_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user = db.relationship("User")
    theme = db.relationship("StoreTheme", back_populates="selections")


class SharedLink(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    page_id = db.Column(db.Integer, db.ForeignKey("shared_page.id"), nullable=False)
    token = db.Column(db.String(64), unique=True, index=True, nullable=False)
    expires_at = db.Column(db.DateTime)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    page = db.relationship("SharedPage", back_populates="links")


class Enquiry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    page_id = db.Column(db.Integer, db.ForeignKey("shared_page.id"))
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    page = db.relationship("SharedPage")
