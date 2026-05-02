from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file
from init_db import get_connection
from database import create_tables
from werkzeug.security import generate_password_hash, check_password_hash
from openpyxl import Workbook
import io
import os
import re

create_tables()
app = Flask(__name__)
app.secret_key = "secret123"

# upload config
UPLOAD_FOLDER = "static/images"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


conn = get_connection()
users = conn.execute("SELECT * FROM utilisateur").fetchall()

conn.close()

# ================= VALID EMAIL =================
def is_valid_email(email):
    return re.match(r"[^@]+@[^@]+\.[^@]+", email)

# ================= HOME =================
@app.route("/")
def index():
    conn = get_connection()
    events = conn.execute("SELECT * FROM evenement ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("index.html", events=events)

# ================= REGISTER =================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            email = request.form["email"]
            password = request.form["password"]
            confirm = request.form["confirm"]

            if not is_valid_email(email):
                flash("Email invalide ❌")
                return redirect(url_for("register"))

            if len(password) < 6:
                flash("Mot de passe trop court ❌")
                return redirect(url_for("register"))

            if password != confirm:
                flash("Les mots de passe ne correspondent pas ❌")
                return redirect(url_for("register"))

            hashed = generate_password_hash(password)
            conn = get_connection()
            conn.execute(
                "INSERT INTO utilisateur (email, password, role) VALUES (?, ?, ?)",
                (email, hashed, "invite")
            )
            conn.commit()
            conn.close()
           
            flash("Compte crée avec succés ✅")
            
            return redirect(url_for("login"))

        except Exception as e:
            print("INSERT ERROR:", e)
            flash(str(e))

    return render_template("register.html")


# ================= LOGIN =================
@app.route("/login", methods=["GET", "POST"])
def login():


    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_connection()
        
        user = conn.execute(
            "SELECT * FROM utilisateur WHERE email=?",
            (email,)
        ).fetchone()

        
        if user and check_password_hash(user["password"], password):
            
            session["user_id"] = user["id"]
            session["email"] = user["email"]
            session["role"]  = user["role"]

            if session["role"] == 'admin':
                return redirect(url_for("dashboard"))
            else:
                return redirect(url_for("dashboard_invite"))

        else:
            flash("Identifiants incorrects ❌")

    return render_template("login.html")

# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

# ================= DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_connection()
    events = conn.execute(
        "SELECT * FROM evenement WHERE user_id=?",
        (session["user_id"],)
    ).fetchall()
    

    return render_template("dashboard.html", events=events)

# ================= AJOUT EVENEMENT =================
@app.route("/ajouter", methods=["GET", "POST"])
def ajouter():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        titre = request.form["titre"]
        description = request.form["description"]
        date = request.form["date"]
        type_event = request.form["type"]
        lieu = request.form["lieu"]

        image = request.files["image"]
        image_name = ""

        if image and image.filename != "":
            image_name = image.filename
            image.save(os.path.join(app.config["UPLOAD_FOLDER"], image_name))

        conn = get_connection()
        conn.execute("""
            INSERT INTO evenement (titre, description, date, type, lieu, image, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (titre, description, date, type_event, lieu, image_name, session["user_id"]))

        conn.commit()
        flash("Evenement ajoute avec succes", "success")
        return redirect(url_for("dashboard"))

    return render_template("ajouter.html")


# ================= MODIFIER =================
@app.route("/modifier/<int:id>", methods=["GET", "POST"])
def modifier(id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_connection()
    event = conn.execute("SELECT * FROM evenement WHERE id=?", (id,)).fetchone()

    if request.method == "POST":

        titre = request.form["titre"]
        description = request.form["description"]
        date = request.form["date"]
        type_event = request.form["type"]
        lieu = request.form["lieu"]

        image = request.files["image"]
        image_name = event["image"]

        if image and image.filename != "":
            image_name = image.filename
            image.save(os.path.join(app.config["UPLOAD_FOLDER"], image_name))

        conn.execute("""
            UPDATE evenement
            SET titre=?, description=?, date=?, type=?, lieu=?, image=?
            WHERE id=?
        """, (titre, description, date, type_event, lieu, image_name, id))

        conn.commit()
        flash("Evenement modifie avec succes", "success")
        return redirect(url_for("dashboard"))

    conn.close()
    return render_template("modifier.html", event=event)

# ================= DELETE =================
@app.route("/supprimer/<int:id>")
def supprimer(id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_connection()
    conn.execute("DELETE FROM evenement WHERE id=?", (id,))
    conn.commit()
    flash("Evenement supprimer avec succes", "success")
    

    return redirect(url_for("dashboard"))

# ================= FILTER =================
@app.route("/events")
def events():

    date = request.args.get("date")
    type_event = request.args.get("type")
    lieu = request.args.get("lieu")

    sql = "SELECT * FROM evenement WHERE 1=1"
    params = []

    if date:
        sql += " AND date=?"
        params.append(date)

    if type_event:
        sql += " AND type=?"
        params.append(type_event)

    if lieu:
        sql += " AND lieu LIKE ?"
        params.append("%" + lieu + "%")

    conn = get_connection()
    events = conn.execute(sql, params).fetchall()
    

    return render_template("index.html", events=events)


#=========  GENERATION DE RAPPORT ==========
@app.route("/export_excel")
def export_excel():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM evenement")
    events = cursor.fetchall()

    conn.close()

    # créer fichier Excel
    wb = Workbook()
    ws = wb.active
    ws.title = "Evenements"

    # entêtes
    headers = ["ID", "Nom", "Type", "Date", "Description", "Lieu"]
    ws.append(headers)

    # données
    for e in events:
        ws.append(list(e))

    # sauvegarde mémoire
    file = io.BytesIO()
    wb.save(file)
    file.seek(0)

    return send_file(
        file,
        download_name="evenements.xlsx",
        as_attachment=True
    )
    
    
#======  DASHBOARD INVITE   ========
@app.route("/dashboard_invite")
def dashboard_invite():

    #if "user_id" not in session:
     #   return redirect(url_for("login"))
     
    if session.get("role") != "invite":
        return redirect(url_for("index"))

    conn = get_connection()

    events = conn.execute("""
        SELECT e.* FROM evenement e
        JOIN participant p ON e.id = p.event_id
        WHERE p.user_id = ?
        ORDER BY e.date DESC
    """, (session["user_id"],)).fetchall()

    return render_template("dashboard_invite.html",events=events)
    
    
# ========= PARTICIPER ========
@app.route("/participer/<int:event_id>", methods=["POST"])
def participer(event_id):

    if "user_id" not in session:
        flash("Veuillez vous connecter ❌","error")
        return redirect(url_for("login"))

    conn = get_connection()

    # éviter doublon
    exist = conn.execute(
        "SELECT * FROM participant WHERE user_id=? AND event_id=?",
        (session["user_id"], event_id)
    ).fetchone()

    if exist:
        flash("Vous étes déja inscrit a cet événement ⚠️","warning")
    else:    
        conn.execute(
            "INSERT INTO participant (user_id, event_id) VALUES (?, ?)",
            (session["user_id"], event_id)
        )
        conn.commit()
        flash("Participation enregistrée avec succès ✅", "success")    


    return redirect(url_for("index"))   


@app.route("/desinscrire/<int:event_id>", methods=["POST"])
def desinscrire(event_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_connection()

    conn.execute(
        "DELETE FROM participant WHERE user_id=? AND event_id=?",
        (session["user_id"], event_id)
    )

    conn.commit()

    flash("Désinscription réussie ❌", "success")

    return redirect(url_for("dashboard_invite"))
    
    
# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)
    
    
    
    
