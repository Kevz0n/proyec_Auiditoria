from flask import Flask, render_template, request, redirect, url_for
import mysql.connector
import json
import time

app = Flask(__name__)


def get_db_connection():
    # Espera pequeña para dar tiempo a que MySQL inicie
    for _ in range(10):
        try:
            conn = mysql.connector.connect(
                host="db",
                user="root",
                password="root",
                database="proyecto"
            )
            return conn
        except:
            time.sleep(2)
    raise Exception("No se pudo conectar a MySQL")


def audit_log(action, table_name, record_id, old_data=None, new_data=None):
    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
        INSERT INTO audit_log (user, action, table_name, record_id, old_data, new_data)
        VALUES (%s, %s, %s, %s, %s, %s)
    """

    values = (
        "admin",
        action,
        table_name,
        record_id,
        json.dumps(old_data, ensure_ascii=False) if old_data else None,
        json.dumps(new_data, ensure_ascii=False) if new_data else None
    )

    cursor.execute(query, values)
    conn.commit()
    cursor.close()
    conn.close()


@app.route("/")
def index():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM clientes")
    clientes = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("index.html", clientes=clientes)


@app.route("/crear", methods=["GET", "POST"])
def crear_cliente():
    if request.method == "POST":
        nombre = request.form["nombre"]
        email = request.form["email"]
        telefono = request.form["telefono"]

        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO clientes (nombre, email, telefono)
            VALUES (%s, %s, %s)
        """
        values = (nombre, email, telefono)
        cursor.execute(query, values)
        conn.commit()

        cliente_id = cursor.lastrowid

        new_data = {
            "nombre": nombre,
            "email": email,
            "telefono": telefono
        }

        audit_log("INSERT", "clientes", cliente_id, None, new_data)

        cursor.close()
        conn.close()

        return redirect(url_for("index"))

    return render_template("crear_cliente.html")


@app.route("/editar/<int:id>", methods=["GET", "POST"])
def editar_cliente(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM clientes WHERE id = %s", (id,))
    cliente = cursor.fetchone()

    if not cliente:
        cursor.close()
        conn.close()
        return "Cliente no encontrado", 404

    if request.method == "POST":
        old_data = cliente.copy()

        nombre = request.form["nombre"]
        email = request.form["email"]
        telefono = request.form["telefono"]

        query = """
            UPDATE clientes
            SET nombre = %s, email = %s, telefono = %s
            WHERE id = %s
        """
        values = (nombre, email, telefono, id)
        cursor.execute(query, values)
        conn.commit()

        new_data = {
            "id": id,
            "nombre": nombre,
            "email": email,
            "telefono": telefono
        }

        audit_log("UPDATE", "clientes", id, old_data, new_data)

        cursor.close()
        conn.close()

        return redirect(url_for("index"))

    cursor.close()
    conn.close()
    return render_template("editar_cliente.html", cliente=cliente)


@app.route("/eliminar/<int:id>")
def eliminar_cliente(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM clientes WHERE id = %s", (id,))
    cliente = cursor.fetchone()

    if cliente:
        old_data = cliente.copy()
        cursor.execute("DELETE FROM clientes WHERE id = %s", (id,))
        conn.commit()
        audit_log("DELETE", "clientes", id, old_data, None)

    cursor.close()
    conn.close()

    return redirect(url_for("index"))


@app.route("/auditoria")
def auditoria():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, user, action, table_name, record_id, old_data, new_data, created_at
        FROM audit_log
        ORDER BY created_at DESC
    """)
    logs = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("auditoria.html", logs=logs)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)