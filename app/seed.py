"""Seed database with realistic Nigerian repair hub demo data."""
import random
from datetime import datetime, timedelta, timezone

from app import db
from app.models import Technician, InventoryItem, Repair, PartsLog, REPAIR_STATUSES


def seed_database():
    """Populate the database with demo data if empty."""
    if Technician.query.first() is not None:
        return False  # Already seeded

    # ── Technicians ──
    technicians_data = [
        ('Emeka Okonkwo', 'Phone Screen & LCD'),
        ('Adamu Bello', 'Motherboard & IC'),
        ('Chidi Nwosu', 'Battery & Charging Port'),
        ('Fatima Yusuf', 'Software & Firmware'),
        ('Olu Adeyemi', 'Laptop Repair'),
        ('Blessing Eze', 'Tablet & iPad'),
    ]
    techs = []
    for name, spec in technicians_data:
        t = Technician(name=name, specialization=spec)
        db.session.add(t)
        techs.append(t)

    db.session.flush()

    # ── Inventory ──
    parts_data = [
        ('iPhone 15 OLED Screen', 12, 45000, 65000, 5),
        ('Samsung A54 LCD', 8, 22000, 35000, 4),
        ('iPhone 13 Battery', 20, 8000, 15000, 6),
        ('USB-C Charging Port (Universal)', 35, 1500, 4000, 10),
        ('Lightning Charging Port', 18, 2500, 5500, 8),
        ('Tecno Spark 10 Screen', 15, 12000, 20000, 5),
        ('Samsung S24 Ultra Back Glass', 5, 18000, 30000, 3),
        ('iPhone 14 Pro Max Screen', 3, 85000, 120000, 3),
        ('Laptop Keyboard (Universal)', 10, 8000, 15000, 4),
        ('MacBook Pro Charger 67W', 7, 15000, 28000, 3),
        ('Infinix Hot 40 Screen', 22, 8000, 14000, 6),
        ('Phone Adhesive Strips (Pack)', 50, 200, 500, 15),
        ('Soldering Flux Paste', 8, 3000, 5000, 3),
        ('Heat Gun Nozzle Set', 4, 5000, 9000, 2),
        ('Micro Screwdriver Set', 6, 2500, 5000, 2),
    ]
    parts = []
    for name, qty, cost, price, threshold in parts_data:
        p = InventoryItem(
            part_name=name, qty_in_stock=qty,
            unit_cost=cost, selling_price=price,
            threshold_alert=threshold
        )
        db.session.add(p)
        parts.append(p)

    db.session.flush()

    # ── Repairs ──
    clients = [
        ('Aisha Mohammed', '08012345678', 'iPhone 15 Pro Max — cracked screen'),
        ('Tunde Bakare', '08098765432', 'Samsung Galaxy A54 — not charging'),
        ('Ngozi Okafor', '07033344455', 'Tecno Spark 10 — black screen after drop'),
        ('Yemi Alade', '08145678901', 'MacBook Pro 2023 — keyboard not working'),
        ('Ibrahim Musa', '09012233445', 'iPhone 13 — battery drains fast'),
        ('Chioma Eze', '08167890123', 'Samsung S24 Ultra — back glass shattered'),
        ('Dayo Oluwole', '07089012345', 'Infinix Hot 40 — touchscreen unresponsive'),
        ('Hauwa Abdullahi', '08023456789', 'iPad Air — software stuck on Apple logo'),
        ('Kola Adegoke', '09056789012', 'iPhone 14 Pro Max — Face ID not working'),
        ('Funke Akindele', '08134567890', 'Laptop HP Pavilion — overheating'),
        ('Obinna Uche', '07045678901', 'Samsung A15 — microphone not working'),
        ('Zainab Suleiman', '08178901234', 'iPhone 12 — charging port loose'),
    ]

    now = datetime.now(timezone.utc)
    repairs = []
    for i, (name, phone, device) in enumerate(clients):
        # Spread repairs across the last 14 days
        checked_in = now - timedelta(days=random.randint(0, 14), hours=random.randint(0, 12))

        # Assign varied statuses — more recent ones are earlier in pipeline
        days_ago = (now - checked_in).days
        if days_ago > 10:
            status = random.choice(['Ready', 'Collected'])
        elif days_ago > 5:
            status = random.choice(['Repairing', 'QA', 'Ready'])
        elif days_ago > 2:
            status = random.choice(['Assigned', 'Repairing'])
        else:
            status = random.choice(['Intake', 'Assigned'])

        tech = random.choice(techs)
        billing = random.choice([5000, 8000, 12000, 15000, 25000, 35000, 65000, 85000, 120000])

        r = Repair(
            client_name=name,
            client_phone=phone,
            device_info=device,
            primary_tech_id=tech.id,
            current_tech_id=tech.id,
            status=status,
            total_billing=billing if status in ('Ready', 'Collected') else 0,
            checked_in_at=checked_in,
            completed_at=checked_in + timedelta(days=random.randint(2, 7)) if status == 'Collected' else None,
        )
        db.session.add(r)
        repairs.append(r)

    db.session.flush()

    # ── Parts Allocations ──
    for repair in repairs:
        if repair.status in ('Repairing', 'QA', 'Ready', 'Collected'):
            # Allocate 1-2 parts to this repair
            num_parts = random.randint(1, 2)
            used_parts = random.sample(parts, min(num_parts, len(parts)))
            for part in used_parts:
                pl = PartsLog(
                    job_id=repair.id,
                    part_id=part.id,
                    qty=1,
                    allocated_to=repair.current_tech_id,
                )
                db.session.add(pl)

    db.session.commit()
    return True
