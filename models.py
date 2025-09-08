from extensions import db
from datetime import datetime, date
from sqlalchemy.orm import relationships
import random

class Dealer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(250))
    city = db.Column(db.String(100))
    state = db.Column(db.String(100))        # New
    country = db.Column(db.String(100))      # New
    pincode = db.Column(db.String(20))       # New
    telephone = db.Column(db.String(50))     # landline
    mobile = db.Column(db.String(50))
    email = db.Column(db.String(120))
    gst_no = db.Column(db.String(50))
    bank_name = db.Column(db.String(100))
    account_no = db.Column(db.String(100))
    ifsc_code = db.Column(db.String(50))
    materials = db.relationship('Storage', back_populates='dealer', lazy = 'dynamic')

class ProductMaterial(db.Model):
    __tablename__ = 'product_material'
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), primary_key=True)
    storage_id = db.Column(db.Integer, db.ForeignKey('storage.id'), primary_key=True)
    quantity_needed = db.Column(db.Integer, nullable=False, default=1)

    product = db.relationship('Product', back_populates='product_materials')
    storage = db.relationship('Storage', back_populates='product_materials')

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_name = db.Column(db.String(128), nullable=False)
    product_description = db.Column(db.Text)
    section_name = db.Column(db.String(128))

    product_materials = db.relationship('ProductMaterial', back_populates='product', cascade='all, delete-orphan')

class Storage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    base_name = db.Column(db.String(128))
    defined_name_with_spec = db.Column(db.String(256))
    brand = db.Column(db.String(128))
    hsn_code = db.Column(db.String(32))
    dealer_id = db.Column(db.Integer, db.ForeignKey('dealer.id'))  # Foreign key to Dealer
    dealer = db.relationship('Dealer', back_populates='materials')
    tax = db.Column(db.Float)
    price = db.Column(db.Float)  # <-- New price column added
    current_stock = db.Column(db.Float)
    units = db.Column(db.String(32))
    # Many-to-many with Product
    product_materials = db.relationship('ProductMaterial', back_populates='storage', cascade='all, delete-orphan')

# models.py - Updated BOM models

class BOM(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'))
    product_quantity = db.Column(db.Integer)
    consignee = db.Column(db.String(128))
    date = db.Column(db.Date, default=date.today)
    status = db.Column(db.String(20), default='pending')
    completion_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.Text)
    product = db.relationship('Product', backref='boms')
    
    # Add a unique identifier to prevent conflicts
    bom_identifier = db.Column(db.String(50), unique=True, nullable=False)
    
    def __init__(self, **kwargs):
        super(BOM, self).__init__(**kwargs)
        # Generate a unique identifier for each BOM
        if not self.bom_identifier:
            self.bom_identifier = f"BOM-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{random.randint(1000, 9999)}"
    
    @property
    def total_required_materials(self):
        return sum(m.quantity_required for m in self.materials)
    
    @property
    def total_provided_materials(self):
        # Only count supplies for this specific BOM
        provided = 0
        for transaction in self.supply_transactions:
            for item in transaction.supply_items:
                provided += item.quantity_provided
        return provided
    
    @property
    def progress_percentage(self):
        if self.total_required_materials == 0:
            return 0
        return (self.total_provided_materials / self.total_required_materials) * 100


class BOMMaterial(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bom_id = db.Column(db.Integer, db.ForeignKey('bom.id'))
    storage_id = db.Column(db.Integer, db.ForeignKey('storage.id'))
    quantity_required = db.Column(db.Float)
    quantity_provided = db.Column(db.Float, default=0)
    is_fully_provided = db.Column(db.Boolean, default=False)
    
    bom = db.relationship('BOM', backref=db.backref('materials', lazy=True, cascade='all, delete-orphan'))
    storage = db.relationship('Storage')


class BOMSupplyTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bom_id = db.Column(db.Integer, db.ForeignKey('bom.id'))
    supply_date = db.Column(db.Date, default=date.today)
    supply_type = db.Column(db.String(20))  # initial, follow-up
    notes = db.Column(db.Text)
    
    bom = db.relationship('BOM', backref=db.backref('supply_transactions', lazy=True, cascade='all, delete-orphan'))


class BOMSupplyItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('bom_supply_transaction.id'))
    bom_id = db.Column(db.Integer, db.ForeignKey('bom.id'))  # Add direct reference to BOM
    storage_id = db.Column(db.Integer, db.ForeignKey('storage.id'))
    quantity_provided = db.Column(db.Float)
    
    transaction = db.relationship('BOMSupplyTransaction', backref=db.backref('supply_items', lazy=True, cascade='all, delete-orphan'))
    storage = db.relationship('Storage')
    bom = db.relationship('BOM')  # Direct relationship to BOM

# In models.py

# Add these new models to your existing models.py
class CompanyBranch(db.Model):
    __tablename__ = 'company_branches'
    
    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(120), nullable=False)
    branch_name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(250), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(100), nullable=False)
    pincode = db.Column(db.String(20), nullable=False)
    gst_no = db.Column(db.String(50), nullable=False)
    state_code = db.Column(db.String(10), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    branch_indicator = db.Column(db.String(1), nullable=False)
    
    def __repr__(self):
        return f'<CompanyBranch {self.branch_name}>'


class Consignee(db.Model):
    __tablename__ = 'consignees'
    
    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(120), nullable=False)
    branch_name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(250), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(100), nullable=False)
    pincode = db.Column(db.String(20), nullable=False)
    gst_no = db.Column(db.String(50), nullable=False)
    state_code = db.Column(db.String(10), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    branch_indicator = db.Column(db.String(1), nullable=False)
    
    def __repr__(self):
        return f'<Consignee {self.branch_name}>'


# Update the PurchaseOrder model to include branch references
class PurchaseOrder(db.Model):
    po_no = db.Column(db.Integer, primary_key=True)
    dealer_id = db.Column(db.Integer, db.ForeignKey('dealer.id'))
    dealer = db.relationship('Dealer', backref='purchase_orders')
    date = db.Column(db.Date, default=date.today)
    status = db.Column(db.String(20))  # sent, waiting, unsent, received
    notes = db.Column(db.Text)
    discount = db.Column(db.Float, default=0.0)
    
    # Add branch references
    invoice_branch_id = db.Column(db.Integer, db.ForeignKey('company_branches.id'))
    consignee_id = db.Column(db.Integer, db.ForeignKey('consignees.id'))
    
    invoice_branch = db.relationship('CompanyBranch', foreign_keys=[invoice_branch_id])
    consignee = db.relationship('Consignee', foreign_keys=[consignee_id])
    
    # Computed properties
    @property
    def total_quantity(self):
        return sum(item.quantity for item in self.items)
    
    @property
    def subtotal(self):
        return sum(item.price * item.quantity for item in self.items)
    
    @property
    def tax_amount(self):
        return self.subtotal * 0.1  # 10% tax
    
    @property
    def discount_amount(self):
        return self.subtotal * (self.discount / 100)
    
    @property
    def grand_total(self):
        return self.subtotal + self.tax_amount - self.discount_amount
    
    @property
    def total(self):
        return self.subtotal  # For backward compatibility with templates
    
    # Voucher number with year format
    @property
    def voucher_number(self):
        current_year = self.date.year % 100
        next_year = current_year + 1
        return f"PO-{self.invoice_branch.branch_indicator if self.invoice_branch else 'N'}-{self.po_no}-{current_year}-{next_year}"

class PurchaseOrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    po_no = db.Column(db.Integer, db.ForeignKey('purchase_order.po_no'))
    material_id = db.Column(db.Integer, db.ForeignKey('storage.id'))
    material_name = db.Column(db.String(256))
    spec = db.Column(db.String(256))
    brand = db.Column(db.String(128))
    dealer_name = db.Column(db.String(120))
    quantity = db.Column(db.Integer)
    price = db.Column(db.Float)
    unit = db.Column(db.String(50))
    
    purchase_order = db.relationship('PurchaseOrder', backref='items')
    material = db.relationship('Storage')
    
    # Remove the material-specific fields as they're now in PurchaseOrderItem
    # material_name, brand, qty, price, discount, total, gst, grand_total


class MaterialInward(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    po_no = db.Column(db.Integer, db.ForeignKey('purchase_order.po_no'))
    po = db.relationship('PurchaseOrder')
    dealer_name = db.Column(db.String(128))
    po_date = db.Column(db.Date)
    date_of_inward = db.Column(db.Date, default=date.today)
    bill_no = db.Column(db.String(64))
    bill_date = db.Column(db.Date)
    cost = db.Column(db.Float)
    payment_method = db.Column(db.String(64))  # cash paid, bank transfer
    pending_materials = db.Column(db.Text)     # serialized list (can store json string)

class MaterialOutward(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    material_details = db.Column(db.String(256))
    receiver_section = db.Column(db.String(128))  # In-company section or Branch outward
    qty = db.Column(db.Integer)
    date = db.Column(db.Date, default=date.today)
    reason = db.Column(db.String(256))

class Section(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    section_name = db.Column(db.String(128))
    products_they_create = db.Column(db.Text)  # can store JSON or plain text
    inventory_details = db.Column(db.Text)     # can store JSON or plain text
    product_development_status = db.Column(db.String(256))

