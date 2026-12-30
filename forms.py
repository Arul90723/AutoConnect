from wtforms import SelectField, TextAreaField
from wtforms import IntegerField, TextAreaField
from wtforms.validators import NumberRange
from wtforms.validators import Regexp, Optional
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    EqualTo
)


class RegistrationForm(FlaskForm):

    username = StringField(
        "Full Name",
        validators=[
            DataRequired(),
            Length(min=3, max=80)
        ]
    )

    email = StringField(
        "Email Address",
        validators=[
            DataRequired(),
            Email()
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=8, message="Password must contain at least 8 characters.")
        ]
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match.")
        ]
    )

    submit = SubmitField("Create Account")



class LoginForm(FlaskForm):

    email = StringField(
        "Email Address",
        validators=[
            DataRequired()
        ]
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired()
        ]
    )

    submit = SubmitField("Login")

class DriverSubmissionForm(FlaskForm):

    driver_name = StringField(
        "Driver Name",
        validators=[
            DataRequired(),
            Length(min=3, max=100)
        ]
    )

    phone_number = StringField(
        "Phone Number",
        validators=[
            DataRequired(),
            Regexp(
                r"^[0-9]{10}$",
                message="Enter a valid 10-digit phone number."
            )
        ]
    )

    vehicle_type = SelectField(
        "Vehicle Type",
        choices=[
            ("Auto Rickshaw", "Auto Rickshaw"),
            ("Electric Auto", "Electric Auto")
        ],
        validators=[DataRequired()]
    )

    location_id = SelectField(
        "Operating Area",
        coerce=int,
        validators=[DataRequired()]
    )

    submit = SubmitField("Submit Driver Details")

class ReviewForm(FlaskForm):

    rating = IntegerField(
        "Rating (1–5)",
        validators=[
            DataRequired(),
            NumberRange(
                min=1,
                max=5,
                message="Rating must be between 1 and 5."
            )
        ]
    )

    review_text = TextAreaField(
        "Your Review",
        validators=[
            DataRequired(),
            Length(
                min=5,
                max=500,
                message="Review must be between 5 and 500 characters."
            )
        ]
    )

    submit = SubmitField("Submit Review")
