from init_db import get_connection


conn = get_connection()
cursor = conn.cursor()


def create_tables():
    # TABLE UTILISATEUR 
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS utilisateur (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT CHECK (ROLE IN ('admin','invite')) NOT NULL DEFAULT 'invite',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # TABLE EVENEMENT 
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS evenement (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        titre TEXT NOT NULL,
        description TEXT,
        date TEXT NOT NULL,
        lieu TEXT NOT NULL,
        image TEXT,
        user_id INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES utilisateur(id) ON DELETE CASCADE
        )
        """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS participant(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            event_id INTEGER,
            FOREIGN KEY (user_id) REFERENCES utilisateur (id) ON DELETE CASCADE,
            FOREIGN KEY (event_id) REFERENCES evenement (id) ON DELETE CASCADE
        )   
        """)

    conn.commit()

#def alter_table():
    #cursor.execute("""
     #   ALTER TABLE evenement ADD COLUMN type text       
      #             """)

def update_utilisateur():
    cursor.execute("""
      UPDATE utilisateur SET role = 'admin' where email = ?
      """, ('binettee01@gmail.com',))
    conn.commit()
    
   

def check_users():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, email, role FROM utilisateur")
    rows = cursor.fetchall()

    for row in rows:
        print(dict(row))

    conn.close()
        

if __name__ == "__main__":
    create_tables()
    #alter_table()
    #update_utilisateur()
    check_users()
    
print("Base de données créée avec succès")
