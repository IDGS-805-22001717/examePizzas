from flask_wtf import FlaskForm
from wtforms import StringField, RadioField, SelectMultipleField, IntegerField, DateField, widgets, BooleanField
from wtforms.validators import DataRequired, NumberRange
from datetime import date


class MultiCheckboxField(SelectMultipleField):
    widget = widgets.ListWidget(prefix_label=False)
    option_widget = widgets.CheckboxInput()

class PizzaForm(FlaskForm):
    
    nombre = StringField('Nombre', validators=[DataRequired()]) 
    direccion = StringField('Dirección', validators=[DataRequired()])
    telefono = StringField('Teléfono', validators=[DataRequired()]) 
    fecha = DateField('Fecha', format='%Y-%m-%d') 

    
    tamano = RadioField('Tamaño Pizza', choices=[
        ('Chica', 'Chica $40'), 
        ('Mediana', 'Mediana $80'), 
        ('Grande', 'Grande $120')
    ], validators=[DataRequired()]) 

    jamon = BooleanField('Jamón $10')
    pina = BooleanField('Piña $10')
    champinon = BooleanField('Champiñones $10')

    num_pizzas = IntegerField('Número de Pizzas', validators=[
    DataRequired(message="La cantidad es obligatoria"),
    NumberRange(min=1, message="Debes pedir al menos 1 pizza")
])
    