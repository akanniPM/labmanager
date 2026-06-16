"""Dashboard routes — main landing page with KPI cards."""
from flask import Blueprint, render_template
from app import db
from app.models import Repair, Technician, InventoryItem, REPAIR_STATUSES
from app.routes.auth import admin_required

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@admin_required
def index():
    """Render the main dashboard with KPIs and pipeline overview."""
    # KPI calculations
    total_repairs = Repair.query.count()
    active_repairs = Repair.query.filter(Repair.status != 'Collected').count()
    collected_repairs = Repair.query.filter(Repair.status == 'Collected').count()
    total_revenue = db.session.query(
        db.func.coalesce(db.func.sum(Repair.total_billing), 0)
    ).filter(Repair.status == 'Collected').scalar()
    total_technicians = Technician.query.filter_by(is_active=True).count()

    # Low stock alerts
    low_stock_items = InventoryItem.query.filter(
        InventoryItem.qty_in_stock <= InventoryItem.threshold_alert
    ).all()

    # Pipeline counts
    pipeline = {}
    for status in REPAIR_STATUSES:
        pipeline[status] = Repair.query.filter_by(status=status).count()

    # Recent repairs (last 5)
    recent_repairs = Repair.query.order_by(Repair.checked_in_at.desc()).limit(5).all()

    # Technician workload
    technicians = Technician.query.filter_by(is_active=True).all()

    return render_template('dashboard.html',
                           total_repairs=total_repairs,
                           active_repairs=active_repairs,
                           collected_repairs=collected_repairs,
                           total_revenue=total_revenue,
                           total_technicians=total_technicians,
                           low_stock_items=low_stock_items,
                           pipeline=pipeline,
                           statuses=REPAIR_STATUSES,
                           recent_repairs=recent_repairs,
                           technicians=technicians)
