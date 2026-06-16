"""REST API routes for external integrations (n8n, WhatsApp bots, etc.)."""
from flask import Blueprint, jsonify
from app import db
from app.models import Repair, InventoryItem, Technician, REPAIR_STATUSES

api_bp = Blueprint('api', __name__)


@api_bp.route('/repairs')
def get_repairs():
    """Return all repairs as JSON."""
    repairs = Repair.query.order_by(Repair.checked_in_at.desc()).all()
    return jsonify([{
        'id': r.id,
        'client_name': r.client_name,
        'client_phone': r.client_phone,
        'device_info': r.device_info,
        'status': r.status,
        'total_billing': r.total_billing,
        'checked_in_at': r.checked_in_at.isoformat() if r.checked_in_at else None,
        'completed_at': r.completed_at.isoformat() if r.completed_at else None,
        'primary_tech': r.primary_tech.name if r.primary_tech else None,
        'current_tech': r.current_tech.name if r.current_tech else None,
    } for r in repairs])


@api_bp.route('/inventory')
def get_inventory():
    """Return full inventory as JSON."""
    items = InventoryItem.query.order_by(InventoryItem.part_name).all()
    return jsonify([{
        'id': i.id,
        'part_name': i.part_name,
        'qty_in_stock': i.qty_in_stock,
        'unit_cost': i.unit_cost,
        'selling_price': i.selling_price,
        'threshold_alert': i.threshold_alert,
        'is_low_stock': i.is_low_stock,
    } for i in items])


@api_bp.route('/inventory/low-stock')
def get_low_stock():
    """Return only items at or below threshold as JSON."""
    items = InventoryItem.query.filter(
        InventoryItem.qty_in_stock <= InventoryItem.threshold_alert
    ).all()
    return jsonify([{
        'id': i.id,
        'part_name': i.part_name,
        'qty_in_stock': i.qty_in_stock,
        'threshold_alert': i.threshold_alert,
    } for i in items])


@api_bp.route('/stats')
def get_stats():
    """Return dashboard KPIs as JSON."""
    total_repairs = Repair.query.count()
    active_repairs = Repair.query.filter(Repair.status != 'Collected').count()
    revenue = db.session.query(
        db.func.coalesce(db.func.sum(Repair.total_billing), 0)
    ).filter(Repair.status == 'Collected').scalar()

    low_stock = InventoryItem.query.filter(
        InventoryItem.qty_in_stock <= InventoryItem.threshold_alert
    ).count()

    pipeline = {}
    for status in REPAIR_STATUSES:
        pipeline[status] = Repair.query.filter_by(status=status).count()

    return jsonify({
        'total_repairs': total_repairs,
        'active_repairs': active_repairs,
        'total_revenue': float(revenue),
        'low_stock_alerts': low_stock,
        'pipeline': pipeline,
    })


@api_bp.route('/technicians')
def get_technicians():
    """Return all technicians as JSON."""
    techs = Technician.query.order_by(Technician.name).all()
    return jsonify([{
        'id': t.id,
        'name': t.name,
        'specialization': t.specialization,
        'is_active': t.is_active,
        'active_jobs': t.active_job_count,
    } for t in techs])
