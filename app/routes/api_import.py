from flask import Blueprint, request, jsonify, current_app
import json
from app import db
from app.models import InventoryItem, WholesaleReceipt

api_import_bp = Blueprint('api_import', __name__)

@api_import_bp.route('/api/admin/inventory/import', methods=['POST'])
def import_inventory():
    # ── 1. Secure Token Authorization Check ──
    api_key = request.headers.get('X-API-Key')
    expected_token = current_app.config.get('FIXFLOW_API_TOKEN')

    if not api_key or api_key != expected_token:
        return jsonify({'status': 'error', 'message': 'Unauthorized. Invalid or missing X-API-Key header.'}), 401

    # ── 2. Payload Validation ──
    data = request.get_json() or {}
    supplier_name = data.get('supplier_name')
    invoice_number = data.get('invoice_number')
    total_cost = data.get('total_cost')
    items = data.get('items', [])

    if not all([supplier_name, invoice_number, total_cost is not None, items]):
        return jsonify({'status': 'error', 'message': 'Missing required fields. Payload must include: supplier_name, invoice_number, total_cost, and items.'}), 400

    # ── 3. Duplicate Invoice Prevention ──
    existing_receipt = WholesaleReceipt.query.filter_by(invoice_number=invoice_number).first()
    if existing_receipt:
        return jsonify({'status': 'error', 'message': f'Conflict. Invoice number {invoice_number} has already been imported.'}), 409

    try:
        added_count = 0
        updated_count = 0
        
        # ── 4. Import / Update Inventory Items ──
        for item in items:
            part_name = item.get('part_name')
            qty = item.get('qty', 0)
            unit_cost = item.get('unit_cost', 0.0)

            if not part_name or qty <= 0 or unit_cost <= 0.0:
                continue # Skip invalid items

            # Case-insensitive name lookup using SQL func.lower
            inventory_item = db.session.query(InventoryItem).filter(
                db.func.lower(InventoryItem.part_name) == part_name.lower().strip()
            ).first()

            if inventory_item:
                # Update existing item
                inventory_item.qty_in_stock += qty
                inventory_item.unit_cost = unit_cost
                # Update selling price with a standard 50% markup if it is higher than the existing price
                calculated_price = round(unit_cost * 1.5, 2)
                inventory_item.selling_price = max(inventory_item.selling_price, calculated_price)
                updated_count += 1
            else:
                # Create a new inventory item
                calculated_price = round(unit_cost * 1.5, 2)
                new_item = InventoryItem(
                    part_name=part_name.strip(),
                    qty_in_stock=qty,
                    unit_cost=unit_cost,
                    selling_price=calculated_price,
                    threshold_alert=3 # Default threshold alert
                )
                db.session.add(new_item)
                added_count += 1

        # ── 5. Log Wholesale Receipt ──
        receipt = WholesaleReceipt(
            supplier_name=supplier_name.strip(),
            invoice_number=invoice_number.strip(),
            total_cost=float(total_cost),
            items_parsed=json.dumps(items)
        )
        db.session.add(receipt)
        
        # Commit database transaction
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Intake invoice processed successfully.',
            'supplier_name': supplier_name,
            'invoice_number': invoice_number,
            'summary': {
                'items_added': added_count,
                'items_updated': updated_count,
                'total_cost': total_cost
            }
        }), 200

    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error importing supply invoice: {e}")
        return jsonify({'status': 'error', 'message': f'Internal Server Error: {str(e)}'}), 500
