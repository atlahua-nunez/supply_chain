from flask_wtf import FlaskForm
from datetime import date, datetime
from wtforms import StringField, IntegerField, FloatField, DateField, SubmitField, FormField, FieldList, DateTimeLocalField
from wtforms.validators import DataRequired, URL, Email, NumberRange, Optional

class InvetoryReceptionForm(FlaskForm):
    part_number = StringField('Part Number', validators=[DataRequired()])
    supplier = StringField('Supplier', validators=[DataRequired()])
    description = StringField('Description', validators=[Optional()])
    received_qty = FloatField('Received Qty', validators=[DataRequired()])
    recieved_at = DateTimeLocalField('Received Date', format='%Y-%m-%dT%H:%M', default=datetime.today, 
    render_kw={'readonly': True})
    issued_qty = FloatField('Issued qty', validators=[Optional()])
    #po_line_item_id = StringField('PO item', validators=[DataRequired()])
    po_receipt = StringField('PO recepit', validators=[Optional()])
    submit = SubmitField('Submit')




class PartNumForm(FlaskForm):
    part_number = StringField('Part Number:', validators=[DataRequired()], render_kw={'autofocus': True})
    vendor_part_number = StringField('Vendor Number:', validators=[Optional(strip_whitespace=True)])
    description = StringField('Description:', validators=[Optional(strip_whitespace=True)])
    price = FloatField('Price: ', validators=[DataRequired(), NumberRange(min=0.0, message='Price must be greater than $0.')])
    lead_time = IntegerField('Lead Time:', validators=[Optional(strip_whitespace=True), NumberRange(min=1, message='The minimun lead time is 1 day.')])
    supplier = StringField('Supplier:', validators=[DataRequired()])
    addition_date = DateField('Added on:', format='%Y-%m-%d', default=datetime.now())
    moq = FloatField('MOQ:', validators=[DataRequired(), NumberRange(min=1, message='Minimum qty is 1.')])
    family = StringField('Family:', validators=[Optional(strip_whitespace=True)])
    unit = StringField('Unit:', validators=[Optional(strip_whitespace=True)])
    submit = SubmitField('Add Material')


class LineItemForm(FlaskForm):
    class Meta:
        csrf = False
    part_number = StringField('Part Number', validators=[Optional()], render_kw={'autofocus':True})
    part_description = StringField('Description', validators=[Optional()], render_kw={'readonly': True})
    part_qty = FloatField('Qty', validators=[Optional()],)
    part_received_qty = FloatField('Rec Qty', validators=[Optional()], render_kw={'readonly':True})
    part_unit = StringField('Unit', validators=[Optional()], render_kw={'readonly': True})
    part_price = FloatField('Price', validators=[Optional()], render_kw={'readonly': True})
    part_line_total = FloatField('Total', validators=[Optional()], render_kw={'readonly':True})
    #TODO: add field fo required date

class NewPoForm(FlaskForm):
    po_number = StringField('PO Number', validators=[Optional()])
    po_creation_date = DateTimeLocalField('Creation Date', default=date.today)
    supplier = StringField('Supplier', render_kw={'readonly':True})
    po_status = StringField('Status', default='Open', render_kw={'readonly': True})
    po_total = FloatField('Grand Total', validators=[Optional()], render_kw={'readonly':True})
    line_item = FieldList(FormField(LineItemForm), min_entries=5)
    submit = SubmitField('Create')
    
