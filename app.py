from flask import Flask, render_template, jsonify, request, redirect, url_for, send_file
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from datetime import datetime, timedelta
from sqlalchemy.dialects.postgresql import ENUM # Importante para Postgres nativo
import pandas as pd
import os
import mimetypes
mimetypes.add_type('text/css', '.css')
mimetypes.add_type('application/javascript', '.js')

app = Flask(__name__)
# Configura tu conexión local de Postgres aquí
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://user_jira_lite:password_psm@localhost:5432/jira_lite'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Definimos los nombres de los ENUMs tal cual están en la DB
prioridad_enum = ENUM('Baja', 'Media', 'Alta', 'Crítica', name='priority_level', create_type=False)
estado_enum = ENUM('Abierto', 'En Progreso', 'Resuelto', 'Cerrado', name='ticket_status', create_type=False)

class Ticket(db.Model):
    __tablename__ = 'tickets'
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(200), nullable=False)
    descripcion = db.Column(db.Text)
    
    # Actualizamos estas líneas para usar los ENUMs
    prioridad = db.Column(prioridad_enum, default='Media')
    estado = db.Column(estado_enum, default='Abierto')
    
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)

# Crear la base de datos si no existe (solo para la primera vez)
with app.app_context():
    db.create_all()
    # Insertar datos de prueba si la tabla está vacía
    if not Ticket.query.first():
        db.session.add_all([
            Ticket(titulo="Error en login", prioridad="Crítica", estado="Abierto"),
            Ticket(titulo="Actualizar servidor", prioridad="Alta", estado="En Progreso"),
            Ticket(titulo="Soporte usuario Juan", prioridad="Media", estado="Abierto"),
            Ticket(titulo="Arreglar reporte PDF", prioridad="Alta", estado="Resuelto"),
            Ticket(titulo="Crear documentación", prioridad="Baja", estado="Cerrado"),
            Ticket(titulo="Optimizar DB", prioridad="Crítica", estado="En Progreso"),
        ])
        db.session.commit()

# --- Rutas ---

@app.route('/')
def kanban_board():
    """Sirve la página principal del tablero Kanban."""
    return render_template('kanban.html')

@app.route('/api/tickets')
def get_tickets():
    """API que devuelve los tickets agrupados por estado para el Kanban."""
    tickets = Ticket.query.all()
    
    # Estructura para el Kanban
    board_data = {
        'Abierto': [],
        'En Progreso': [],
        'Resuelto': [],
        'Cerrado': []
    }
    
    for t in tickets:
        ticket_dict = {
            'id': t.id,
            'titulo': t.titulo,
            'prioridad': t.prioridad,
            'fecha': t.fecha_creacion.strftime('%Y-%m-%d')
        }
        if t.estado in board_data:
            board_data[t.estado].append(ticket_dict)
            
    return jsonify(board_data)

@app.route('/api/stats/status')
def get_status_stats():
    """API que devuelve el conteo de tickets por estado para el gráfico."""
    stats = db.session.query(Ticket.estado, func.count(Ticket.id)).group_by(Ticket.estado).all()
    
    labels = [s[0] for s in stats]
    counts = [s[1] for s in stats]
    
    # Colores específicos para los estados (offline)
    colors = {
        'Abierto': '#f87171',      # red-400
        'En Progreso': '#fb923c',  # orange-400
        'Resuelto': '#60a5fa',     # blue-400
        'Cerrado': '#4ade80'       # green-400
    }
    
    background_colors = [colors.get(label, '#9ca3af') for label in labels]
    
    return jsonify({
        'labels': labels,
        'datasets': [{
            'data': counts,
            'backgroundColor': background_colors,
            'borderWidth': 1
        }]
    })

@app.route('/nuevo_ticket', methods=['GET', 'POST'])
def nuevo_ticket():
    if request.method == 'POST':
        try:
            # Capturamos los datos del formulario
            nuevo = Ticket(
                titulo=request.form['titulo'],
                descripcion=request.form['descripcion'],
                prioridad=request.form['prioridad'],
                estado='Abierto' # Todo ticket inicia aquí
            )
            db.session.add(nuevo)
            db.session.commit()
            return redirect(url_for('kanban_board')) # Regresa al tablero
        except Exception as e:
            db.session.rollback()
            return f"Error al guardar: {str(e)}"
    
    return render_template('formulario.html')

@app.route('/exportar')
def exportar_tickets():
    # 1. Consultar todos los tickets de la base de datos
    tickets = Ticket.query.all()
    
    # 2. Transformar los datos a una lista de diccionarios
    datos = []
    for t in tickets:
        datos.append({
            'ID': t.id,
            'Fecha de Reporte': t.fecha_creacion.strftime('%Y-%m-%d %H:%M'),
            'Título': t.titulo,
            'Descripción': t.descripcion,
            'Prioridad': t.prioridad,
            'Estado Actual': t.estado
        })
    
    # 3. Crear un DataFrame de Pandas
    df = pd.DataFrame(datos)
    
    # 4. Ordenar por Prioridad (Crítica primero) y Fecha
    # Definimos un orden lógico para la prioridad
    prioridad_order = {'Crítica': 0, 'Alta': 1, 'Media': 2, 'Baja': 3}
    df['prio_val'] = df['Prioridad'].map(prioridad_order)
    df = df.sort_values(by=['prio_val', 'Fecha de Reporte'], ascending=[True, False])
    df = df.drop(columns=['prio_val']) # Borramos la columna auxiliar

    # 5. Definir la ruta del archivo temporal
    # Creamos la carpeta si no existe
    if not os.path.exists('static/reports'):
        os.makedirs('static/reports')
        
    fecha_str = datetime.now().strftime("%Y%m%d_%H%M")
    nombre_archivo = f"Reporte_Soporte_{fecha_str}.xlsx"
    ruta_completa = os.path.join('static/reports', nombre_archivo)

    # 6. Generar el Excel con formato
    with pd.ExcelWriter(ruta_completa, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Tickets Activos')
        
        # Ajuste automático de ancho de columnas (Opcional pero recomendado)
        worksheet = writer.sheets['Tickets Activos']
        for col in worksheet.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except: pass
            adjusted_width = (max_length + 2)
            worksheet.column_dimensions[column].width = adjusted_width

    # 7. Enviar el archivo al usuario para descarga
    return send_file(ruta_completa, as_attachment=True)

@app.route('/editar_ticket/<int:id>', methods=['GET', 'POST'])
def editar_ticket(id):
    ticket = Ticket.query.get_or_404(id)
    
    if request.method == 'POST':
        ticket.titulo = request.form['titulo']
        ticket.prioridad = request.form['prioridad']
        ticket.estado = request.form['estado']
        # Concatenamos el comentario nuevo a la descripción existente
        nuevo_comentario = request.form.get('comentario', '')
        if nuevo_comentario:
            fecha_nota = datetime.now().strftime("%Y-%m-%d %H:%M")
            ticket.descripcion += f"\n\n--- Nota ({fecha_nota}) ---\n{nuevo_comentario}"
        
        db.session.commit()
        return redirect(url_for('kanban_board'))
    
    return render_template('editar_ticket.html', ticket=ticket)


if __name__ == '__main__':
    # Ejecutar en modo local
    app.run(host='127.0.0.1', port=5050, debug=True)