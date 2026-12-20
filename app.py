import pandas as pd
import numpy as np
from typing import List
from collections import defaultdict
from werkzeug.utils import secure_filename
import datetime
from flask import Flask, request, render_template, redirect, url_for, flash, abort, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, exists, func, Identity, select, text, NUMERIC, DECIMAL
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase, relationship
from sqlalchemy.dialects.postgresql import insert
from forms import InvetoryReceptionForm, PartNumForm, NewPoForm, LineItemForm
from flask_bootstrap import Bootstrap5

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

app = Flask(__name__)
bootstrap = Bootstrap5(app)
UPLOAD_FOLDER ='uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['SECRET_KEY'] = '7b49dd515846e7783d1ab311a4610cd53cf42bac01d2039bc1313dceb670a40e'
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///supply_chain.db"
db.init_app(app)

class InventoryTransaction(db.Model):
    __tablename__ = "inventory_transaction"

    id:Mapped[int] = mapped_column(primary_key=True)
    part_number:Mapped[str] = mapped_column(String(50))
    recieved_at:Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)
    received_qty:Mapped[float] = mapped_column(Float)
    issued_qty:Mapped[float] = mapped_column(Float)
    supplier:Mapped[str] = mapped_column(String)
    po_number:Mapped[str] = mapped_column(String)
    

class InventoryStock(db.Model):
    __tablename__ = "inventory_on_hand"
    
    id:Mapped[int] = mapped_column(primary_key=True)
    part_number:Mapped[str] = mapped_column(String(50), unique=True)
    on_hand_qty:Mapped[float] = mapped_column(Float)
    last_update:Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)

class PartNumber(db.Model):
    __tablename__ = "part_details"

    id:Mapped[int] = mapped_column(primary_key=True)
    part_number:Mapped[str] = mapped_column(String(50), unique=True)
    supplier:Mapped[str] = mapped_column(String(50))
    lead_time:Mapped[int] = mapped_column(Integer)
    vendor_part_number:Mapped[str] = mapped_column(String(50))
    price:Mapped[float] = mapped_column(Float)
    description:Mapped[str] = mapped_column(String(50))
    addition_date:Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)
    moq:Mapped[str] = mapped_column(String(50))
    family:Mapped[str] = mapped_column(String)
    unit:Mapped[str] = mapped_column(String)

class PurchaseOrder(db.Model):
    __tablename__ = 'purchase_order'
    id:Mapped[int] = mapped_column(Integer, Identity(start=1), primary_key=True)
    po_number:Mapped[str] = mapped_column(String(50))
    po_status:Mapped[str] = mapped_column(String)
    supplier:Mapped[str] = mapped_column(String)
    po_total:Mapped[float] = mapped_column(Float)
    po_creation_date:Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)
    
    line_item:Mapped[List['PoLineItem']] = relationship('PoLineItem', back_populates='po_id')

    def generate_po_number(self):
        self.po_number = f"PO-{self.id:04d}"

class PoLineItem(db.Model):
    __tablename__ = 'line_items'
    id:Mapped[int] = mapped_column(primary_key=True)
    po_id:Mapped[int] = mapped_column(ForeignKey('purchase_order.id'))
    part_number:Mapped[str] = mapped_column(String(50))
    part_description:Mapped[str] = mapped_column(String(50))
    part_qty:Mapped[float] = mapped_column(Float)
    part_received_qty:Mapped[float] = mapped_column(Float)
    part_unit:Mapped[str] = mapped_column(String)
    part_price:Mapped[NUMERIC] = mapped_column(NUMERIC)
    part_line_total:Mapped[NUMERIC] = mapped_column(NUMERIC)

    po:Mapped['PurchaseOrder'] = relationship('PurchaseOrder', back_populates='line_item')



with app.app_context():
    db.create_all()


#Home route
@app.route("/", methods =['GET', 'POST'])
def home():
    po_id = (
        select(PurchaseOrder)
            .order_by(PurchaseOrder.id.desc()).limit(1))
    numbers_of_pos = db.session.execute(po_id).scalar()

    parts = (
        select(PartNumber)
        .order_by(PartNumber.id.desc())
                .limit(1)
    )
    total_parts = db.session.execute(parts).scalar()
    
    amount = (
        select(func.sum(PurchaseOrder.po_total))
    )
    total_amount = db.session.execute(amount).scalar()

    item = (
        select(InventoryTransaction)
        .order_by(InventoryTransaction.id)
    )
    all_items = db.session.execute(item).scalars().all()
    return render_template("index.html", 
                        items=all_items, 
                        numbers_of_pos=numbers_of_pos, 
                        total_amount=total_amount, 
                        total_parts=total_parts)


#Add new part number individually
@app.route("/add_material", methods=['GET','POST'])
def add_material():
    form = PartNumForm()
    
    if form.validate_on_submit():
        new_part = PartNumber(
            part_number = form.part_number.data.upper(),
            vendor_part_number = form.vendor_part_number.data.upper(),
            description = form.description.data,
            lead_time = form.lead_time.data,
            price = form.price.data,
            supplier = form.supplier.data,
            addition_date = form.addition_date.data,
            moq = form.moq.data,
        )
        db.session.add(new_part)
        db.session.commit()
        flash('Material added correctly', 'success')
        return redirect(url_for('add_material'))
    else:
        print(form.errors)
    return render_template("add_material.html", form=form)
    

#Received materials in system
@app.route("/material_reception", methods=['GET','POST'])
def material_reception():
    form = InvetoryReceptionForm()
    po_form = NewPoForm()
    
    
    if request.method == 'POST':
        all_pos=[]
        po_lines = []
        
        #search part number
        if "submit" in request.form:
            input_part_number = form.part_number.data
            #input_po_receipt = form.po_receipt.data
            if input_part_number:
                part = (select(PartNumber)
                        .where(PartNumber.part_number == input_part_number))
                part_exists = db.session.execute(part).scalar()
                print(f"Part {part_exists}")
                if not part_exists:
                    flash(f"Ther is no PO with this part number: {input_part_number}", "danger")
                    return render_template("material_reception.html", form=form, all_pos=all_pos, view='po_list')
                
                if part_exists:
                    
                    pos = (select(PurchaseOrder)
                            .join(PoLineItem)
                            .where(PoLineItem.part_number==input_part_number, 
                                PurchaseOrder.po_status=='Open')
                            )
                    all_pos = db.session.execute(pos).scalars().all()
                    print(f'List of POs {all_pos}')
                    #part_supplier = part_exists.supplier
                    #print(request.form)
            
            return render_template("material_reception.html", form=form, all_pos=all_pos, view='po_list')

        elif "selected_po" in request.form:
                
                # print("CLICK DETECTADO")
                # print(request.form)
                selected_po_id = request.form.get("selected_po")
                print(f"PO = {selected_po_id}")
                if selected_po_id:
                    purchase_order = (select(PurchaseOrder)
                                    .where(PurchaseOrder.id==selected_po_id)
                                    )
                    po = db.session.execute(purchase_order).scalar_one_or_none()
                    print(f"value = {po}")
                    
                line = (select(PoLineItem)
                    .where(PoLineItem.po_id == po.id)
                    .order_by(PoLineItem.part_number))
                po_lines = db.session.execute(line).scalars().all()
                po_form.line_item.entries = []
                for line in po_lines:
                    po_form.line_item.append_entry({
                        "line_id": line.id,
                        'part_number': line.part_number,
                        'part_description': line.part_description,
                        'part_qty': line.part_qty,
                        'part_received_qty': line.part_received_qty,
                        'part_unit': line.part_unit,
                        'part_price': line.part_price,
                        'part_line_total': line.part_line_total,
                    })
                po_form.po_creation_date.data = po.po_creation_date
                po_form.supplier.data = po.supplier
                po_form.po_status.data = po.po_status
                po_form.po_total.data = po.po_total

                # print(po_form)
                # print(hasattr(po_form, "po_id"))
                # print(po_form.po_id)
                

                print("ANTES DE RENDER")
                #print(po.id)
                po_form.po_id.data = po.id
                #print(po_form.po_id.data)
                print(po_form.po_id.data)
                print(type(po_form.po_id.data))
                
                po = db.session.get(PurchaseOrder, po_form.po_id.data)
                print(po)
                
                
                # print(request.form.get("po_id"))
                # print(po_form.po_id.data)
                return render_template("material_reception.html", form=form, po_form=po_form, po=po, all_pos=all_pos, view='po_detail')
        elif "receive_material" in request.form:
            po_id = po_form.po_id.data
            po = db.session.get(PurchaseOrder, po_id)
            print(po)
            print(f"length = {len(po_form.line_item)}")
            for form_line in po_form.line_item:
                    print("----------")
                    print("line_id:", form_line.line_id.data)
                    print("received:", form_line.part_received_qty.data)
                    
                    line_id = form_line.line_id.data
                    received_qty = float(form_line.part_received_qty.data)
                    
                    db_line = db.session.get(PoLineItem, line_id)
                    db_line.part_received_qty += received_qty
                    
                    print(po_form.supplier)
                    print(po_form.po_number)

                    movement = InventoryTransaction(
                        part_number = db_line.part_number,
                        recieved_at = form.recieved_at.data,
                        received_qty = received_qty,
                        issued_qty = 0,
                        supplier =  po.supplier,
                        po_number = po.po_number,
                    )
                    db.session.add(movement)

                    stock = (
                        select(InventoryStock)
                        .where(InventoryStock.part_number == db_line.part_number)
                    )
                    
                    stock_item = db.session.execute(stock).scalar_one_or_none()
                    
                    if stock_item:
                        stock_item.on_hand_qty += received_qty
                    else:
                        stock_item = InventoryStock(
                            part_number = db_line.part_number,
                            on_hand_qty = db_line.part_received_qty,
                            last_update=form.recieved_at.data,
                        )
                    db.session.add(stock_item)

            db.session.commit()
            flash('Success!', 'success')
            
                
        return render_template("material_reception.html", form=form, po=po, all_pos=all_pos)
    return render_template("material_reception.html", form=form)
    


#Check details from home
@app.route('/details/<string:part_number>', methods=['GET', 'POST'])
def check_details(part_number):
    stmt = (select(PartNumber)
            .filter_by(part_number=part_number)
            )
    item = db.session.execute(stmt).scalar_one_or_none()
    
    if item is None:
        abort(404)

    return render_template('details.html', item=item)


#Check list of all part numbers in system
@app.route('/material_database', methods=['GET', 'POST'])
def material_db():
    form = PartNumForm()
    stmt =(
        select(PartNumber)
        .order_by(PartNumber.id)
    )
    db_item = db.session.execute(stmt).scalars().all()
    return render_template('material_database.html', 
                        form=form, 
                        items=db_item,
                        page_title="Material Database",
                        page_description="Manage material and part number information.",
                        action_text="New Material",
                        action_url=url_for('add_material')
                        )



# PO creator
@app.route('/new_po', methods=['GET', 'POST'])
def new_po():
    form = NewPoForm()
    
    if form.validate_on_submit():
        print("✓ Form validation passed!")
    # else:
    #     print("❌ form not validated")
    #     print(form.validate())
    #     print(form.errors)
    #     print(request.form)

        valid_lines = []
        part_supplier = None
        for line in form.line_item:
            input_part_number = line.part_number.data
            input_qty = line.part_qty.data

            if input_part_number and input_qty:
                part = (select(PartNumber)
                        .where(PartNumber.part_number == input_part_number))
                part_exists = db.session.execute(part).scalar()
                print(f"Part {part_exists}")
                

                if part_exists:
                    part_supplier = part_exists.supplier
                    print(part_supplier)
                    new_line = PoLineItem(
                        part_number = input_part_number,
                        part_description = part_exists.description,
                        part_qty = line.part_qty.data,
                        part_unit = part_exists.unit,
                        part_received_qty = 0,
                        part_price = part_exists.price,
                        part_line_total = line.part_qty.data * part_exists.price,
                        
                    )
                    if part_exists.supplier == part_supplier:
                        valid_lines.append(new_line)
                        print(valid_lines)
                        print(part_exists.supplier)
                    else:
                        flash(f'All part numbers must be from the same supplier {part_exists.supplier}', 'error')
                else:
                    flash(f'Part {input_part_number} does not exist', 'error')
                    break

            elif input_part_number or input_qty:
                flash(f"Line {line.part_number.data} and {input_qty} must be present: Please complete all required fields.", 'danger')
                return render_template(
                    "po_form.html",
                    form=form,
                    is_new=True,
                    is_edit=False,
                    form_action=url_for("new_po")
                )

        if not valid_lines:
            flash('Each PO must have at least one line.', 'danger')
            return render_template(
                "po_form.html",
                form=form,
                is_new=True,
                is_edit=False,
                form_action=url_for("new_po"),
                page_title="New PO",
            )     
        

        new_po = PurchaseOrder(
            po_number = "",
            po_creation_date = form.po_creation_date.data,
            po_status = form.po_status.data,
            po_total = 0,
        )

        new_po.supplier = part_supplier

        for line in valid_lines:
            new_po.po_total += line.part_line_total
            new_po.line_item.append(line)
            
            
        db.session.add(new_po)
        db.session.flush()
        #print(new_po.id)
        po_number = f"PO-{(new_po.id):04d}-{datetime.date.today().strftime('%d-%m-%Y')}"
        #print(po_number)
        new_po.po_number = po_number
        flash(f'Purchase order {po_number} and line items added successfully!', 'success')  
        db.session.commit()
            
        return redirect(url_for('new_po'))
        # return redirect(url_for('new_po', po_number=po_number))
    
    #po_number=request.args.get('po_number')          
    #return render_template("new_po.html", form=form, po_number=po_number)
    return render_template(
    "po_form.html",
    form=form,
    is_new=True,
    is_edit=False,
    form_action=url_for("new_po"),
    page_title="New PO",
)


#Edit PO route
@app.route('/edit_po/<po_number>', methods=['GET', 'POST'])
def edit_po(po_number):
    form = NewPoForm()
    stmt = (select(PurchaseOrder)
            .where(PurchaseOrder.po_number==po_number)
            )
    purchase_order = db.session.execute(stmt).scalar_one_or_none()
    
    if purchase_order is None:
        flash('Purchase order not found!', 'error')
        return redirect(url_for('view_all_pos'))
    
    line = (select(PoLineItem)
            .where(PoLineItem.po_id == purchase_order.id)
            .order_by(PoLineItem.part_number))
    po_lines = db.session.execute(line).scalars().all()
    print(po_lines)
    print(len(po_lines))
    
    if request.method == 'GET':
        #po_total = 0
        form.line_item.entries = []
        for line in po_lines:
            form.line_item.append_entry({
                'part_number': line.part_number,
                'part_description': line.part_description,
                'part_qty': line.part_qty,
                'part_received_qty': line.part_received_qty,
                'part_price': line.part_price,
                'part_unit': line.part_unit,
                'part_line_total': line.part_line_total
            })
        form.po_creation_date.data = purchase_order.po_creation_date
        form.supplier.data = purchase_order.supplier
        form.po_status.data = purchase_order.po_status
        form.po_total.data = purchase_order.po_total

    elif form.validate_on_submit():
        purchase_order.po_total = 0
        for db_line, form_line in zip(po_lines, form.line_item):
            qty = float(form_line.part_qty.data)
            price = float(form_line.part_price.data)

            new_line_total = qty * price

            db_line.part_qty = qty
            db_line.part_price = price
            db_line.part_line_total = new_line_total

            purchase_order.po_total += new_line_total

        db.session.commit()
        flash('PO updated', 'success')
        return redirect(url_for('view_all_pos'))

    return render_template(
    "po_form.html",
    form=form,
    is_new=False,
    is_edit=True,
    form_action=url_for("edit_po", po_number=po_number),
    page_title="Edit PO",
)



@app.route('/import_materials', methods=['GET', 'POST'])
def import_material():
    required_columns =[
        "part_number", 
        "vendor_part_number", 
        "description",
        "lead_time",
        "price",
        "supplier",
        "moq",
        "addition_date",
        "family",
        "unit",
    ]
    rules = {
        'nan':check_nan,
        'negatives': check_negatives,
        'zeros':check_zero_values,
        'duplicates':check_duplicates,
        #'empty_part':check_missin_part_number,
    }

    columns_to_check = [
            "lead_time",
            "price",
            "moq"
        ]
    
    errors = []
    grouped_errors = []
    valid_rows=[]
    if request.method == 'POST':
        file = request.files.get('file')
        
        
        # Check if there is a valid file
        if not file or not file.filename.endswith('.csv'):
            flash('Not a valid file, please use a valid CSV file.')
            return redirect(url_for('home'))
        
        # Read file and check if the required columns exist
        df = pd.read_csv(file)
        missing_col = set(required_columns) - set(df.columns)
        #print(set(df.columns))
        #print(f"These are the missing columns :{missing_col}")
        if missing_col:
            flash(f'Can\'t import, there are missign columns: {missing_col}', 'error')
            return redirect(url_for('import_material'))


        # Cleaning and formating values in columns
        df['part_number'] = df['part_number'].str.strip()
        df['part_number'] = df['part_number'].str.upper()
        
        df['vendor_part_number'] = df['vendor_part_number'].str.strip()
        df['vendor_part_number'] = df['vendor_part_number'].str.upper()

        df['description'] = df['description'].str.strip()
        
        df['supplier'] = df['supplier'].str.strip()

        df['addition_date'] = pd.to_datetime(df['addition_date'],dayfirst=True)
        
        #df['lead_time'] = df['lead_time'].str.strip()
        df['lead_time'] = pd.to_numeric(df['lead_time'], errors='coerce', downcast='float')
        
        #df['price'] = df['price'].str.strip()
        df['price'] = pd.to_numeric(df['price'], errors='coerce', downcast='float')

        #df['moq'] = df['moq'].str.strip()
        df['moq'] = pd.to_numeric(df['moq'], errors='coerce', downcast='float')

        result = check_missing_part_number(df)
        print(result)

        #Check rules
        for (rule, function) in rules.items():
            result = function(df,columns_to_check, errors)
            if result:
                errors.extend(result)
        

        if dict(errors):
            grouped_errors = defaultdict(list)
            for item in errors:
                key = item['part_number']
                grouped_errors[key].extend(item['errors'])
            print(type(grouped_errors))
        grouped_errors = dict(grouped_errors)
        print(grouped_errors)

        if errors:
            #print(errors)
            flash('There some issues with the file', 'errors')
        
        # Upserting
        data = df.to_dict(orient='records')
        insert_stmt = insert(PartNumber).values(data)
        insert_stmt = insert_stmt.on_conflict_do_update(
            index_elements=['part_number'],
            set_={
                'description':insert_stmt.excluded.description,
                'price':insert_stmt.excluded.price,
                'moq':insert_stmt.excluded.moq
            }
        )
        try:
            db.session.execute(insert_stmt)
            db.session.commit()
            flash('Import succesful', 'success')
        except Exception as e:
            db.session.rollback()
            #flash(f'Error importing file: {e}')
    return render_template('import_material.html', errors=grouped_errors)



#Returning part number information
@app.route('/get_part/<part_number>', methods=['GET', 'POST'])
def get_info(part_number):
    stmt = (select(PartNumber)
            .where(PartNumber.part_number==part_number)
            )
    part = db.session.execute(stmt).scalar_one_or_none()

    if not part:
        return {"error": "not found"}, 404

    return {
        "description": part.description,
        "unit":part.unit,
        "price":part.price,
        "supplier":part.supplier,
    }



# View list of POs
@app.route('/po_list', methods=['GET', 'POST'])
def view_all_pos():
    form = NewPoForm()
    stmt = (select(PurchaseOrder)
            .order_by(PurchaseOrder.id)
            )
    all_pos = db.session.execute(stmt).scalars().all()
    return render_template('po_list.html', form=form, all_pos=all_pos)


@app.route('/po_details/<po_number>', methods=['GET', 'POST'])
def view_po_details(po_number):
    po = (select(PurchaseOrder)
        .where(PurchaseOrder.po_number==po_number))
    purchase_order = db.session.execute(po).scalar_one_or_none()
    print(po_number)
    if not po_number:
        flash('PO not found.', 'danger')
        return render_template('po_details.html')
    line = (select(PoLineItem)
            .where(PoLineItem.po_id == purchase_order.id)
            .order_by(PoLineItem.part_number)
            )
    po_lines = db.session.execute(line).scalars().all()
    return render_template('po_details.html', po_number=purchase_order, po_lines=po_lines)



    




#Validations for import
def check_duplicates(df, columns_to_check, errors):
    # Check if part numbers are duplicated
    duplicated_errors = []
    duplicated = df[df.duplicated(subset='part_number', keep=False)]    
    
    for (index, row) in duplicated.iterrows():
        fallos = []
        #print(row['part_number'])
        #print(type(duplicated))
        if row['part_number'] in duplicated.values:
            fallos.append({
                'column': 'part_number',
                'value':row['part_number'],
                'type':'duplicated',
                })
        if fallos:
            duplicated_errors.append({
                'part_number':row['part_number'],
                'errors':fallos,
                })
    return duplicated_errors


def check_nan(df, columns_to_check, errors):
    # Check for NaN
    nan_errors = []
    nan_rows = df[(df[columns_to_check]).isna().any(axis=1)]
    
    for (index, row) in nan_rows.iterrows():
        fallos = []
        for col in columns_to_check:
            if pd.isna(row[col]):
                fallos.append({
                        'column':col,
                        'value':row[col],
                        'type': 'Not a Number/ Empty cell'
                    })
        if fallos:
            nan_errors.append({
                'part_number':row['part_number'],
                'errors': fallos,
            })
    return nan_errors
    

def check_negatives(df, columns_to_check, errors):
    num_w_neg = []
    negative_rows = df[(df[columns_to_check] < 0).any(axis=1)]
    
    for (index, row) in negative_rows.iterrows():
        fallos = []
        for col in columns_to_check:
            if row[col] <= -1:
                fallos.append({
                    'column':col,
                    'value':row[col],
                    'type': 'Negative Values'
                })
        if fallos:
            num_w_neg.append({
                'part_number':row['part_number'],
                'errors':fallos,
            })
    return num_w_neg
    


def check_zero_values(df, columns_to_check, errors):
    zero_values = []
    row_zero_values = df[(df[columns_to_check] == 0).any(axis=1)]
    
    for (index, row) in row_zero_values.iterrows():
        fallos = []
        for col in columns_to_check:
            if row[col] == 0:
                fallos.append({
                    'column':col,
                    'value':row[col],
                    'type':'Values equal to 0',
                })
        if fallos:
            zero_values.append({
                'part_number':row['part_number'],
                'errors': fallos,
            })
    return zero_values


# Check if there empty cells in all data frame
def check_missing_part_number(df):
    empty_cell = []

    for index, row in df.iterrows():
        fallos = []

        if pd.isna(row['part_number']) or row['part_number'] == "":
            fallos.append({
                'column': 'part_number',
                'value': row['part_number'],
                'type': 'Missing part number'
            })

        if fallos:
            empty_cell.append({
                'row': index + 1,  # más amigable para usuario
                'errors': fallos,
            })
    print(empty_cell)
    return empty_cell

if __name__ == '__main__':
    app.run(debug=True)



  # # Check for NaN
        # nan_rows= df[(df[columns_to_check]).isna().any(axis=1)]
        # if not nan_rows.empty:
        #     nan_index = nan_rows.index
        #     part_w_nan = df.loc[nan_index, 'part_number']
        #     print(type(part_w_nan))
        #     errors.append(part_w_nan)
        #     #flash('There are non numeric values in the fill', 'error')
        #     #return render_template('import_material.html', nan=part_w_nan.tolist())

        # # Check if part numbers are duplicated
        # duplicated = df[df.duplicated(subset='part_number', keep=False)]
        # if not duplicated.empty:
        #     rows_with_duplicates = duplicated.index
        #     part_duplicated=df.loc[rows_with_duplicates, 'part_number']
        #     print(type(part_duplicated))
        #     errors.append(part_duplicated)
        #     #flash('Some items are duplicated', 'error')
        #     #return render_template('import_material.html', duplicated=part_duplicated.tolist())
        
        # # Check for values equal to 0 or negative values
        # negative_rows = df[(df[columns_to_check] < 0).any(axis=1)]
        # row_zero_values = df[(df[columns_to_check] == 0).any(axis=1)]
        
        # if not negative_rows.empty:
        #     rows_with_neg_index = negative_rows.index
        #     parts_with_neg = df.loc[rows_with_neg_index, 'part_number']
        #     print(type(parts_with_neg), parts_with_neg)
        #     errors.append(parts_with_neg)
        #     #flash('There are negative values in the file', 'error')
        #     #return render_template('import_material.html', parts_with_neg=parts_with_neg.tolist())
        
        # if not row_zero_values.empty:       
        #     zero_row_index = row_zero_values.index
        #     part_zero_values = df.loc[zero_row_index, 'part_number']
        #     print(type(part_zero_values))
        #     errors.append(part_zero_values)
        #     #flash('There are values equal to 0 in the file', 'error')
        #     #return render_template('import_material.html', part_zero_values=part_zero_values.tolist())