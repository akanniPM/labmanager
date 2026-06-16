"""Repairs CRUD routes."""
from datetime import datetime, timezone
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app import db
from app.models import Repair, Technician, InventoryItem, PartsLog, REPAIR_STATUSES
from app.routes.auth import admin_required

repairs_bp = Blueprint('repairs', __name__)

@repairs_bp.before_request
@admin_required
def before_request():
    pass


@repairs_bp.route('/')
def list_repairs():
    """List all repairs with optional search and status filter."""
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()

    query = Repair.query

    if search:
        query = query.filter(
            db.or_(
                Repair.client_name.ilike(f'%{search}%'),
                Repair.client_phone.ilike(f'%{search}%'),
                Repair.device_info.ilike(f'%{search}%'),
            )
        )

    if status_filter and status_filter in REPAIR_STATUSES:
        query = query.filter_by(status=status_filter)

    repairs = query.order_by(Repair.checked_in_at.desc()).all()

    return render_template('repairs/list.html',
                           repairs=repairs,
                           statuses=REPAIR_STATUSES,
                           search=search,
                           status_filter=status_filter)


@repairs_bp.route('/new')
def new_repair():
    """Show the new repair intake form."""
    technicians = Technician.query.filter_by(is_active=True).all()
    return render_template('repairs/form.html', technicians=technicians, repair=None)


@repairs_bp.route('/', methods=['POST'])
def create_repair():
    """Create a new repair job."""
    client_name = request.form.get('client_name', '').strip()
    client_phone = request.form.get('client_phone', '').strip()
    device_info = request.form.get('device_info', '').strip()
    tech_id = request.form.get('technician_id', '').strip() or None

    if not all([client_name, client_phone, device_info]):
        flash('Please fill in all required fields.', 'error')
        return redirect(url_for('repairs.new_repair'))

    repair = Repair(
        client_name=client_name,
        client_phone=client_phone,
        device_info=device_info,
        primary_tech_id=tech_id,
        current_tech_id=tech_id,
        status='Assigned' if tech_id else 'Intake',
    )
    db.session.add(repair)
    db.session.commit()

    flash(f'Repair job for {client_name} created successfully!', 'success')
    return redirect(url_for('repairs.list_repairs'))


@repairs_bp.route('/<repair_id>')
def detail(repair_id):
    """Show repair detail with timeline and parts used."""
    repair = Repair.query.get_or_404(repair_id)
    parts_logs = PartsLog.query.filter_by(job_id=repair_id).all()
    technicians = Technician.query.filter_by(is_active=True).all()
    inventory = InventoryItem.query.order_by(InventoryItem.part_name).all()

    return render_template('repairs/detail.html',
                           repair=repair,
                           parts_logs=parts_logs,
                           technicians=technicians,
                           inventory=inventory,
                           statuses=REPAIR_STATUSES)


@repairs_bp.route('/<repair_id>/status', methods=['POST'])
def update_status(repair_id):
    """Advance repair to the next status in the pipeline."""
    repair = Repair.query.get_or_404(repair_id)
    repair.advance_status()
    db.session.commit()
    flash(f'Repair status updated to {repair.status}.', 'success')
    return redirect(url_for('repairs.detail', repair_id=repair_id))


@repairs_bp.route('/<repair_id>/assign', methods=['POST'])
def assign_tech(repair_id):
    """Assign or reassign a technician to a repair."""
    repair = Repair.query.get_or_404(repair_id)
    tech_id = request.form.get('technician_id', '').strip()

    if tech_id:
        old_tech_name = repair.current_tech.name if repair.current_tech else 'Reception'
        new_tech = Technician.query.get(tech_id)
        new_tech_name = new_tech.name if new_tech else 'Unassigned'

        # Log the handover
        now = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')
        repair.handover_logs += f'[{now}] {old_tech_name} → {new_tech_name}\n'
        repair.current_tech_id = tech_id

        if not repair.primary_tech_id:
            repair.primary_tech_id = tech_id

        if repair.status == 'Intake':
            repair.status = 'Assigned'

        db.session.commit()
        flash(f'Repair assigned to {new_tech_name}.', 'success')

    return redirect(url_for('repairs.detail', repair_id=repair_id))


@repairs_bp.route('/<repair_id>/add-part', methods=['POST'])
def add_part(repair_id):
    """Allocate a part from inventory to this repair."""
    repair = Repair.query.get_or_404(repair_id)
    part_id = request.form.get('part_id', '').strip()
    qty = int(request.form.get('qty', 1))

    if part_id:
        part = InventoryItem.query.get(part_id)
        if part and part.qty_in_stock >= qty:
            log = PartsLog(
                job_id=repair_id,
                part_id=part_id,
                qty=qty,
                allocated_to=repair.current_tech_id,
                purchase_cost=part.unit_cost * qty,
            )
            part.qty_in_stock -= qty
            repair.total_billing += part.selling_price * qty
            db.session.add(log)
            db.session.commit()
            flash(f'{qty}x {part.part_name} allocated to this repair.', 'success')
        else:
            flash('Insufficient stock for this part.', 'error')

    return redirect(url_for('repairs.detail', repair_id=repair_id))


@repairs_bp.route('/<repair_id>/billing', methods=['POST'])
def update_billing(repair_id):
    """Manually update repair billing amount."""
    repair = Repair.query.get_or_404(repair_id)
    try:
        amount = float(request.form.get('amount', 0))
        repair.total_billing = amount
        db.session.commit()
        flash('Billing updated.', 'success')
    except (ValueError, TypeError):
        flash('Invalid billing amount.', 'error')
    return redirect(url_for('repairs.detail', repair_id=repair_id))
