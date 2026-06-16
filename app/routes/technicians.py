"""Technicians management routes."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import db
from app.models import Technician
from app.routes.auth import admin_required

technicians_bp = Blueprint('technicians', __name__)

@technicians_bp.before_request
@admin_required
def before_request():
    pass


@technicians_bp.route('/')
def list_technicians():
    """List all technicians with their active job counts."""
    technicians = Technician.query.order_by(Technician.name).all()
    return render_template('technicians.html', technicians=technicians)


@technicians_bp.route('/', methods=['POST'])
def create_technician():
    """Add a new technician."""
    name = request.form.get('name', '').strip()
    specialization = request.form.get('specialization', '').strip()

    if not all([name, specialization]):
        flash('Please provide both name and specialization.', 'error')
        return redirect(url_for('technicians.list_technicians'))

    if Technician.query.filter_by(name=name).first():
        flash('A technician with that name already exists.', 'error')
        return redirect(url_for('technicians.list_technicians'))

    tech = Technician(name=name, specialization=specialization)
    db.session.add(tech)
    db.session.commit()

    flash(f'{name} added as a new technician!', 'success')
    return redirect(url_for('technicians.list_technicians'))


@technicians_bp.route('/<tech_id>/toggle', methods=['POST'])
def toggle_active(tech_id):
    """Activate or deactivate a technician."""
    tech = Technician.query.get_or_404(tech_id)
    tech.is_active = not tech.is_active
    db.session.commit()

    status_text = 'activated' if tech.is_active else 'deactivated'
    flash(f'{tech.name} has been {status_text}.', 'success')
    return redirect(url_for('technicians.list_technicians'))
