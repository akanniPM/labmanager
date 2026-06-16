from flask import Blueprint, render_template
from app.models import InventoryItem

catalog_bp = Blueprint('catalog', __name__)

@catalog_bp.route('/')
def index():
    # Fetch all items in inventory to display in the shop catalog
    items = InventoryItem.query.all()
    return render_template('catalog.html', items=items)

@catalog_bp.route('/cart')
def cart():
    return render_template('cart.html')
