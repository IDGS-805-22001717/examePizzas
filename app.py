from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_wtf.csrf import CSRFProtect
from config import DevelopmentConfig
from models import db, Cliente, Pedido, DetallePedido, Pizza
from datetime import date
from sqlalchemy import extract, func

app = Flask(__name__)
app.config.from_object(DevelopmentConfig)
db.init_app(app)
csrf = CSRFProtect(app)


PRECIOS_TAMANO = {'Chica': 40, 'Mediana': 80, 'Grande': 120}
PRECIO_INGREDIENTE = 10

@app.route('/', methods=['GET', 'POST'])
def index():
    from forms import PizzaForm

    if request.method == 'POST':
        form = PizzaForm(request.form)
    else:
        form = PizzaForm()
    
    if 'carrito' not in session:
        session['carrito'] = []
    
    if request.method == 'POST' and request.form.get('accion') == 'agregar':
       
        if form.validate():
            precio_base = PRECIOS_TAMANO.get(form.tamano.data, 0)
            
            ingredientes_seleccionados = []
            if form.jamon.data: ingredientes_seleccionados.append("Jamón")
            if form.pina.data: ingredientes_seleccionados.append("Piña")
            if form.champinon.data: ingredientes_seleccionados.append("Champiñones")
            
            num_ingredientes = len(ingredientes_seleccionados)
            subtotal = (precio_base + (num_ingredientes * PRECIO_INGREDIENTE)) * form.num_pizzas.data

            nueva_pizza = {
                'tamano': form.tamano.data,
                'ingredientes': ", ".join(ingredientes_seleccionados),
                'cantidad': form.num_pizzas.data,
                'subtotal': float(subtotal)
            }

            carrito = session['carrito']
            carrito.append(nueva_pizza)
            session['carrito'] = carrito

            form.tamano.data = None
            form.jamon.data = False
            form.pina.data = False
            form.champinon.data = False
            form.num_pizzas.data = 1
        else:
            flash("Por favor, llena todos los campos de la pizza antes de agregar.")

    hoy = date.today()
    ventas_dia = db.session.query(Cliente.nombre, Pedido.total).\
                 join(Pedido, Cliente.id_cliente == Pedido.id_cliente).\
                 filter(Pedido.fecha == hoy).all()
    
    total_dia = sum(v.total for v in ventas_dia)

    return render_template('index.html', 
                           user_form=form,
                           pizza_form=form,
                           carrito=session.get('carrito', []), 
                           ventas_detalle_hoy=ventas_dia, 
                           ventas_totales_hoy=total_dia)

@app.route('/procesar_pedido', methods=['POST'])
def procesar_pedido():
    from forms import PizzaForm
    from datetime import date
    
    form = PizzaForm(request.form)
    accion = request.form.get('accion')
    carrito = session.get('carrito', [])

    if accion == 'quitar':
        indice = request.form.get('indice_quitar') 
        if indice is not None:
            indice = int(indice)
            if 0 <= indice < len(carrito):
                carrito.pop(indice)
                session['carrito'] = carrito
                flash("Pizza eliminada.")
        else:
            flash("Selecciona una pizza.")

    elif accion == 'terminar':
        if not carrito:
            flash("No hay pizzas en el pedido.")
            return redirect(url_for('index'))
            
        try:
            nombre = request.form.get('nombre')
            direccion = request.form.get('direccion')
            telefono = request.form.get('telefono')
            fecha_auto = date.today()

            if not nombre or not direccion:
                flash("Faltan datos del cliente.")
            else:
                nuevo_cliente = Cliente(nombre=nombre, direccion=direccion, telefono=telefono)
                db.session.add(nuevo_cliente)
                db.session.flush()

                total_pedido = sum(item['subtotal'] for item in carrito)
                nuevo_pedido = Pedido(id_cliente=nuevo_cliente.id_cliente, total=total_pedido, fecha=fecha_auto)
                db.session.add(nuevo_pedido)
                db.session.flush()

                for item in carrito:
                    nueva_p = Pizza(tamano=item['tamano'], ingredientes=item['ingredientes'], 
                                    precio=(item['subtotal']/item['cantidad']))
                    db.session.add(nueva_p)
                    db.session.flush()

                    detalle = DetallePedido(id_pedido=nuevo_pedido.id_pedido, id_pizza=nueva_p.id_pizza, 
                                            cantidad=item['cantidad'], subtotal=item['subtotal'])
                    db.session.add(detalle)

                db.session.commit()
                session.pop('carrito', None) 
                flash(f"Venta realizada por ${total_pedido}")
                
                return redirect(url_for('index'))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Error en la base de datos: {str(e)}")
    hoy = date.today()
    ventas_dia = db.session.query(Cliente.nombre, Pedido.total).\
                 join(Pedido, Cliente.id_cliente == Pedido.id_cliente).\
                 filter(Pedido.fecha == hoy).all()
    total_dia = sum(v.total for v in ventas_dia)

    return render_template('index.html', 
                           user_form=form, 
                           pizza_form=form,
                           carrito=session.get('carrito', []), 
                           ventas_detalle_hoy=ventas_dia, 
                           ventas_totales_hoy=total_dia)

@app.route('/reportes', methods=['GET', 'POST'])
def reportes():
    ventas = []
    total_acumulado = 0

    if request.method == 'POST':
        
        if request.form.get('dia'):
            dia_buscado = request.form.get('dia').lower()
            dias_map = {'domingo':1, 'lunes':2, 'martes':3, 'miercoles':4, 'jueves':5, 'viernes':6, 'sabado':7}
            if dia_buscado in dias_map:
                num_dia = dias_map[dia_buscado]
                
                ventas = db.session.query(
                            Pedido.id_pedido, 
                            Cliente.nombre.label('cliente_nombre'), 
                            Pedido.total, 
                            Pedido.fecha
                         ).join(Pedido, Cliente.id_cliente == Pedido.id_cliente)\
                          .filter(func.dayofweek(Pedido.fecha) == num_dia).all()
        
        elif request.form.get('mes'):
            num_mes = request.form.get('mes')
            ventas = db.session.query(
                        Pedido.id_pedido, 
                        Cliente.nombre.label('cliente_nombre'), 
                        Pedido.total, 
                        Pedido.fecha
                     ).join(Pedido, Cliente.id_cliente == Pedido.id_cliente)\
                      .filter(func.month(Pedido.fecha) == num_mes).all()

        total_acumulado = sum(v.total for v in ventas)

    return render_template('reportes.html', ventas=ventas, total_acumulado=total_acumulado)

@app.route('/detalle_venta/<int:id_pedido>')
def detalle_venta(id_pedido):
    
    detalles = db.session.query(
                Pizza.tamano, 
                Pizza.ingredientes, 
                DetallePedido.cantidad, 
                DetallePedido.subtotal
               ).join(DetallePedido, Pizza.id_pizza == DetallePedido.id_pizza)\
                .filter(DetallePedido.id_pedido == id_pedido).all()
    
    
    pedido = Pedido.query.get(id_pedido)
    cliente = Cliente.query.get(pedido.id_cliente)

    return render_template('detalle_venta.html', detalles=detalles, cliente=cliente.nombre)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)