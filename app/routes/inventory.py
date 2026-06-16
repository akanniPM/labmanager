"""Inventory management routes."""
import json
import io
import urllib.request
from pypdf import PdfReader
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from app import db
from app.models import InventoryItem
from app.routes.auth import admin_required

inventory_bp = Blueprint('inventory', __name__)

@inventory_bp.before_request
@admin_required
def before_request():
    pass


@inventory_bp.route('/')
def list_inventory():
    """List all inventory items with stock levels."""
    sort = request.args.get('sort', 'name')
    show_low = request.args.get('low_stock', '')

    query = InventoryItem.query

    if show_low:
        query = query.filter(InventoryItem.qty_in_stock <= InventoryItem.threshold_alert)

    if sort == 'stock':
        query = query.order_by(InventoryItem.qty_in_stock.asc())
    elif sort == 'price':
        query = query.order_by(InventoryItem.selling_price.desc())
    else:
        query = query.order_by(InventoryItem.part_name)

    items = query.all()
    low_stock_count = InventoryItem.query.filter(
        InventoryItem.qty_in_stock <= InventoryItem.threshold_alert
    ).count()

    return render_template('inventory.html',
                           items=items,
                           sort=sort,
                           show_low=show_low,
                           low_stock_count=low_stock_count)


@inventory_bp.route('/', methods=['POST'])
def create_item():
    """Add a new inventory item."""
    part_name = request.form.get('part_name', '').strip()
    qty = int(request.form.get('qty_in_stock', 0))
    unit_cost = float(request.form.get('unit_cost', 0))
    selling_price = float(request.form.get('selling_price', 0))
    threshold = int(request.form.get('threshold_alert', 3))

    if not part_name:
        flash('Part name is required.', 'error')
        return redirect(url_for('inventory.list_inventory'))

    if InventoryItem.query.filter_by(part_name=part_name).first():
        flash('This part already exists in the catalog.', 'error')
        return redirect(url_for('inventory.list_inventory'))

    item = InventoryItem(
        part_name=part_name,
        qty_in_stock=qty,
        unit_cost=unit_cost,
        selling_price=selling_price,
        threshold_alert=threshold,
    )
    db.session.add(item)
    db.session.commit()

    flash(f'{part_name} added to inventory!', 'success')
    return redirect(url_for('inventory.list_inventory'))


@inventory_bp.route('/<item_id>/restock', methods=['POST'])
def restock(item_id):
    """Restock an inventory item."""
    item = InventoryItem.query.get_or_404(item_id)
    qty = int(request.form.get('qty', 0))

    if qty > 0:
        item.qty_in_stock += qty
        db.session.commit()
        flash(f'{item.part_name} restocked with {qty} units. New total: {item.qty_in_stock}', 'success')
    else:
        flash('Restock quantity must be greater than 0.', 'error')

    return redirect(url_for('inventory.list_inventory'))


@inventory_bp.route('/import')
def import_invoice():
    """Render PDF purchase invoice upload page."""
    return render_template('import_invoice.html')


@inventory_bp.route('/import/parse', methods=['POST'])
def parse_invoice():
    """Extract text from PDF purchase invoice and query Gemini API to parse items."""
    if 'invoice_file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file uploaded'}), 400
        
    file = request.files['invoice_file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'Empty file selected'}), 400
        
    if not file.filename.lower().endswith('.pdf'):
        return jsonify({'status': 'error', 'message': 'Only PDF files are supported'}), 400
        
    try:
        # Read PDF content
        pdf_stream = io.BytesIO(file.read())
        reader = PdfReader(pdf_stream)
        extracted_text = ""
        
        # Extract text from each page
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                extracted_text += f"\n--- PAGE {i+1} ---\n" + page_text
                
        if not extracted_text.strip():
            return jsonify({'status': 'error', 'message': 'No text could be extracted from this PDF. Please ensure it is a text-based invoice.'}), 400
            
        # Get Gemini API key — check API_KEY first, then GEMINI_API_KEY as fallback
        import os as _os
        import time
        gemini_api_key = _os.environ.get('API_KEY', '').strip() or _os.environ.get('GEMINI_API_KEY', '').strip()
        
        current_app.logger.info(f"Loaded gemini_api_key from env. Length: {len(gemini_api_key)}, Starts with: {gemini_api_key[:10] if gemini_api_key else 'None'}")
        
        if not gemini_api_key:
            # Fallback to simulated extraction for demo/development
            mock_data = {
                'supplier_name': 'Skyline Spares Wholesaler',
                'invoice_number': f'INV-2026-MOCK-{int(time.time())}',
                'total_cost': 62000.0,
                'items': [
                    {'part_name': 'iPhone 11 Screen', 'qty': 5, 'unit_cost': 10000.0},
                    {'part_name': 'iPhone 11 Battery', 'qty': 8, 'unit_cost': 1500.0}
                ]
            }
            return jsonify({
                'status': 'success', 
                'data': mock_data, 
                'note': 'Demo Mode — no GEMINI_API_KEY set. Returned simulated data. Add GEMINI_API_KEY to .env for real AI parsing.'
            })
            
        # Query Gemini API via REST endpoint
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        prompt = (
            "Parse the following extracted text from a purchase invoice. "
            "Extract the: Supplier Name, Invoice Number, Total Cost, and list of items purchased "
            "(each item must have part_name, qty, and unit_cost). "
            "Standardize the part names where possible. "
            "Return ONLY a raw JSON structure matching this format, with no markdown formatting or backticks:\n"
            "{\n"
            "  \"supplier_name\": \"string\",\n"
            "  \"invoice_number\": \"string\",\n"
            "  \"total_cost\": number,\n"
            "  \"items\": [{\"part_name\": \"string\", \"qty\": number, \"unit_cost\": number}]\n"
            "}\n\n"
            f"Extracted Invoice Text:\n{extracted_text}"
        )
        
        req_data = {
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        }
        
        payload = json.dumps(req_data).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                'Content-Type': 'application/json',
                'x-goog-api-key': gemini_api_key
            }
        )
        
        # Retry loop for rate limiting (429)
        max_retries = 3
        for attempt in range(max_retries):
            try:
                with urllib.request.urlopen(req, timeout=30) as res:
                    res_json = json.loads(res.read().decode('utf-8'))
                    gemini_text = res_json['candidates'][0]['content']['parts'][0]['text'].strip()
                    
                    # Clean up markdown formatting if Gemini wrapped it in a markdown json codeblock
                    if gemini_text.startswith('```'):
                        lines = gemini_text.split('\n')
                        if lines[0].startswith('```json') or lines[0].startswith('```'):
                            gemini_text = '\n'.join(lines[1:-1])
                            
                    parsed_data = json.loads(gemini_text)
                    return jsonify({'status': 'success', 'data': parsed_data})
                    
            except urllib.error.HTTPError as e:
                error_body = e.read().decode('utf-8')
                current_app.logger.error(f"Gemini API HTTP Error (attempt {attempt+1}): {e.code} - {error_body}")
                
                if e.code == 429 and attempt < max_retries - 1:
                    # Rate limited — wait and retry
                    time.sleep(2 ** attempt)  # 1s, 2s, 4s backoff
                    # Rebuild request since the stream was consumed
                    req = urllib.request.Request(
                        url, data=payload,
                        headers={'Content-Type': 'application/json', 'x-goog-api-key': gemini_api_key}
                    )
                    continue
                    
                return jsonify({'status': 'error', 'message': f'Gemini API error ({e.code}): {e.reason}. Try again in a moment.'}), 500
                
    except Exception as e:
        current_app.logger.error(f"Error parsing PDF invoice: {e}")
        return jsonify({'status': 'error', 'message': f'Parsing failed: {str(e)}'}), 500


@inventory_bp.route('/import/confirm', methods=['POST'])
def import_confirm():
    """Commit confirmed invoice items and record the wholesale receipt."""
    supplier_name = request.form.get('supplier_name', '').strip()
    invoice_number = request.form.get('invoice_number', '').strip()
    total_cost = float(request.form.get('total_cost', 0.0))
    
    items_json = request.form.get('items_json', '[]')
    try:
        items = json.loads(items_json)
    except ValueError:
        flash('Invalid items payload format.', 'error')
        return redirect(url_for('inventory.import_invoice'))
        
    if not supplier_name or not invoice_number:
        flash('Supplier name and invoice number are required.', 'error')
        return redirect(url_for('inventory.import_invoice'))
        
    from app.models import WholesaleReceipt
    
    # Check for duplicates
    existing = WholesaleReceipt.query.filter_by(invoice_number=invoice_number).first()
    if existing:
        flash(f'Invoice {invoice_number} has already been imported.', 'error')
        return redirect(url_for('inventory.import_invoice'))
        
    try:
        added_count = 0
        updated_count = 0
        
        # Process items
        for item in items:
            part_name = item.get('part_name', '').strip()
            qty = int(item.get('qty', 0))
            unit_cost = float(item.get('unit_cost', 0.0))
            selling_price = float(item.get('selling_price', 0.0))
            
            if not part_name or qty <= 0 or unit_cost <= 0.0:
                continue
                
            # Check existing case-insensitive
            inventory_item = db.session.query(InventoryItem).filter(
                db.func.lower(InventoryItem.part_name) == part_name.lower().strip()
            ).first()
            
            if inventory_item:
                inventory_item.qty_in_stock += qty
                inventory_item.unit_cost = unit_cost
                inventory_item.selling_price = max(inventory_item.selling_price, selling_price)
                updated_count += 1
            else:
                new_item = InventoryItem(
                    part_name=part_name,
                    qty_in_stock=qty,
                    unit_cost=unit_cost,
                    selling_price=selling_price,
                    threshold_alert=3
                )
                db.session.add(new_item)
                added_count += 1
                
        # Log receipt
        receipt = WholesaleReceipt(
            supplier_name=supplier_name,
            invoice_number=invoice_number,
            total_cost=total_cost,
            items_parsed=json.dumps(items)
        )
        db.session.add(receipt)
        db.session.commit()
        
        flash(f'Successfully imported invoice {invoice_number}! Added {added_count} new parts, restocked {updated_count} existing parts.', 'success')
        return redirect(url_for('inventory.list_inventory'))
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Failed to confirm restock invoice: {e}")
        flash(f"Database error during restock: {str(e)}", "error")
        return redirect(url_for('inventory.import_invoice'))
