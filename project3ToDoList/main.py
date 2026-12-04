from flask import Flask, render_template, redirect, url_for
from flask_bootstrap import Bootstrap5
from flask_wtf import FlaskForm
from wtforms import StringField, BooleanField, DateField, SubmitField
from wtforms.validators import DataRequired
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import Integer, String, Boolean, Date
import os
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
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
db = SQLAlchemy(model_class=Base)
db.init_app(app)

class Task(db.Model):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    due_date: Mapped[str] = mapped_column(Date(), nullable=False)
    to_do: Mapped[bool] = mapped_column(Boolean(), nullable=True)
    doing: Mapped[bool] = mapped_column(Boolean(), nullable=True)
    done: Mapped[bool] = mapped_column(Boolean(), nullable=True)

class TaskForm(FlaskForm):
    name = StringField("What do you need to do?", validators=[DataRequired()])
    due_date = DateField("Due date of the task", validators=[DataRequired()])
    to_do = BooleanField("To do")
    doing = BooleanField("Doing")
    done = BooleanField("Done")
    submit = SubmitField("Submit Task")

# Execute once
with app.app_context():
    db.create_all()

@app.route("/", methods=["GET", "POST"])
def index():
    task_form = TaskForm()
    tasks = db.session.execute(db.select(Task).order_by(Task.id)).scalars().all()
    if task_form.validate_on_submit():
        new_task = Task(
            name = task_form.name.data,
            due_date = task_form.due_date.data,
            to_do = task_form.to_do.data,
            doing = task_form.doing.data,
            done = task_form.done.data
        )
        task_form.name.data = ""
        task_form.due_date.data = None
        task_form.to_do.data = False
        task_form.doing.data = False
        task_form.done.data = False
        db.session.add(new_task)
        db.session.commit()
        tasks = db.session.execute(db.select(Task).order_by(Task.id)).scalars().all()
        return render_template('index.html', form=task_form, tasks=tasks)
    return render_template('index.html', form=task_form, tasks=tasks)

@app.route('/toggle/<int:task_id>', methods=['POST'])
def toggle_task(task_id):
    task = Task.query.get_or_404(task_id)
    task.done = not task.done
    db.session.commit()
    return redirect(url_for('index'))

@app.route('/delete/<int:task_id>', methods=["POST"])
def delete_task(task_id):
    print("Something ")
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for('index'))

if __name__ == "__main__":
    app.run(debug=True)