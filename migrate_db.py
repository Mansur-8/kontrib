"""
Database Migration Script
Migrates kontributor table from using wartawan_id (foreign key) to wartawan_nama (text field)
"""
import sqlite3
import os

DATABASE = os.path.join(os.path.dirname(__file__), 'app.db')

def migrate():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    try:
        # Check if migration is needed
        cursor.execute("PRAGMA table_info(kontributor)")
        columns = [col[1] for col in cursor.fetchall()]
        
        if 'wartawan_nama' in columns:
            print("✓ Database already migrated. No action needed.")
            return
        
        print("Starting migration...")
        
        # Create new table with updated schema
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS kontributor_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                edisi TEXT NOT NULL,
                tanggal TEXT NOT NULL,
                halaman TEXT NOT NULL,
                kode TEXT NOT NULL,
                isi TEXT NOT NULL,
                wartawan_nama TEXT NOT NULL
            )
        ''')
        
        # Migrate data from old table to new table
        cursor.execute('''
            INSERT INTO kontributor_new (id, edisi, tanggal, halaman, kode, isi, wartawan_nama)
            SELECT k.id, k.edisi, k.tanggal, k.halaman, k.kode, k.isi, w.nama
            FROM kontributor k
            JOIN wartawan w ON w.id = k.wartawan_id
        ''')
        
        # Drop old table
        cursor.execute('DROP TABLE kontributor')
        
        # Rename new table
        cursor.execute('ALTER TABLE kontributor_new RENAME TO kontributor')
        
        conn.commit()
        print("✓ Migration completed successfully!")
        print("  - Changed wartawan_id (foreign key) to wartawan_nama (text field)")
        
    except Exception as e:
        conn.rollback()
        print(f"✗ Migration failed: {e}")
        raise
    finally:
        conn.close()

if __name__ == '__main__':
    migrate()
