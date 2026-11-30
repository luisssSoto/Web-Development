from flask import Flask, render_template, jsonify, request, flash, redirect, url_for
from flask_login import login_user, current_user, logout_user, login_required, LoginManager, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Boolean
from flask_wtf import FlaskForm
from flask_bootstrap import Bootstrap5 
from wtforms import StringField, SubmitField, PasswordField, IntegerField, BooleanField
from wtforms.validators import DataRequired, URL, Email, Length

import os, random
from dotenv import load_dotenv

current_path = os.path.dirname(__file__)
app = Flask(__name__, instance_path=os.path.join(current_path, 'instance'))

load_dotenv()
API_KEY = os.getenv("API_KEY")
app.config['SECRET_KEY'] = API_KEY
Bootstrap5(app) 

# Creating DB
class Base(DeclarativeBase):
    pass

# Connect to DB
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///cafes.db'
db = SQLAlchemy(model_class=Base)
db.init_app(app)

class Cafe(db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name : Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    map_url : Mapped[str] = mapped_column(String(500), nullable=False)
    img_url : Mapped[str] = mapped_column(String(500), nullable=False)
    location: Mapped[str] = mapped_column(String(250), nullable=False)
    seats: Mapped[str] = mapped_column(String(250), nullable=False)
    has_toilet : Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_wifi : Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_sockets : Mapped[bool] = mapped_column(Boolean, nullable=False)
    can_take_calls : Mapped[bool] = mapped_column(Boolean, nullable=False)
    coffee_price : Mapped[str] = mapped_column(String(250), nullable=True)

    def to_dict(self):
        dictionary = {}
        for col in self.__table__.columns:
            dictionary[col.name] = getattr(self, col.name)
        return dictionary
        #Method 2. Altenatively use Dictionary Comprehension to do the same thing.
        # return {column.name: getattr(self, column.name) for column in self.__table__.columns}

class User(db.Model, UserMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(100), nullable=False)

class CafeForm(FlaskForm):
    name = StringField("Cafe's name", validators=[DataRequired()])
    map_url = StringField("Cafe's map URL", validators=[DataRequired(), URL()])
    img_url = StringField("Cafe's Image URL", validators=[DataRequired(), URL()])
    location = StringField("Cafe's location", validators=[DataRequired()])
    seats = IntegerField("Cafe's num of seats", validators=[DataRequired()])
    has_toilet = BooleanField("Cafe's num of bathrooms", validators=[DataRequired()])
    has_wifi = BooleanField("Cafe's wifi", validators=[DataRequired()])
    has_sockets = BooleanField("Cafe's sockets", validators=[DataRequired()])
    can_take_calls = BooleanField("Cafe's calls", validators=[DataRequired()])
    coffee_price = IntegerField("Cafe's price", validators=[DataRequired()])
    submit = SubmitField("Submit Cafe")

# SET UP THE LOGIN SESSIONS
login_manager = LoginManager()
login_manager.init_app(app)

# # Create a user loader callback
@login_manager.user_loader
def load_user(user_id):
    return db.get_or_404(User, user_id)

# Execute once
# with app.app_context():
#     db.create_all()

@app.route('/')
def home():
    return render_template("index.html", logged_in=current_user.is_authenticated)


@app.route('/register', methods=["GET","POST"])
def register():
    if request.method == "POST":
        user_email = request.form['email']
        user = db.session.execute(db.select(User).where(User.email == user_email)).scalar()
        if user:
            flash("You've already registered with that email, instead log in")
            return redirect(url_for('login'))
        else:
            plain_pwd = request.form['password']
            hash_salted_pwd = generate_password_hash(password=plain_pwd, method='pbkdf2:sha256', salt_length=8)
            user = User(
                name = request.form.get('name'),
                email = request.form.get('email'),
                password = hash_salted_pwd
            )
            db.session.add(user)
            db.session.commit()
            # Login and authenticate user after adding details to the db
            login_user(user)
            return redirect(url_for('login'))
    return render_template("register.html", logged_in=current_user.is_authenticated)

@app.route("/home")
def get_all_cafes():
    cafes = db.session.execute(db.select(Cafe).order_by(Cafe.id)).scalars().all()
    return render_template("index.html", all_cafes=cafes)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_email = request.form['email']
        pswd = request.form.get('password')
        user = db.session.execute(db.select(User).where(User.email == user_email)).scalar()
        if user is None:
            flash("The email doesn't exist, please try again.")
            return render_template('login.html')
        elif check_password_hash(pwhash=user.password, password=pswd):
            login_user(user)
            return redirect(url_for('get_all_cafes', user_name=user.name, logged_in=current_user.is_authenticated))
        else:
            flash('Password incorrect. Please try again.')
            return render_template('login.html')
    return render_template("login.html")

@app.route('/cafe/<int:cafe_id>')
def show_cafe(cafe_id):
    requested_cafe = db.get_or_404(Cafe, cafe_id)
    return render_template("cafe.html", cafe=requested_cafe)

@app.route("/new-cafe", methods=["GET", "POST"])
def add_cafe():
    form = CafeForm()
    if form.validate_on_submit():
        new_cafe = Cafe(
            name=form.name.data,
            map_url=form.map_url.data,
            img_url=form.img_url.data,
            location=form.location.data,
            seats=form.seats.data,
            has_toilet=form.has_toilet.data,
            has_wifi=form.has_wifi.data,
            has_sockets=form.has_sockets.data,
            can_take_calls=form.can_take_calls.data,
            coffee_price=form.coffee_price.data
        )
        db.session.add(new_cafe)
        db.session.commit()
        return redirect(url_for("get_all_cafes"))
    return render_template("add_cafe.html", form=form)

@app.route("/delete/<int:cafe_id>", methods=["POST"])
def delete_cafe(cafe_id):
    print("DELETE CAFE FUNCTION")
    cafe_to_delete = db.get_or_404(Cafe, cafe_id)
    db.session.delete(cafe_to_delete)
    db.session.commit()
    return redirect(url_for('get_all_cafes'))

# HTTP GET - Read Record
@app.route("/random")
def get_coffe():
    result = db.session.execute(db.select(Cafe).order_by(Cafe.id)).scalars().all()
    random_cafe = random.choice(result)
    return jsonify(your_cafe = random_cafe.to_dict())


if __name__ == "__main__":
    app.run(debug=True, port=5003)