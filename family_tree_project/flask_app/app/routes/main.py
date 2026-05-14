from flask import Blueprint, render_template, redirect, url_for, jsonify
from flask_login import login_required, current_user
from app import db
from app.models.person import Person
from app.models.relationship import Relationship

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Главная страница"""
    if current_user.is_authenticated:
        return redirect(url_for('main.tree'))
    return redirect(url_for('auth.login'))


@main_bp.route('/tree')
@login_required
def tree():
    """Страница с семейным деревом"""
    return render_template('tree.html', user_name=current_user.user_name)


@main_bp.route('/about')
def about():
    """Страница 'О проекте'"""
    return render_template('about.html')