from flask_wtf import FlaskForm
from flask_wtf.file import FileField
from wtforms import BooleanField, DateField, PasswordField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")


class RegisterForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=12, max=128)])


class MemoryForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=180)])
    description = TextAreaField("Description")
    memory_date = DateField("Memory date", validators=[Optional()])
    location = StringField("Location", validators=[Optional(), Length(max=255)])
    privacy = SelectField("Privacy", choices=[("private", "Private"), ("shared", "Shared"), ("public", "Public")])
    favourite = BooleanField("Favourite")
    category = SelectField("Category", choices=[("memory", "Memory"), ("photo", "Photo"), ("video", "Video"), ("letter", "Letter"), ("note", "Note")])
    media = FileField("Photos or videos")
    shared_emails = StringField("Shared with (comma-separated emails)", validators=[Optional(), Length(max=2000)])


class PageForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=180)])
    slug = StringField("URL slug", validators=[Optional(), Length(max=120)])
    content = TextAreaField("Content")
    published = BooleanField("Published")
    expires_at = DateField("Expiry date", validators=[Optional()])


class EnquiryForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    message = TextAreaField("Message", validators=[DataRequired(), Length(max=5000)])
