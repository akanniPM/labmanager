"""FixFlow database models — mirrors the existing PostgreSQL schema."""
import uuid
from datetime import datetime, timezone

from app import db


class Technician(db.Model):
    """Repair technicians / engineers."""
    __tablename__ = 'technicians'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = db.Column(db.String(255), nullable=False, unique=True)
    specialization = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    primary_repairs = db.relationship(
        'Repair', foreign_keys='Repair.primary_tech_id', backref='primary_tech', lazy='dynamic'
    )
    current_repairs = db.relationship(
        'Repair', foreign_keys='Repair.current_tech_id', backref='current_tech', lazy='dynamic'
    )

    @property
    def active_job_count(self):
        """Count of non-collected repairs currently assigned to this tech."""
        return self.current_repairs.filter(Repair.status != 'Collected').count()

    def __repr__(self):
        return f'<Technician {self.name}>'


class InventoryItem(db.Model):
    """Spare parts catalog and stock tracking."""
    __tablename__ = 'inventory'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    part_name = db.Column(db.String(255), nullable=False, unique=True)
    qty_in_stock = db.Column(db.Integer, nullable=False, default=0)
    unit_cost = db.Column(db.Float, nullable=False, default=0.00)
    selling_price = db.Column(db.Float, nullable=False, default=0.00)
    threshold_alert = db.Column(db.Integer, nullable=False, default=3)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    @property
    def is_low_stock(self):
        """True if stock is at or below the alert threshold."""
        return self.qty_in_stock <= self.threshold_alert

    @property
    def stock_percentage(self):
        """Stock level as a percentage (capped at 100) for visual bars."""
        max_stock = max(self.threshold_alert * 5, 20)
        return min(int((self.qty_in_stock / max_stock) * 100), 100)

    @property
    def profit_margin(self):
        """Profit margin per unit."""
        return self.selling_price - self.unit_cost

    def __repr__(self):
        return f'<InventoryItem {self.part_name} (qty: {self.qty_in_stock})>'


REPAIR_STATUSES = ['Intake', 'Assigned', 'Repairing', 'QA', 'Ready', 'Collected']


class Repair(db.Model):
    """Master repairs ledger — each row is a repair job."""
    __tablename__ = 'repairs'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_name = db.Column(db.String(255), nullable=False)
    client_phone = db.Column(db.String(50), nullable=False)
    device_info = db.Column(db.String(255), nullable=False)
    primary_tech_id = db.Column(db.String(36), db.ForeignKey('technicians.id'), nullable=True)
    current_tech_id = db.Column(db.String(36), db.ForeignKey('technicians.id'), nullable=True)
    handover_logs = db.Column(db.Text, nullable=False, default='')
    status = db.Column(db.String(20), nullable=False, default='Intake')
    total_billing = db.Column(db.Float, nullable=False, default=0.00)
    checked_in_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)

    # Relationships
    parts_used = db.relationship('PartsLog', backref='repair', lazy='dynamic')

    @property
    def status_index(self):
        """Numeric index of the current status in the pipeline."""
        try:
            return REPAIR_STATUSES.index(self.status)
        except ValueError:
            return 0

    @property
    def status_progress(self):
        """Progress percentage through the repair pipeline."""
        return int((self.status_index / (len(REPAIR_STATUSES) - 1)) * 100)

    @property
    def is_active(self):
        """True if the repair is not yet collected."""
        return self.status != 'Collected'

    def advance_status(self):
        """Move to the next status in the pipeline."""
        idx = self.status_index
        if idx < len(REPAIR_STATUSES) - 1:
            self.status = REPAIR_STATUSES[idx + 1]
            if self.status == 'Collected':
                self.completed_at = datetime.now(timezone.utc)

    def __repr__(self):
        return f'<Repair {self.client_name} — {self.device_info} [{self.status}]>'


class PartsLog(db.Model):
    """Parts allocated to a repair job."""
    __tablename__ = 'parts_log'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    job_id = db.Column(db.String(36), db.ForeignKey('repairs.id'), nullable=False)
    part_id = db.Column(db.String(36), db.ForeignKey('inventory.id'), nullable=False)
    qty = db.Column(db.Integer, nullable=False, default=1)
    allocated_to = db.Column(db.String(36), db.ForeignKey('technicians.id'), nullable=True)
    is_retail_purchase = db.Column(db.Boolean, nullable=False, default=False)
    retail_source = db.Column(db.String(255), nullable=True)
    purchase_cost = db.Column(db.Float, nullable=False, default=0.00)
    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    part = db.relationship('InventoryItem', backref='usage_logs')
    technician = db.relationship('Technician', backref='parts_allocated')

    def __repr__(self):
        return f'<PartsLog job={self.job_id} part={self.part_id} qty={self.qty}>'


class B2BSale(db.Model):
    """B2B wholesale sales to other repair hubs."""
    __tablename__ = 'b2b_sales'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    buyer_hub_name = db.Column(db.String(255), nullable=False)
    buyer_phone = db.Column(db.String(50), nullable=False)
    part_id = db.Column(db.String(36), db.ForeignKey('inventory.id'), nullable=False)
    qty = db.Column(db.Integer, nullable=False, default=1)
    price_charged = db.Column(db.Float, nullable=False, default=0.00)
    payment_status = db.Column(db.String(20), nullable=False, default='Pending')
    sold_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    # Relationships
    part = db.relationship('InventoryItem', backref='b2b_sales')

    def __repr__(self):
        return f'<B2BSale {self.buyer_hub_name} — {self.qty}x>'


class WholesaleReceipt(db.Model):
    """Supply intake / restock receipts from wholesale suppliers."""
    __tablename__ = 'wholesale_receipts'

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    supplier_name = db.Column(db.String(255), nullable=False)
    invoice_number = db.Column(db.String(100), nullable=False, unique=True)
    total_cost = db.Column(db.Float, nullable=False, default=0.00)
    items_parsed = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f'<WholesaleReceipt {self.invoice_number}>'
