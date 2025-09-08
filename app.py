#from flask import Flask
#from models import db
#app = Flask(__name__)
#app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
#app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
#db.init_app(app)

#with app.app_context():
#    db.create_all()

#@app.route('/')
#def index():
#    return "Welcome to Inventory Management System"

#if __name__ == '__main__':
#    with app.app_context():
#        db.create_all()
#    app.run(debug=True)
import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Response
from models import Storage, Dealer, Product, ProductMaterial, BOM, BOMMaterial, BOMSupplyTransaction, BOMSupplyItem, PurchaseOrder, PurchaseOrderItem, CompanyBranch, Consignee, MaterialInward, MaterialOutward, Section
from extensions import db
from flask_migrate import Migrate
from sqlalchemy import or_
from datetime import datetime, date
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from io import BytesIO
import csv
from sqlalchemy.orm import joinedload
from xhtml2pdf import pisa


app = Flask(__name__, template_folder='templates/')

# Database setup
basedir = os.path.abspath(os.path.dirname(__file__))
db_path = os.path.join(basedir, 'instance', 'inventory.db')

# Ensure the instance folder exists
os.makedirs(os.path.join(basedir, 'instance'), exist_ok=True)

app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{db_path}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = '9f8c2a4e3b9d1f2e5a6c7b8d9e0f1a2b'  # required for flash messages

# Initialize db with app
db.init_app(app)
migrate = Migrate(app, db)

@app.route('/')
def index():
    return "Inventory Management System Home Page"

# Dealers Routes

@app.route('/dealers')
def list_dealers():
    search_query = request.args.get('q', '').strip()
    if search_query:
        dealers = Dealer.query.filter(Dealer.name.ilike(f'%{search_query}%')).all()
    else:
        dealers = Dealer.query.all()
    return render_template('dealers.html', dealers=dealers)

@app.route('/dealer/add', methods=['GET', 'POST'])
def add_dealer():
    if request.method == 'POST':
        new_dealer = Dealer(
            name=request.form['name'],
            address=request.form.get('address'),
            city=request.form.get('city'),
            state=request.form.get('state'),
            country=request.form.get('country'),
            pincode=request.form.get('pincode'),
            telephone=request.form.get('telephone'),
            mobile=request.form.get('mobile'),
            email=request.form.get('email'),
            gst_no=request.form.get('gst_no'),
            bank_name=request.form.get('bank_name'),
            account_no=request.form.get('account_no'),
            ifsc_code=request.form.get('ifsc_code')
        )
        db.session.add(new_dealer)
        db.session.commit()
        flash('Dealer added successfully.')
        return redirect(url_for('list_dealers'))
    return render_template('add_dealer.html')


@app.route('/dealer/edit/<int:id>', methods=['GET', 'POST'])
def edit_dealer(id):
    dealer = Dealer.query.get_or_404(id)
    if request.method == 'POST':
        dealer.name = request.form['name']
        dealer.address = request.form.get('address')
        dealer.city = request.form.get('city')
        dealer.state = request.form.get('state')
        dealer.country = request.form.get('country')
        dealer.pincode = request.form.get('pincode')
        dealer.telephone = request.form.get('telephone')
        dealer.mobile = request.form.get('mobile')
        dealer.email = request.form.get('email')
        dealer.gst_no = request.form.get('gst_no')
        dealer.bank_name = request.form.get('bank_name')
        dealer.account_no = request.form.get('account_no')
        dealer.ifsc_code = request.form.get('ifsc_code')
        db.session.commit()
        flash('Dealer updated successfully.')
        return redirect(url_for('list_dealers'))
    return render_template('edit_dealer.html', dealer=dealer)

@app.route('/dealer/delete/<int:id>', methods=['POST'])
def delete_dealer(id):
    dealer = Dealer.query.get_or_404(id)
    db.session.delete(dealer)
    db.session.commit()
    flash('Dealer deleted successfully.')
    return redirect(url_for('list_dealers'))

# Storage Routes

@app.route('/storage')
def list_storage():
    q = request.args.get('q', '').strip()
    if q:
        storages = Storage.query.filter(
            Storage.base_name.ilike(f'%{q}%') |
            Storage.brand.ilike(f'%{q}%') |
            Storage.defined_name_with_spec.ilike(f'%{q}%')
        ).all()
    else:
        storages = Storage.query.all()
    return render_template('list_storage.html', storages=storages)

UNITS_LIST = ["Nos", "Kgs", "mm", "cm", "liters", "meters", "pieces", "packs"]

@app.route('/storage/add', methods=['GET', 'POST'])
def add_storage():
    dealers = Dealer.query.all()
    if request.method == 'POST':
        storage = Storage(
            base_name=request.form['base_name'],
            defined_name_with_spec=request.form.get('defined_name_with_spec'),
            brand=request.form.get('brand'),
            hsn_code=request.form.get('hsn_code'),
            dealer_id=request.form.get('dealer_id') or None,
            tax=float(request.form.get('tax') or 0),
            current_stock=float(request.form.get('current_stock') or 0),
            units=request.form.get('units'),
            price=float(request.form.get('price') or 0),  # New price field handling
        )
        db.session.add(storage)
        db.session.commit()
        flash('Storage added successfully!')
        return redirect(url_for('list_storage'))
    return render_template('add_storage.html', dealers=dealers, units_list=UNITS_LIST)

@app.route('/storage/edit/<int:id>', methods=['GET', 'POST'])
def edit_storage(id):
    storage = Storage.query.get_or_404(id)
    dealers = Dealer.query.all()
    if request.method == 'POST':
        storage.base_name = request.form['base_name']
        storage.defined_name_with_spec = request.form.get('defined_name_with_spec')
        storage.brand = request.form.get('brand')
        storage.hsn_code = request.form.get('hsn_code')
        storage.dealer_id = request.form.get('dealer_id') or None
        storage.tax = float(request.form.get('tax') or 0)
        storage.current_stock = float(request.form.get('current_stock') or 0)
        storage.units = request.form.get('units')
        storage.price = float(request.form.get('price') or 0)  # Handle price update here
        db.session.commit()
        flash('Storage updated!')
        return redirect(url_for('list_storage'))
    return render_template('edit_storage.html', storage=storage, dealers=dealers, units_list=UNITS_LIST)

@app.route('/storage/details/<int:storage_id>')
def storage_details(storage_id):
    storage = Storage.query.get_or_404(storage_id)
    data = {
        "base_name": storage.base_name,
        "defined_name_with_spec": storage.defined_name_with_spec,
        "brand": storage.brand,
        "hsn_code": storage.hsn_code,
        "tax": storage.tax,
        "current_stock": storage.current_stock,
        "units": storage.units,
        "price": storage.price,
        "dealer": storage.dealer.name if storage.dealer else "N/A"
    }
    return jsonify(data)

# Search storage route - KEEP ONLY THIS ONE
@app.route('/search_storage')
def search_storage():
    q = request.args.get('q', '').strip()
    product_id = request.args.get('product_id', type=int)
    
    # Get already selected material IDs for this product
    selected_ids = []
    selected_quantities = {}
    if product_id:
        product = Product.query.get(product_id)
        if product:
            selected_ids = [pm.storage_id for pm in product.product_materials]
            selected_quantities = {pm.storage_id: pm.quantity_needed for pm in product.product_materials}
    
    # Query storages based on search term
    if q:
        storages = Storage.query.filter(
            or_(
                Storage.defined_name_with_spec.ilike(f'%{q}%'),
                Storage.base_name.ilike(f'%{q}%'),
                Storage.brand.ilike(f'%{q}%')
            )
        ).all()
    else:
        storages = Storage.query.limit(10).all()  # Limit results when no search term
    
    # Build storage map for template
    storage_map = {s.id: s for s in storages}
    
    return render_template(
        '_storage_items.html',
        storages=storages,
        storage_map=storage_map,
        selected_ids=selected_ids,
        selected_quantities=selected_quantities
    )

@app.route('/storage/delete/<int:id>', methods=['POST'], endpoint='delete_storage')
def delete_storage(id):
    storage = Storage.query.get_or_404(id)
    db.session.delete(storage)
    db.session.commit()
    flash('Storage deleted successfully!')
    return redirect(url_for('list_storage'))


# Product Routes

@app.route('/product')
def list_product():
    products = Product.query.all()
    return render_template('list_product.html', products=products)

@app.route('/product/add', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        # Get selected material IDs and quantities from form
        selected_ids = request.form.getlist('raw_materials')
        product_materials = []
        
        for storage_id in selected_ids:
            qty = request.form.get(f'quantity_{storage_id}', type=int)
            if qty and qty > 0:
                pm = ProductMaterial(storage_id=int(storage_id), quantity_needed=qty)
                product_materials.append(pm)

        new_product = Product(
            product_name=request.form['product_name'],
            product_description=request.form.get('product_description'),
            section_name=request.form.get('section_name'),
            product_materials=product_materials
        )
        
        db.session.add(new_product)
        db.session.commit()
        flash('Product added successfully')
        return redirect(url_for('list_product'))
    
    return render_template('add_product.html')

@app.route('/product/edit/<int:id>', methods=['GET', 'POST'])
def edit_product(id):
    product = Product.query.get_or_404(id)
    
    # Build storage map for the template
    storages = Storage.query.all()
    storage_map = {s.id: s for s in storages}
    
    # Get selected quantities
    selected_quantities = {pm.storage_id: pm.quantity_needed for pm in product.product_materials}

    if request.method == 'POST':
        product.product_name = request.form['product_name']
        product.product_description = request.form.get('product_description')
        product.section_name = request.form.get('section_name')

        # Get the assigned materials from hidden fields
        assigned_materials = {}
        for key, value in request.form.items():
            if key.startswith('material_'):
                storage_id = int(key.split('_')[1])
                assigned_materials[storage_id] = int(value)
        
        # Update product materials
        current_materials = {pm.storage_id: pm for pm in product.product_materials}
        
        # Add or update materials
        for storage_id, quantity in assigned_materials.items():
            if storage_id in current_materials:
                # Update quantity
                current_materials[storage_id].quantity_needed = quantity
            else:
                # Add new material
                pm = ProductMaterial(storage_id=storage_id, quantity_needed=quantity)
                product.product_materials.append(pm)
        
        # Remove materials that are no longer assigned
        assigned_ids = set(assigned_materials.keys())
        current_ids = set(current_materials.keys())
        for storage_id in current_ids - assigned_ids:
            pm_to_remove = current_materials[storage_id]
            product.product_materials.remove(pm_to_remove)

        db.session.commit()
        flash('Product updated successfully')
        return redirect(url_for('list_product'))

    return render_template('edit_product.html', product=product, storage_map=storage_map, selected_quantities=selected_quantities)


@app.route('/product/get_assigned_materials/<int:product_id>')
def get_assigned_materials(product_id):
    product = Product.query.get_or_404(product_id)
    
    # Build storage map for efficiency
    storages = Storage.query.all()
    storage_map = {s.id: s for s in storages}
    
    html = render_template(
        '_assigned_materials.html',
        product=product,
        storage_map=storage_map
    )
    return jsonify({'html': html})

@app.route('/product/ajax_material_update/<int:product_id>', methods=['POST'])
def ajax_material_update(product_id):
    product = Product.query.get_or_404(product_id)
    data = request.get_json()
    action = data.get('action')
    storage_id = int(data.get('storage_id'))
    quantity = int(data.get('quantity', 0))
    pm_map = {pm.storage_id: pm for pm in product.product_materials}

    if action == 'add':
        if storage_id in pm_map:
            return jsonify({'status': 'duplicate', 'message': 'Material already assigned!'}), 400
        pm = ProductMaterial(storage_id=storage_id, quantity_needed=quantity)
        product.product_materials.append(pm)
    elif action == 'edit':
        if storage_id in pm_map:
            pm_map[storage_id].quantity_needed = quantity
    elif action == 'remove':
        if storage_id in pm_map:
            product.product_materials.remove(pm_map[storage_id])

    db.session.commit()

    selected_quantities = {
        pm.storage_id: pm.quantity_needed for pm in product.product_materials
    }
    storages = Storage.query.all()
    storage_map = {s.id: s for s in storages}   # ✅ Build dictionary

    html = render_template(
        '_assigned_materials.html',
        product=product,
        storage_map=storage_map,
        selected_quantities=selected_quantities
    )
    return jsonify({'html': html})

@app.route('/product/get_material_quantities/<int:product_id>')
def get_material_quantities(product_id):
    product = Product.query.get_or_404(product_id)
    quantities = {}
    
    material_ids = request.args.get('ids', '').split(',')
    for material_id in material_ids:
        if not material_id:
            continue
            
        # Find the product material with this storage_id
        for pm in product.product_materials:
            if str(pm.storage_id) == material_id:
                quantities[material_id] = pm.quantity_needed
                break
    
    return jsonify(quantities)

@app.route('/product/delete/<int:id>', methods=['POST'])
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted.")
    return redirect(url_for('list_product'))

@app.route('/get_materials_details')
def get_materials_details():
    material_ids = request.args.get('ids', '').split(',')
    materials = {}
    
    for material_id in material_ids:
        if not material_id:
            continue
            
        storage = Storage.query.get(int(material_id))
        if storage:
            materials[material_id] = {
                'defined_name_with_spec': storage.defined_name_with_spec,
                'brand': storage.brand,
                'dealer': storage.dealer.name if storage.dealer else 'N/A'
            }
    
    return jsonify(materials)


# List all BOMs
# Enhanced search route with more options
@app.route('/bom')
def list_bom():
    search_query = request.args.get('q', '').strip()
    status_filter = request.args.get('status', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    # Start with base query
    query = BOM.query.join(Product)  # Join with Product for better searching
    
    # Apply search filter if provided
    if search_query:
        query = query.filter(
            or_(
                Product.product_name.ilike(f'%{search_query}%'),
                BOM.consignee.ilike(f'%{search_query}%'),
                BOM.notes.ilike(f'%{search_query}%')
            )
        )
    
    # Apply status filter if provided
    if status_filter:
        query = query.filter(BOM.status == status_filter)
    
    # Apply date filters if provided
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
            query = query.filter(BOM.date >= date_from_obj)
        except ValueError:
            flash('Invalid start date format. Please use YYYY-MM-DD.')
    
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
            query = query.filter(BOM.date <= date_to_obj)
        except ValueError:
            flash('Invalid end date format. Please use YYYY-MM-DD.')
    
    boms = query.order_by(BOM.date.desc()).all()
    
    return render_template('list_bom.html', 
                         boms=boms, 
                         search_query=search_query, 
                         status_filter=status_filter,
                         date_from=date_from,
                         date_to=date_to)


@app.context_processor
def utility_processor():
    from datetime import datetime, date
    return {
        'current_date': date.today(),
        'current_datetime': datetime.now()
    }

# Add this to your app.py
@app.template_filter('dateformat')
def dateformat(value, format='%Y-%m-%d'):
    if value is None:
        return ""
    return value.strftime(format)

# Add new BOM
@app.route('/bom/add', methods=['GET', 'POST'])
def add_bom():
    products = Product.query.all()
    
    if request.method == 'POST':
        try:
            product_id = request.form.get('product_id')
            product_quantity = int(request.form.get('product_quantity', 1))
            consignee = request.form.get('consignee')
            notes = request.form.get('notes')
            
            # Create BOM
            bom = BOM(
                product_id=product_id,
                product_quantity=product_quantity,
                consignee=consignee,
                notes=notes,
                date=date.today(),
                status='pending'
            )
            
            db.session.add(bom)
            db.session.flush()  # Get the bom ID without committing
            
            # Add BOM materials based on product materials
            product = Product.query.get(product_id)
            for pm in product.product_materials:
                bom_material = BOMMaterial(
                    bom_id=bom.id,
                    storage_id=pm.storage_id,
                    quantity_required=pm.quantity_needed * product_quantity
                    # Removed quantity_provided and is_fully_provided as they're no longer in the model
                )
                db.session.add(bom_material)
            
            db.session.commit()
            flash('BOM created successfully!')
            return redirect(url_for('view_bom', bom_id=bom.id))
        
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating BOM: {str(e)}')
    
    return render_template('add_bom.html', products=products)

@app.route('/bom/<int:bom_id>')
def view_bom(bom_id):
    bom = BOM.query.get_or_404(bom_id)
    
    # Calculate provided quantities from this BOM's transactions only
    provided_quantities = {}
    for transaction in bom.supply_transactions:
        for item in transaction.supply_items:
            if item.storage_id not in provided_quantities:
                provided_quantities[item.storage_id] = 0
            provided_quantities[item.storage_id] += item.quantity_provided
    
    # Update BOM material quantities
    for material in bom.materials:
        material.quantity_provided = provided_quantities.get(material.storage_id, 0)
        material.is_fully_provided = material.quantity_provided >= material.quantity_required
    
    # Update BOM status
    all_provided = all(m.is_fully_provided for m in bom.materials)
    if all_provided and bom.status != 'completed':
        bom.status = 'completed'
        bom.completion_date = date.today()
    elif not all_provided and bom.status == 'pending':
        bom.status = 'in-progress'
    
    db.session.commit()
    
    return render_template('view_bom.html', bom=bom)

# app.py - Updated BOM routes

@app.route('/bom/<int:bom_id>/initial_supply', methods=['GET', 'POST'])
def bom_initial_supply(bom_id):
    bom = BOM.query.get_or_404(bom_id)
    
    # Verify this BOM hasn't already had initial supply
    if any(t.supply_type == 'initial' for t in bom.supply_transactions):
        flash('Initial supply has already been recorded for this BOM.', 'error')
        return redirect(url_for('view_bom', bom_id=bom_id))
    
    if request.method == 'POST':
        # Create initial supply transaction
        transaction = BOMSupplyTransaction(
            bom_id=bom_id,
            supply_date=datetime.strptime(request.form.get('supply_date'), '%Y-%m-%d').date(),
            supply_type='initial',
            notes=request.form.get('notes', '')
        )
        
        db.session.add(transaction)
        db.session.flush()  # Get transaction ID without committing
        
        # Add supply items with direct reference to BOM
        for material in bom.materials:
            quantity_provided = request.form.get(f'material_{material.id}', type=float) or 0
            if quantity_provided > 0:
                supply_item = BOMSupplyItem(
                    transaction_id=transaction.id,
                    bom_id=bom_id,  # Direct reference to BOM
                    storage_id=material.storage_id,
                    quantity_provided=quantity_provided
                )
                db.session.add(supply_item)
                
                # Update the material's provided quantity
                material.quantity_provided += quantity_provided
                material.is_fully_provided = material.quantity_provided >= material.quantity_required
        
        db.session.commit()
        flash('Initial supply recorded successfully!', 'success')
        return redirect(url_for('view_bom', bom_id=bom_id))
    
    return render_template('bom_initial_supply.html', bom=bom)


@app.route('/bom/<int:bom_id>/followup_supply', methods=['GET', 'POST'])
def bom_followup_supply(bom_id):
    bom = BOM.query.get_or_404(bom_id)
    
    # Calculate current provided quantities from this BOM only
    provided_quantities = {}
    for transaction in bom.supply_transactions:
        for item in transaction.supply_items:
            if item.storage_id not in provided_quantities:
                provided_quantities[item.storage_id] = 0
            provided_quantities[item.storage_id] += item.quantity_provided
    
    # Calculate pending quantities
    pending_materials = []
    for material in bom.materials:
        provided = provided_quantities.get(material.storage_id, 0)
        pending = material.quantity_required - provided
        if pending > 0:
            pending_materials.append({
                'material': material,
                'provided': provided,
                'pending': pending
            })
    
    if request.method == 'POST':
        # Create follow-up supply transaction
        transaction = BOMSupplyTransaction(
            bom_id=bom_id,
            supply_date=datetime.strptime(request.form.get('supply_date'), '%Y-%m-%d').date(),
            supply_type='follow-up',
            notes=request.form.get('notes', '')
        )
        
        db.session.add(transaction)
        db.session.flush()
        
        # Add supply items with direct reference to BOM
        for material in bom.materials:
            quantity_provided = request.form.get(f'material_{material.id}', type=float) or 0
            if quantity_provided > 0:
                supply_item = BOMSupplyItem(
                    transaction_id=transaction.id,
                    bom_id=bom_id,  # Direct reference to BOM
                    storage_id=material.storage_id,
                    quantity_provided=quantity_provided
                )
                db.session.add(supply_item)
                
                # Update the material's provided quantity
                material.quantity_provided += quantity_provided
                material.is_fully_provided = material.quantity_provided >= material.quantity_required
        
        db.session.commit()
        flash('Follow-up supply recorded successfully!', 'success')
        return redirect(url_for('view_bom', bom_id=bom_id))
    
    return render_template('bom_followup_supply.html', bom=bom, pending_materials=pending_materials)


@app.route('/bom/<int:bom_id>/delete', methods=['POST'])
def delete_bom(bom_id):
    bom = BOM.query.get_or_404(bom_id)
    
    try:
        # Delete all related records
        BOMSupplyItem.query.filter_by(bom_id=bom_id).delete()
        BOMSupplyTransaction.query.filter_by(bom_id=bom_id).delete()
        BOMMaterial.query.filter_by(bom_id=bom_id).delete()
        
        db.session.delete(bom)
        db.session.commit()
        flash('BOM and all related records deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting BOM: {str(e)}', 'error')
    
    return redirect(url_for('list_bom'))

@app.route('/bom/pending')
def pending_boms():
    search_query = request.args.get('q', '').strip()
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    # Get all BOMs with pending materials
    query = BOM.query.filter(BOM.status.in_(['pending', 'in-progress']))
    
    # Apply search filter if provided
    if search_query:
        query = query.filter(
            or_(
                Product.product_name.ilike(f'%{search_query}%'),
                BOM.consignee.ilike(f'%{search_query}%')
            )
        )
    
    # Apply date filters if provided
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
            query = query.filter(BOM.date >= date_from_obj)
        except ValueError:
            flash('Invalid start date format. Please use YYYY-MM-DD.')
    
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
            query = query.filter(BOM.date <= date_to_obj)
        except ValueError:
            flash('Invalid end date format. Please use YYYY-MM-DD.')
    
    boms = query.all()
    
    # Calculate pending materials for each BOM
    bom_pending = []
    for bom in boms:
        provided_quantities = {}
        for transaction in bom.supply_transactions:
            for item in transaction.supply_items:
                if item.storage_id not in provided_quantities:
                    provided_quantities[item.storage_id] = 0
                provided_quantities[item.storage_id] += item.quantity_provided
        
        pending_materials = []
        for material in bom.materials:
            provided = provided_quantities.get(material.storage_id, 0)
            pending = material.quantity_required - provided
            if pending > 0:
                pending_materials.append({
                    'material': material.storage,
                    'required': material.quantity_required,
                    'provided': provided,
                    'pending': pending
                })
        
        if pending_materials:
            bom_pending.append({
                'bom': bom,
                'pending_materials': pending_materials
            })
    
    return render_template('pending_boms.html', bom_pending=bom_pending)




# Update the add_purchase_order route to pre-fill data if material_id is provided
# Add this to your app.py
@app.route('/purchase_orders')
def list_purchase_orders():
    search_query = request.args.get('q', '').strip()
    status_filter = request.args.get('status', '')
    branch_filter = request.args.get('branch', '')
    page = request.args.get('page', 1, type=int)
    
    # Start with base query - ensure we're loading all necessary relationships
    query = PurchaseOrder.query.options(
        joinedload(PurchaseOrder.dealer),
        joinedload(PurchaseOrder.items),
        joinedload(PurchaseOrder.invoice_branch),
        joinedload(PurchaseOrder.consignee)
    )
    
    # Apply search filter if provided
    if search_query:
        query = query.join(PurchaseOrderItem).filter(
            or_(
                PurchaseOrderItem.material_name.ilike(f'%{search_query}%'),
                PurchaseOrder.dealer.has(Dealer.name.ilike(f'%{search_query}%'))
            )
        )
    
    # Apply status filter if provided
    if status_filter:
        query = query.filter(PurchaseOrder.status == status_filter)
    
    # Apply branch filter if provided
    if branch_filter:
        query = query.filter(PurchaseOrder.invoice_branch_id == branch_filter)
    
    # Order by PO number in descending order
    purchase_orders = query.order_by(PurchaseOrder.po_no.desc()).paginate(page=page, per_page=10)
    
    # Get all company branches for filter dropdown
    company_branches = CompanyBranch.query.all()
    
    return render_template('purchase_orders.html', 
                         purchase_orders=purchase_orders,
                         company_branches=company_branches,
                         search_query=search_query, 
                         status_filter=status_filter,
                         branch_filter=branch_filter)

@app.route('/purchase_order/add', methods=['GET', 'POST'])
def add_purchase_order():
    dealers = Dealer.query.all()
    company_branches = CompanyBranch.query.all()
    consignees = Consignee.query.all()
    
    # Get the next PO number
    last_po = PurchaseOrder.query.order_by(PurchaseOrder.po_no.desc()).first()
    next_po_number = last_po.po_no + 1 if last_po else 1

    if request.method == 'POST':
        try:
            dealer_id = request.form.get('dealer_id')
            invoice_branch_id = request.form.get('invoice_branch_id')
            consignee_id = request.form.get('consignee_id')
            consignee_email = request.form.get('consignee_email')
            date_obj = datetime.strptime(request.form.get('date'), '%Y-%m-%d').date() if request.form.get('date') else date.today()
            status = request.form.get('status', 'unsent')
            notes = request.form.get('notes', '')
            discount = float(request.form.get('discount', 0))
            action = request.form.get('action', 'submit')
            
            # Update status based on action
            if action == 'save_draft':
                status = 'unsent'
            elif action == 'submit':
                status = 'sent'

            # Create purchase order
            purchase_order = PurchaseOrder(
                dealer_id=dealer_id,
                invoice_branch_id=invoice_branch_id,
                consignee_id=consignee_id,
                date=date_obj,
                status=status,
                notes=notes,
                discount=discount
            )

            db.session.add(purchase_order)
            db.session.flush()  # To get purchase_order.po_no

            # Process items
            index = 0
            while True:
                material_id = request.form.get(f'items[{index}][material_id]')
                if not material_id:
                    break
                    
                material_name = request.form.get(f'items[{index}][material_name]')
                spec = request.form.get(f'items[{index}][spec]')
                brand = request.form.get(f'items[{index}][brand]')
                dealer_name = request.form.get(f'items[{index}][dealer_name]')
                price = float(request.form.get(f'items[{index}][price]', 0))
                unit = request.form.get(f'items[{index}][unit]')
                quantity = int(request.form.get(f'items[{index}][quantity]', 0))

                # Create purchase order item
                item = PurchaseOrderItem(
                    po_no=purchase_order.po_no,
                    material_id=material_id if material_id else None,
                    material_name=material_name,
                    spec=spec,
                    brand=brand,
                    dealer_name=dealer_name,
                    quantity=quantity,
                    price=price,
                    unit=unit
                )
                db.session.add(item)
                index += 1

            db.session.commit()
            flash('Purchase order created successfully!', 'success')
            return redirect(url_for('list_purchase_orders'))

        except Exception as e:
            db.session.rollback()
            error_msg = f'Error creating purchase order: {str(e)}'
            flash(error_msg, 'error')

    return render_template('add_purchase_order.html', 
                         dealers=dealers, 
                         company_branches=company_branches,
                         consignees=consignees,
                         next_po_number=next_po_number)

# Purchase Order Routes
# Add this new route for material search
@app.route('/search_materials_po')
def search_materials_po():
    q = request.args.get('q', '').strip()
    dealer_id = request.args.get('dealer_id', '')
    
    query = Storage.query
    
    if q:
        query = query.filter(
            or_(
                Storage.defined_name_with_spec.ilike(f'%{q}%'),
                Storage.base_name.ilike(f'%{q}%')
            )
        )
    
    if dealer_id:
        query = query.filter(Storage.dealer_id == dealer_id)
    
    materials = query.limit(20).all()
    
    return render_template('_material_options.html', materials=materials)

# app.py
@app.route('/purchase_order/edit/<int:po_no>', methods=['GET', 'POST'])
def edit_purchase_order(po_no):
    purchase_order = PurchaseOrder.query.options(
        joinedload(PurchaseOrder.items),
        joinedload(PurchaseOrder.dealer)
    ).get_or_404(po_no)
    
    dealers = Dealer.query.all()
    
    if request.method == 'POST':
        try:
            dealer_id = request.form.get('dealer_id')
            date_obj = datetime.strptime(request.form.get('date'), '%Y-%m-%d').date() if request.form.get('date') else purchase_order.date
            status = request.form.get('status', 'unsent')
            notes = request.form.get('notes', '')
            discount = float(request.form.get('discount', 0))
            
            # Update purchase order details
            purchase_order.dealer_id = dealer_id
            purchase_order.date = date_obj
            purchase_order.status = status
            purchase_order.notes = notes
            purchase_order.discount = discount
            
            # Remove existing items
            PurchaseOrderItem.query.filter_by(po_no=po_no).delete()
            
            # Process new items
            index = 0
            while True:
                material_id = request.form.get(f'items[{index}][material_id]')
                if not material_id:
                    break
                    
                material_name = request.form.get(f'items[{index}][material_name]')
                spec = request.form.get(f'items[{index}][spec]')
                brand = request.form.get(f'items[{index}][brand]')
                dealer_name = request.form.get(f'items[{index}][dealer_name]')
                price = float(request.form.get(f'items[{index}][price]', 0))
                unit = request.form.get(f'items[{index}][unit]')
                quantity = int(request.form.get(f'items[{index}][quantity]', 0))

                # Create purchase order item
                item = PurchaseOrderItem(
                    po_no=po_no,
                    material_id=material_id if material_id else None,
                    material_name=material_name,
                    spec=spec,
                    brand=brand,
                    dealer_name=dealer_name,
                    quantity=quantity,
                    price=price,
                    unit=unit
                )
                db.session.add(item)
                index += 1

            db.session.commit()
            flash('Purchase order updated successfully!', 'success')
            return redirect(url_for('list_purchase_orders'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating purchase order: {str(e)}', 'error')
    
    return render_template('edit_purchase_order.html', 
                         purchase_order=purchase_order, 
                         dealers=dealers)

@app.route('/purchase_order/delete/<int:po_no>', methods=['POST'])
def delete_purchase_order(po_no):
    purchase_order = PurchaseOrder.query.get_or_404(po_no)
    
    try:
        db.session.delete(purchase_order)
        db.session.commit()
        flash('Purchase order deleted successfully!')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting purchase order: {str(e)}')
    
    return redirect(url_for('list_purchase_orders'))

@app.route('/purchase_order/details/<int:po_no>')
def purchase_order_details(po_no):
    purchase_order = PurchaseOrder.query.get_or_404(po_no)
    return jsonify({
        "po_no": purchase_order.po_no,
        "dealer": purchase_order.dealer.name if purchase_order.dealer else "N/A",
        "date": purchase_order.date.strftime('%Y-%m-%d'),
        "status": purchase_order.status,
        "notes": purchase_order.notes,
        "total": purchase_order.total,  # This will use the computed property
        "items": [
            {
                "material_name": item.material_name,
                "brand": item.brand,
                "dealer_name": item.dealer_name,
                "quantity": item.quantity,
                "price": item.price,
                "discount": item.discount,
                "total": item.total,
                "gst": item.gst,
                "grand_total": item.grand_total
            } for item in purchase_order.items
        ]
    })

@app.route('/purchase_order/<int:po_no>')
def view_purchase_order(po_no):
    try:
        # Fetch the purchase order with all related data
        purchase_order = PurchaseOrder.query.options(
            joinedload(PurchaseOrder.dealer),
            joinedload(PurchaseOrder.invoice_branch),
            joinedload(PurchaseOrder.consignee),
            joinedload(PurchaseOrder.items)
        ).filter_by(po_no=po_no).first_or_404()
        
        return render_template('view_purchase_order.html', purchase_order=purchase_order)
    except Exception as e:
        flash(f'Error loading purchase order: {str(e)}', 'error')
        return redirect(url_for('list_purchase_orders'))
    
@app.route('/purchase_order/<int:po_no>/pdf')
def generate_po_pdf(po_no):
    purchase_order = PurchaseOrder.query.options(
        joinedload(PurchaseOrder.dealer),
        joinedload(PurchaseOrder.items),
        joinedload(PurchaseOrder.invoice_branch),
        joinedload(PurchaseOrder.consignee)
    ).get_or_404(po_no)
    
    # Convert amount to words
    from num2words import num2words
    amount_in_words = num2words(purchase_order.grand_total, lang='en_IN', to='currency', currency='INR')
    amount_in_words = amount_in_words.replace('euro', 'rupees').replace('cents', 'paise').title()
    
    # Render HTML template
    html_content = render_template('purchase_order_pdf.html', 
                                 purchase_order=purchase_order,
                                 amount_in_words=amount_in_words)
    
    # Generate PDF using xhtml2pdf
    pdf = BytesIO()
    pisa_status = pisa.CreatePDF(html_content, dest=pdf)
    
    if pisa_status.err:
        flash('PDF generation failed', 'error')
        return redirect(url_for('view_purchase_order', po_no=po_no))
    
    pdf.seek(0)
    return Response(pdf, mimetype="application/pdf", headers={
        "Content-Disposition": f"attachment; filename=po_{purchase_order.voucher_number}.pdf"
    })

    # Create PDF
#    buffer = BytesIO()
#    p = canvas.Canvas(buffer, pagesize=letter)
#    width, height = letter
    
    # Add content to PDF
#    p.setFont("Helvetica-Bold", 16)
#    p.drawString(100, height - 100, "PURCHASE ORDER")
    
#    p.setFont("Helvetica", 10)
#    p.drawString(100, height - 130, f"PO Number: {purchase_order.voucher_number}")
#    p.drawString(100, height - 150, f"Date: {purchase_order.date.strftime('%Y-%m-%d')}")
    
    # Add company branch details
#    if purchase_order.invoice_branch:
#        p.drawString(100, height - 180, "INVOICE TO:")
#        p.drawString(100, height - 195, purchase_order.invoice_branch.company_name)
#        p.drawString(100, height - 210, purchase_order.invoice_branch.address)
#        p.drawString(100, height - 225, f"{purchase_order.invoice_branch.city}, {purchase_order.invoice_branch.state} - {purchase_order.invoice_branch.pincode}")
#        p.drawString(100, height - 240, f"GSTIN: {purchase_order.invoice_branch.gst_no}")
    
#    # Add consignee details
#    if purchase_order.consignee:
#        p.drawString(300, height - 180, "CONSIGNEE:")
#        p.drawString(300, height - 195, purchase_order.consignee.company_name)
#        p.drawString(300, height - 210, purchase_order.consignee.address)
#        p.drawString(300, height - 225, f"{purchase_order.consignee.city}, {purchase_order.consignee.state} - {purchase_order.consignee.pincode}")
#        p.drawString(300, height - 240, f"GSTIN: {purchase_order.consignee.gst_no}")
    
    # Add items table
#    y_position = height - 280
#    p.drawString(100, y_position, "DESCRIPTION")
#    p.drawString(250, y_position, "QTY")
#    p.drawString(300, y_position, "PRICE")
#    p.drawString(350, y_position, "TOTAL")
    
#    y_position -= 20
#    for item in purchase_order.items:
#        p.drawString(100, y_position, item.material_name)
#        p.drawString(250, y_position, f"{item.quantity} {item.unit}")
#        p.drawString(300, y_position, f"₹{item.price:.2f}")
#        p.drawString(350, y_position, f"₹{(item.quantity * item.price):.2f}")
#        y_position -= 15
        
        # Add a new page if we're running out of space
#        if y_position < 100:
#            p.showPage()
#            y_position = height - 100
#            p.setFont("Helvetica", 10)
    
    # Add totals
#    y_position -= 20
#    p.drawString(300, y_position, "Subtotal:")
#    p.drawString(350, y_position, f"₹{purchase_order.subtotal:.2f}")
    
#    y_position -= 15
#    p.drawString(300, y_position, "Tax (10%):")
#    p.drawString(350, y_position, f"₹{purchase_order.tax_amount:.2f}")
#    
#    y_position -= 15
#    p.drawString(300, y_position, "Discount:")
#    p.drawString(350, y_position, f"₹{purchase_order.discount_amount:.2f}")
#    
#    y_position -= 15
#    p.setFont("Helvetica-Bold", 12)
#    p.drawString(300, y_position, "Grand Total:")
#    p.drawString(350, y_position, f"₹{purchase_order.grand_total:.2f}")
#    
#    p.showPage()
#    p.save()
#    
#    buffer.seek(0)
#    return Response(buffer, mimetype="application/pdf", headers={
#        "Content-Disposition": f"attachment; filename=po_{purchase_order.voucher_number}.pdf"
#    })


@app.route('/export/purchase_orders/<format>')
def export_purchase_orders(format):
    try:
        # Get filter parameters
        search_query = request.args.get('q', '').strip()
        status_filter = request.args.get('status', '')
        branch_filter = request.args.get('branch', '')
        
        # Build query
        query = PurchaseOrder.query.options(
            joinedload(PurchaseOrder.dealer),
            joinedload(PurchaseOrder.items),
            joinedload(PurchaseOrder.invoice_branch),
            joinedload(PurchaseOrder.consignee)
        )
        
        if search_query:
            query = query.join(PurchaseOrderItem).filter(
                or_(
                    PurchaseOrderItem.material_name.ilike(f'%{search_query}%'),
                    PurchaseOrder.dealer.has(Dealer.name.ilike(f'%{search_query}%'))
                )
            )
        
        if status_filter:
            query = query.filter(PurchaseOrder.status == status_filter)
        
        if branch_filter:
            query = query.filter(PurchaseOrder.invoice_branch_id == branch_filter)
        
        purchase_orders = query.order_by(PurchaseOrder.po_no.desc()).all()
        
        if format == 'csv':
            # Generate CSV
            output = BytesIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow(['PO No', 'Voucher Number', 'Dealer', 'Invoice Branch', 'Consignee Branch', 
                            'Total Quantity', 'Total Amount', 'Date', 'Status'])
            
            # Write data
            for po in purchase_orders:
                writer.writerow([
                    po.po_no,
                    po.voucher_number,
                    po.dealer.name if po.dealer else 'N/A',
                    po.invoice_branch.branch_name if po.invoice_branch else 'N/A',
                    po.consignee.branch_name if po.consignee else 'N/A',
                    po.total_quantity,
                    po.grand_total,
                    po.date.strftime('%Y-%m-%d'),
                    po.status
                ])
            
            output.seek(0)
            return Response(output, mimetype='text/csv', 
                          headers={'Content-Disposition': 'attachment; filename=purchase_orders.csv'})
            
        elif format == 'pdf':
            # Generate PDF
            buffer = BytesIO()
            p = canvas.Canvas(buffer, pagesize=letter)
            width, height = letter
            
            # Add content to PDF
            p.setFont("Helvetica-Bold", 16)
            p.drawString(100, height - 100, "PURCHASE ORDERS EXPORT")
            
            p.setFont("Helvetica", 10)
            y_position = height - 130
            
            for po in purchase_orders:
                if y_position < 100:
                    p.showPage()
                    y_position = height - 100
                    p.setFont("Helvetica", 10)
                
                p.drawString(100, y_position, f"PO: {po.voucher_number} | Dealer: {po.dealer.name if po.dealer else 'N/A'} | Total: ₹{po.grand_total:.2f}")
                y_position -= 15
            
            p.showPage()
            p.save()
            
            buffer.seek(0)
            return Response(buffer, mimetype="application/pdf", 
                          headers={"Content-Disposition": "attachment; filename=purchase_orders.pdf"})
            
        else:
            flash('Invalid export format', 'error')
            return redirect(url_for('list_purchase_orders'))
            
    except Exception as e:
        flash(f'Error exporting purchase orders: {str(e)}', 'error')
        return redirect(url_for('list_purchase_orders'))
    
# Company Branch routes
@app.route('/company_branches')
def list_company_branches():
    search_query = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    
    if search_query:
        branches = CompanyBranch.query.filter(
            or_(
                CompanyBranch.branch_name.ilike(f'%{search_query}%'),
                CompanyBranch.company_name.ilike(f'%{search_query}%'),
                CompanyBranch.city.ilike(f'%{search_query}%')
            )
        ).paginate(page=page, per_page=10)
    else:
        branches = CompanyBranch.query.paginate(page=page, per_page=10)
    
    return render_template('company_branches.html', branches=branches)

@app.route('/company_branch/add', methods=['GET', 'POST'])
def add_company_branch():
    if request.method == 'POST':
        try:
            branch = CompanyBranch(
                company_name=request.form['company_name'],
                branch_name=request.form['branch_name'],
                address=request.form['address'],
                city=request.form['city'],
                state=request.form['state'],
                pincode=request.form['pincode'],
                gst_no=request.form['gst_no'],
                state_code=request.form['state_code'],
                email=request.form['email'],
                branch_indicator=request.form['branch_indicator']
            )
            db.session.add(branch)
            db.session.commit()
            flash('Company branch added successfully!', 'success')
            return redirect(url_for('list_company_branches'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding company branch: {str(e)}', 'error')
    
    return render_template('add_company_branch.html')

@app.route('/company_branch/edit/<int:id>', methods=['GET', 'POST'])
def edit_company_branch(id):
    branch = CompanyBranch.query.get_or_404(id)
    if request.method == 'POST':
        try:
            branch.company_name = request.form['company_name']
            branch.branch_name = request.form['branch_name']
            branch.address = request.form['address']
            branch.city = request.form['city']
            branch.state = request.form['state']
            branch.pincode = request.form['pincode']
            branch.gst_no = request.form['gst_no']
            branch.state_code = request.form['state_code']
            branch.email = request.form['email']
            branch.branch_indicator = request.form['branch_indicator']
            
            db.session.commit()
            flash('Company branch updated successfully!', 'success')
            return redirect(url_for('list_company_branches'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating company branch: {str(e)}', 'error')
    
    return render_template('edit_company_branch.html', branch=branch)

@app.route('/company_branch/delete/<int:id>', methods=['POST'])
def delete_company_branch(id):
    branch = CompanyBranch.query.get_or_404(id)
    try:
        db.session.delete(branch)
        db.session.commit()
        flash('Company branch deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting company branch: {str(e)}', 'error')
    
    return redirect(url_for('list_company_branches'))

# Consignee routes
@app.route('/consignees')
def list_consignees():
    search_query = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    
    if search_query:
        consignees = Consignee.query.filter(
            or_(
                Consignee.branch_name.ilike(f'%{search_query}%'),
                Consignee.company_name.ilike(f'%{search_query}%'),
                Consignee.city.ilike(f'%{search_query}%')
            )
        ).paginate(page=page, per_page=10)
    else:
        consignees = Consignee.query.paginate(page=page, per_page=10)
    
    return render_template('consignees.html', consignees=consignees)

@app.route('/consignee/add', methods=['GET', 'POST'])
def add_consignee():
    if request.method == 'POST':
        try:
            consignee = Consignee(
                company_name=request.form['company_name'],
                branch_name=request.form['branch_name'],
                address=request.form['address'],
                city=request.form['city'],
                state=request.form['state'],
                pincode=request.form['pincode'],
                gst_no=request.form['gst_no'],
                state_code=request.form['state_code'],
                email=request.form['email'],
                branch_indicator=request.form['branch_indicator']
            )
            db.session.add(consignee)
            db.session.commit()
            flash('Consignee added successfully!', 'success')
            return redirect(url_for('list_consignees'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding consignee: {str(e)}', 'error')
    
    return render_template('add_consignee.html')

@app.route('/consignee/edit/<int:id>', methods=['GET', 'POST'])
def edit_consignee(id):
    consignee = Consignee.query.get_or_404(id)
    if request.method == 'POST':
        try:
            consignee.company_name = request.form['company_name']
            consignee.branch_name = request.form['branch_name']
            consignee.address = request.form['address']
            consignee.city = request.form['city']
            consignee.state = request.form['state']
            consignee.pincode = request.form['pincode']
            consignee.gst_no = request.form['gst_no']
            consignee.state_code = request.form['state_code']
            consignee.email = request.form['email']
            consignee.branch_indicator = request.form['branch_indicator']
            
            db.session.commit()
            flash('Consignee updated successfully!', 'success')
            return redirect(url_for('list_consignees'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating consignee: {str(e)}', 'error')
    
    return render_template('edit_consignee.html', consignee=consignee)

@app.route('/consignee/delete/<int:id>', methods=['POST'])
def delete_consignee(id):
    consignee = Consignee.query.get_or_404(id)
    try:
        db.session.delete(consignee)
        db.session.commit()
        flash('Consignee deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting consignee: {str(e)}', 'error')
    
    return redirect(url_for('list_consignees'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
