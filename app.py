import os
import sqlite3
from datetime import datetime, time, timedelta
from flask import Flask, render_template, request, redirect, url_for, g, send_file, jsonify
import io
import csv

DATABASE = os.path.join(os.path.dirname(__file__), 'app.db')

app = Flask(__name__)

HONOR_MAP = {
    'BHL1': 20000,
    'B5K1': 12500,
    'B4K1': 10000,
    'B3K1': 7500,
    'B2K1': 5000,
    'BHLL': 15000,
    'B5KL': 12500,
    'B4KL': 10000,
    'B3KL': 7500,
    'B2KL': 5000,
    'OPIN': 50000,
}

POINT_MAP = {
    'BHL1': 10,
    'B5K1': 7,
    'B4K1': 5,
    'B3K1': 4,
    'B2K1': 3,
    'BHLL': 7,
    'B5KL': 5,
    'B4KL': 4,
    'B3KL': 3,
    'B2KL': 2,
}

CODES = list(HONOR_MAP.keys())


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(
        '''
        CREATE TABLE IF NOT EXISTS wartawan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama TEXT NOT NULL,
            jk TEXT NOT NULL,
            jabatan TEXT,
            jobdesk TEXT
        );

        CREATE TABLE IF NOT EXISTS kontributor (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            edisi TEXT NOT NULL,
            tanggal TEXT NOT NULL,
            halaman TEXT NOT NULL,
            kode TEXT NOT NULL,
            isi TEXT NOT NULL,
            wartawan_nama TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS iklan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT NOT NULL,
            wartawan_id INTEGER NOT NULL,
            teks TEXT NOT NULL,
            ukuran TEXT NOT NULL,
            FOREIGN KEY (wartawan_id) REFERENCES wartawan(id)
        );

        CREATE TABLE IF NOT EXISTS listing (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT NOT NULL,
            wartawan_id INTEGER NOT NULL,
            berita TEXT NOT NULL,
            waktu TEXT NOT NULL,
            FOREIGN KEY (wartawan_id) REFERENCES wartawan(id)
        );

        CREATE TABLE IF NOT EXISTS kirim (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tanggal TEXT NOT NULL,
            layout_selesai TEXT NOT NULL,
            kirim_pdf TEXT NOT NULL
        );
        '''
    )
    db.commit()


@app.before_request
def before_request():
    init_db()


@app.context_processor
def inject_globals():
    return {
        'CODES': CODES,
        'HONOR_MAP': HONOR_MAP,
        'POINT_MAP': POINT_MAP,
        'now': datetime.now
    }


@app.route('/')
def index():
    return redirect(url_for('dashboard'))


@app.route('/wartawan', methods=['GET', 'POST'])
def wartawan():
    db = get_db()
    error = None
    if request.method == 'POST':
        nama = request.form.get('nama', '').strip()
        jk = request.form.get('jk', '').strip()
        jabatan = request.form.get('jabatan', '').strip()
        jobdesk = request.form.get('jobdesk', '').strip()
        if not nama or not jk:
            error = 'Nama dan Jenis Kelamin wajib diisi.'
        else:
            db.execute('INSERT INTO wartawan (nama, jk, jabatan, jobdesk) VALUES (?,?,?,?)',
                       (nama, jk, jabatan, jobdesk))
            db.commit()
    rows = db.execute('SELECT * FROM wartawan ORDER BY id DESC').fetchall()
    return render_template('wartawan.html', rows=rows, error=error)


@app.route('/wartawan/edit/<int:id>', methods=['GET', 'POST'])
def wartawan_edit(id):
    db = get_db()
    if request.method == 'POST':
        nama = request.form.get('nama', '').strip()
        jk = request.form.get('jk', '').strip()
        jabatan = request.form.get('jabatan', '').strip()
        jobdesk = request.form.get('jobdesk', '').strip()
        
        if nama and jk:
            db.execute('''UPDATE wartawan 
                         SET nama=?, jk=?, jabatan=?, jobdesk=?
                         WHERE id=?''',
                      (nama, jk, jabatan, jobdesk, id))
            db.commit()
            return redirect(url_for('wartawan'))
    
    row = db.execute('SELECT * FROM wartawan WHERE id = ?', (id,)).fetchone()
    if not row:
        return redirect(url_for('wartawan'))
    return render_template('wartawan_edit.html', row=row)


@app.route('/wartawan/delete/<int:id>')
def wartawan_delete(id):
    db = get_db()
    db.execute('DELETE FROM wartawan WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('wartawan'))


@app.route('/kontributor', methods=['GET', 'POST'])
def kontributor():
    db = get_db()
    error = None
    # Initialize form values with defaults or from POST
    form_values = {
        'edisi': request.form.get('edisi', ''),
        'tanggal': request.form.get('tanggal', ''),
        'halaman': request.form.get('halaman', ''),
        'kode': request.form.get('kode', CODES[0] if CODES else ''),
        'isi': '',
        'wartawan_nama': ''
    }
    
    if request.method == 'POST':
        edisi = request.form.get('edisi', '').strip()
        tanggal = request.form.get('tanggal', '').strip()
        halaman = request.form.get('halaman', '').strip()
        kode = request.form.get('kode', '').strip()
        isi = request.form.get('isi', '').strip()
        wartawan_nama = request.form.get('wartawan_nama', '').strip()
        
        if not (edisi and tanggal and halaman and kode and isi and wartawan_nama):
            error = 'Semua field wajib diisi.'
            form_values['isi'] = isi
            form_values['wartawan_nama'] = wartawan_nama
        elif len(edisi) > 20 or len(halaman) > 3:
            error = 'Panjang Edisi/Halaman melebihi batas.'
            form_values['isi'] = isi
            form_values['wartawan_nama'] = wartawan_nama
        else:
            db.execute('INSERT INTO kontributor (edisi, tanggal, halaman, kode, isi, wartawan_nama) VALUES (?,?,?,?,?,?)',
                       (edisi, tanggal, halaman, kode, isi, wartawan_nama))
            db.commit()
            # Keep edisi, tanggal, halaman but clear isi and wartawan_nama
            form_values['isi'] = ''
            form_values['wartawan_nama'] = ''
    
    # Date range filter (from/to) via GET params
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = 'SELECT * FROM kontributor'
    conditions = []
    if date_from:
        conditions.append('tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY tanggal DESC, id DESC'
    rows = db.execute(query, params).fetchall()
    return render_template('kontributor.html', rows=rows, form_values=form_values, error=error, date_from=date_from, date_to=date_to)


@app.route('/kontributor/print')
def kontributor_print():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = 'SELECT * FROM kontributor'
    conditions = []
    if date_from:
        conditions.append('tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY tanggal, id'
    rows = db.execute(query, params).fetchall()
    return render_template('print_kontributor.html', rows=rows, date_from=date_from, date_to=date_to)


@app.route('/kontributor/delete/<int:id>')
def kontributor_delete(id):
    db = get_db()
    db.execute('DELETE FROM kontributor WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('kontributor'))


@app.route('/kontributor/edit/<int:id>', methods=['GET', 'POST'])
def kontributor_edit(id):
    db = get_db()
    if request.method == 'POST':
        edisi = request.form.get('edisi', '').strip()
        tanggal = request.form.get('tanggal', '').strip()
        halaman = request.form.get('halaman', '').strip()
        kode = request.form.get('kode', '').strip()
        isi = request.form.get('isi', '').strip()
        wartawan_nama = request.form.get('wartawan_nama', '').strip()
        
        if edisi and tanggal and halaman and kode and isi and wartawan_nama:
            db.execute('''UPDATE kontributor 
                         SET edisi=?, tanggal=?, halaman=?, kode=?, isi=?, wartawan_nama=?
                         WHERE id=?''',
                      (edisi, tanggal, halaman, kode, isi, wartawan_nama, id))
            db.commit()
            return redirect(url_for('kontributor'))
    
    row = db.execute('SELECT * FROM kontributor WHERE id = ?', (id,)).fetchone()
    if not row:
        return redirect(url_for('kontributor'))
    return render_template('kontributor_edit.html', row=row)


@app.route('/opini')
def opini():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = 'SELECT * FROM kontributor WHERE kode = ?'
    params.append('OPIN')
    if date_from:
        query += ' AND tanggal >= ?'
        params.append(date_from)
    if date_to:
        query += ' AND tanggal <= ?'
        params.append(date_to)
    query += ' ORDER BY tanggal DESC, id DESC'
    rows = db.execute(query, params).fetchall()
    # Hitung total honor
    total_honor = sum(HONOR_MAP.get(r['kode'], 0) for r in rows)
    return render_template('opini.html', rows=rows, date_from=date_from, date_to=date_to, total_honor=total_honor)


@app.route('/iklan', methods=['GET', 'POST'])
def iklan():
    db = get_db()
    error = None
    if request.method == 'POST':
        tanggal = request.form.get('tanggal', '').strip()
        wartawan_id = request.form.get('wartawan_id', '').strip()
        teks = request.form.get('teks', '').strip()
        ukuran = request.form.get('ukuran', '').strip()
        if not (tanggal and wartawan_id and teks and ukuran):
            error = 'Semua field wajib diisi.'
        elif len(ukuran) > 15:
            error = 'Panjang Ukuran melebihi 15 karakter.'
        else:
            db.execute('INSERT INTO iklan (tanggal, wartawan_id, teks, ukuran) VALUES (?,?,?,?)',
                       (tanggal, wartawan_id, teks, ukuran))
            db.commit()
    wartawan_rows = db.execute('SELECT id, nama FROM wartawan ORDER BY nama').fetchall()
    # Date range filter for iklan list
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = '''
        SELECT i.*, w.nama as wartawan_nama FROM iklan i
        JOIN wartawan w ON w.id = i.wartawan_id
    '''
    conditions = []
    if date_from:
        conditions.append('i.tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('i.tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY i.tanggal DESC, i.id DESC'
    rows = db.execute(query, params).fetchall()
    return render_template('iklan.html', rows=rows, wartawan_rows=wartawan_rows, date_from=date_from, date_to=date_to)


@app.route('/iklan/delete/<int:id>')
def iklan_delete(id):
    db = get_db()
    db.execute('DELETE FROM iklan WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('iklan'))


@app.route('/iklan/edit/<int:id>', methods=['GET', 'POST'])
def iklan_edit(id):
    db = get_db()
    if request.method == 'POST':
        tanggal = request.form.get('tanggal', '').strip()
        wartawan_id = request.form.get('wartawan_id', '').strip()
        teks = request.form.get('teks', '').strip()
        ukuran = request.form.get('ukuran', '').strip()
        
        if tanggal and wartawan_id and teks and ukuran:
            db.execute('''UPDATE iklan 
                         SET tanggal=?, wartawan_id=?, teks=?, ukuran=?
                         WHERE id=?''',
                      (tanggal, wartawan_id, teks, ukuran, id))
            db.commit()
            return redirect(url_for('iklan'))
    
    row = db.execute('''
        SELECT i.*, w.nama as wartawan_nama FROM iklan i
        JOIN wartawan w ON w.id = i.wartawan_id
        WHERE i.id = ?
    ''', (id,)).fetchone()
    if not row:
        return redirect(url_for('iklan'))
    wartawan_rows = db.execute('SELECT id, nama FROM wartawan ORDER BY nama').fetchall()
    return render_template('iklan_edit.html', row=row, wartawan_rows=wartawan_rows)


@app.route('/listing', methods=['GET', 'POST'])
def listing():
    db = get_db()
    error = None
    # Initialize form values
    form_values = {
        'tanggal': request.form.get('tanggal', ''),
        'wartawan_id': '',
        'berita': '',
        'waktu': ''
    }
    
    if request.method == 'POST':
        tanggal = request.form.get('tanggal', '').strip()
        wartawan_id = request.form.get('wartawan_id', '').strip()
        berita = request.form.get('berita', '').strip()
        waktu = request.form.get('waktu', '').strip()
        
        if not (tanggal and wartawan_id and berita and waktu):
            error = 'Semua field wajib diisi.'
            form_values['wartawan_id'] = wartawan_id
            form_values['berita'] = berita
            form_values['waktu'] = waktu
        else:
            db.execute('INSERT INTO listing (tanggal, wartawan_id, berita, waktu) VALUES (?,?,?,?)',
                       (tanggal, wartawan_id, berita, waktu))
            db.commit()
            # Keep tanggal, clear others
            form_values['wartawan_id'] = ''
            form_values['berita'] = ''
            form_values['waktu'] = ''
    
    wartawan_rows = db.execute('SELECT id, nama FROM wartawan ORDER BY nama').fetchall()
    # Date range filter for listing list
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = '''
        SELECT l.*, w.nama as wartawan_nama FROM listing l
        JOIN wartawan w ON w.id = l.wartawan_id
    '''
    conditions = []
    if date_from:
        conditions.append('l.tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('l.tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY l.tanggal DESC, l.id DESC'
    rows = db.execute(query, params).fetchall()
    return render_template('listing.html', rows=rows, wartawan_rows=wartawan_rows, form_values=form_values, error=error, date_from=date_from, date_to=date_to)


@app.route('/listing/delete/<int:id>')
def listing_delete(id):
    db = get_db()
    db.execute('DELETE FROM listing WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('listing'))


@app.route('/listing/edit/<int:id>', methods=['GET', 'POST'])
def listing_edit(id):
    db = get_db()
    if request.method == 'POST':
        tanggal = request.form.get('tanggal', '').strip()
        wartawan_id = request.form.get('wartawan_id', '').strip()
        berita = request.form.get('berita', '').strip()
        waktu = request.form.get('waktu', '').strip()
        
        if tanggal and wartawan_id and berita and waktu:
            db.execute('''UPDATE listing 
                         SET tanggal=?, wartawan_id=?, berita=?, waktu=?
                         WHERE id=?''',
                      (tanggal, wartawan_id, berita, waktu, id))
            db.commit()
            return redirect(url_for('listing'))
    
    row = db.execute('''
        SELECT l.*, w.nama as wartawan_nama FROM listing l
        JOIN wartawan w ON w.id = l.wartawan_id
        WHERE l.id = ?
    ''', (id,)).fetchone()
    if not row:
        return redirect(url_for('listing'))
    wartawan_rows = db.execute('SELECT id, nama FROM wartawan ORDER BY nama').fetchall()
    return render_template('listing_edit.html', row=row, wartawan_rows=wartawan_rows)


@app.route('/kirim', methods=['GET', 'POST'])
def kirim():
    db = get_db()
    error = None
    if request.method == 'POST':
        tanggal = request.form.get('tanggal', '').strip()
        layout_selesai = request.form.get('layout_selesai', '').strip()
        kirim_pdf = request.form.get('kirim_pdf', '').strip()
        if not (tanggal and layout_selesai and kirim_pdf):
            error = 'Semua field wajib diisi.'
        else:
            db.execute('INSERT INTO kirim (tanggal, layout_selesai, kirim_pdf) VALUES (?,?,?)',
                       (tanggal, layout_selesai, kirim_pdf))
            db.commit()
    # Date range filter for kirim list
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = 'SELECT * FROM kirim'
    conditions = []
    if date_from:
        conditions.append('tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY id DESC'
    rows = db.execute(query, params).fetchall()
    return render_template('kirim.html', rows=rows, date_from=date_from, date_to=date_to)


@app.route('/kirim/delete/<int:id>')
def kirim_delete(id):
    db = get_db()
    db.execute('DELETE FROM kirim WHERE id = ?', (id,))
    db.commit()
    return redirect(url_for('kirim'))


@app.route('/kirim/edit/<int:id>', methods=['GET', 'POST'])
def kirim_edit(id):
    db = get_db()
    if request.method == 'POST':
        tanggal = request.form.get('tanggal', '').strip()
        layout_selesai = request.form.get('layout_selesai', '').strip()
        kirim_pdf = request.form.get('kirim_pdf', '').strip()
        
        if tanggal and layout_selesai and kirim_pdf:
            db.execute('''UPDATE kirim 
                         SET tanggal=?, layout_selesai=?, kirim_pdf=?
                         WHERE id=?''',
                      (tanggal, layout_selesai, kirim_pdf, id))
            db.commit()
            return redirect(url_for('kirim'))
    
    row = db.execute('SELECT * FROM kirim WHERE id = ?', (id,)).fetchone()
    if not row:
        return redirect(url_for('kirim'))
    return render_template('kirim_edit.html', row=row)


def parse_time_to_minutes(t: str) -> int:
    try:
        h, m = map(int, t.split(':')[:2])
        return h * 60 + m
    except Exception:
        return 0


@app.route('/opini/print')
def opini_print():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = 'SELECT * FROM kontributor WHERE kode = ?'
    params.append('OPIN')
    if date_from:
        query += ' AND tanggal >= ?'
        params.append(date_from)
    if date_to:
        query += ' AND tanggal <= ?'
        params.append(date_to)
    query += ' ORDER BY tanggal DESC, id DESC'
    rows = db.execute(query, params).fetchall()
    total_honor = sum(HONOR_MAP.get(r['kode'], 0) for r in rows)
    return render_template('print_opini.html', rows=rows, date_from=date_from, date_to=date_to, total_honor=total_honor)


@app.route('/iklan/print')
def iklan_print():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = '''
        SELECT i.*, w.nama as wartawan_nama FROM iklan i
        JOIN wartawan w ON w.id = i.wartawan_id
    '''
    conditions = []
    if date_from:
        conditions.append('i.tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('i.tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY i.tanggal DESC, i.id DESC'
    rows = db.execute(query, params).fetchall()
    return render_template('print_iklan.html', rows=rows, date_from=date_from, date_to=date_to)


@app.route('/listing/print')
def listing_print():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = '''
        SELECT l.*, w.nama as wartawan_nama FROM listing l
        JOIN wartawan w ON w.id = l.wartawan_id
    '''
    conditions = []
    if date_from:
        conditions.append('l.tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('l.tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY l.tanggal DESC, l.id DESC'
    rows = db.execute(query, params).fetchall()
    return render_template('print_listing.html', rows=rows, date_from=date_from, date_to=date_to)


@app.route('/kirim/print')
def kirim_print():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = 'SELECT * FROM kirim'
    conditions = []
    if date_from:
        conditions.append('tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY tanggal DESC, id DESC'
    rows = db.execute(query, params).fetchall()
    return render_template('print_kirim.html', rows=rows)


@app.route('/rekap')
def rekap():
    db = get_db()
    
    # Get date filters
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    
    # Get all unique wartawan names from both wartawan table and kontributor
    all_names = set()
    wartawan_list = db.execute('SELECT nama FROM wartawan').fetchall()
    for w in wartawan_list:
        all_names.add(w['nama'])
    
    # Build query for kontributor with date filter
    kontributor_query = 'SELECT DISTINCT wartawan_nama FROM kontributor'
    params = []
    if date_from or date_to:
        conditions = []
        if date_from:
            conditions.append('tanggal >= ?')
            params.append(date_from)
        if date_to:
            conditions.append('tanggal <= ?')
            params.append(date_to)
        if conditions:
            kontributor_query += ' WHERE ' + ' AND '.join(conditions)
    
    kontributor_names = db.execute(kontributor_query, params).fetchall()
    for k in kontributor_names:
        all_names.add(k['wartawan_nama'])
    
    # Calculate honor per wartawan from kontributor
    honor_data = {}
    honor_query = 'SELECT wartawan_nama, kode FROM kontributor'
    honor_params = []
    if date_from or date_to:
        conditions = []
        if date_from:
            conditions.append('tanggal >= ?')
            honor_params.append(date_from)
        if date_to:
            conditions.append('tanggal <= ?')
            honor_params.append(date_to)
        if conditions:
            honor_query += ' WHERE ' + ' AND '.join(conditions)
    
    kontributor_rows = db.execute(honor_query, honor_params).fetchall()
    for r in kontributor_rows:
        nama = r['wartawan_nama']
        kode = r['kode']
        honor = HONOR_MAP.get(kode, 0)
        if nama not in honor_data:
            honor_data[nama] = 0
        honor_data[nama] += honor
    
    # Create honor_rows list
    honor_rows = []
    for nama in all_names:
        honor_rows.append({
            'nama': nama,
            'total_honor': honor_data.get(nama, 0)
        })
    # Sort by honor descending, then by name
    honor_rows.sort(key=lambda x: (-x['total_honor'], x['nama']))

    # Average delivery time per wartawan from listing
    listing_rows = db.execute('''
        SELECT w.nama as nama, l.waktu FROM listing l
        JOIN wartawan w ON w.id = l.wartawan_id
    ''').fetchall()
    time_acc = {}
    time_cnt = {}
    for r in listing_rows:
        minutes = parse_time_to_minutes(r['waktu'])
        if r['nama'] not in time_acc:
            time_acc[r['nama']] = 0
            time_cnt[r['nama']] = 0
        time_acc[r['nama']] += minutes
        time_cnt[r['nama']] += 1
    avg_time = {}
    for nama in all_names:
        if time_cnt.get(nama, 0) > 0:
            avg_minutes = time_acc[nama] // time_cnt[nama]
            avg_time[nama] = f"{avg_minutes//60:02d}:{avg_minutes%60:02d}"
        else:
            avg_time[nama] = '-'

    # Gender counts
    gender = db.execute('''
        SELECT SUM(CASE WHEN lower(jk) IN ('l','laki-laki','laki','male','pria') THEN 1 ELSE 0 END) as laki,
               SUM(CASE WHEN lower(jk) IN ('p','perempuan','female','wanita') THEN 1 ELSE 0 END) as perempuan,
               COUNT(*) as total
        FROM wartawan
    ''').fetchone()

    return render_template('rekap.html', honor_rows=honor_rows, avg_time=avg_time, gender=gender, date_from=date_from, date_to=date_to)


@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')


@app.route('/api/rekap/honor')
def api_rekap_honor():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = 'SELECT wartawan_nama, kode FROM kontributor'
    conditions = []
    if date_from:
        conditions.append('tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    rows = db.execute(query, params).fetchall()
    honor_data = {}
    for r in rows:
        nama = r['wartawan_nama']
        honor = HONOR_MAP.get(r['kode'], 0)
        honor_data[nama] = honor_data.get(nama, 0) + honor
    data = [{'nama': k, 'total_honor': v} for k, v in honor_data.items()]
    data.sort(key=lambda x: -x['total_honor'])
    return jsonify(data)


@app.route('/api/rekap/daily')
def api_rekap_daily():
    db = get_db()
    days = int(request.args.get('days', 30))
    # compute start date string (YYYY-MM-DD)
    start_date = (datetime.now().date() - timedelta(days=days-1)).isoformat()
    rows = db.execute('SELECT tanggal, COUNT(*) as cnt FROM kontributor WHERE tanggal >= ? GROUP BY tanggal ORDER BY tanggal ASC', (start_date,)).fetchall()
    data = [{'date': r['tanggal'], 'count': r['cnt']} for r in rows]
    return jsonify(data)


@app.route('/api/rekap/gender')
def api_rekap_gender():
    db = get_db()
    gender = db.execute('''
        SELECT SUM(CASE WHEN lower(jk) IN ('l','laki-laki','laki','male','pria') THEN 1 ELSE 0 END) as laki,
               SUM(CASE WHEN lower(jk) IN ('p','perempuan','female','wanita') THEN 1 ELSE 0 END) as perempuan,
               COUNT(*) as total
        FROM wartawan
    ''').fetchone()
    laki = gender['laki'] or 0
    perempuan = gender['perempuan'] or 0
    lainnya = (gender['total'] or 0) - laki - perempuan
    return jsonify({'laki': laki, 'perempuan': perempuan, 'lainnya': lainnya})


@app.route('/api/rekap/produktivitas')
def api_rekap_produktivitas():
    db = get_db()
    # Get all unique wartawan from both tables
    all_names = set()
    wartawan_list = db.execute('SELECT nama FROM wartawan ORDER BY nama').fetchall()
    for w in wartawan_list:
        all_names.add(w['nama'])
    
    kontributor_names = db.execute('SELECT DISTINCT wartawan_nama FROM kontributor ORDER BY wartawan_nama').fetchall()
    for k in kontributor_names:
        all_names.add(k['wartawan_nama'])
    
    all_names = sorted(list(all_names))
    
    # Count each code per wartawan
    rows = []
    # total number of 'kirim' records (used to compute rata-rata pengiriman)
    total_kirim_count = db.execute('SELECT COUNT(*) as c FROM kirim').fetchone()
    total_kirim_count = total_kirim_count['c'] or 0
    for nama in all_names:
        counts = {}
        for code in CODES:
            cnt = db.execute('SELECT COUNT(*) as c FROM kontributor WHERE wartawan_nama = ? AND kode = ?', (nama, code)).fetchone()
            counts[code] = cnt['c'] or 0
        
        # Calculate totals
        berita_muat = sum(counts[c] for c in CODES if c != 'OPIN')
        berita_kirim = berita_muat  # same as muat for now
        total_points = sum(counts.get(code, 0) * POINT_MAP.get(code, 0) for code in CODES)
        
        # compute rata-rata pengiriman: berita_muat / total_kirim_count
        if total_kirim_count > 0:
            avg_kirim = round(berita_muat / total_kirim_count, 2)
        else:
            avg_kirim = 0

        row_data = {
            'nama': nama,
            'counts': counts,
            'berita_muat': berita_muat,
            'berita_kirim': berita_kirim,
            'avg_kirim': avg_kirim,
            'total_points': total_points
        }
        rows.append(row_data)
    
    return jsonify(rows)


@app.route('/rekap/print-produktivitas')
def rekap_print_produktivitas():
    db = get_db()
    names = request.args.get('names', '')
    name_list = [n.strip() for n in names.split(',') if n.strip()] if names else []
    
    # Get all produktivitas data
    all_names = set()
    wartawan_list = db.execute('SELECT nama FROM wartawan ORDER BY nama').fetchall()
    for w in wartawan_list:
        all_names.add(w['nama'])
    
    kontributor_names = db.execute('SELECT DISTINCT wartawan_nama FROM kontributor ORDER BY wartawan_nama').fetchall()
    for k in kontributor_names:
        all_names.add(k['wartawan_nama'])
    
    all_names = sorted(list(all_names))
    if name_list:
        all_names = [n for n in all_names if n in name_list]
    
    # Count each code per wartawan
    rows = []
    # total number of 'kirim' records (used to compute rata-rata pengiriman)
    total_kirim_count = db.execute('SELECT COUNT(*) as c FROM kirim').fetchone()
    total_kirim_count = total_kirim_count['c'] or 0
    # prepare grand totals
    grand_totals = {code: 0 for code in CODES}
    grand_berita_muat = 0
    grand_berita_kirim = 0
    grand_total_points = 0

    for nama in all_names:
        counts = {}
        for code in CODES:
            cnt = db.execute('SELECT COUNT(*) as c FROM kontributor WHERE wartawan_nama = ? AND kode = ?', (nama, code)).fetchone()
            counts[code] = cnt['c'] or 0

        berita_muat = sum(counts[c] for c in CODES if c != 'OPIN')
        # berita_kirim: count from `listing` table (join with wartawan to match name)
        cnt_listing = db.execute(
            'SELECT COUNT(*) as c FROM listing l JOIN wartawan w ON l.wartawan_id = w.id WHERE w.nama = ?',
            (nama,)
        ).fetchone()
        berita_kirim = cnt_listing['c'] or 0
        total_points = sum(counts.get(code, 0) * POINT_MAP.get(code, 0) for code in CODES)

        # compute rata-rata pengiriman: berita_muat / total_kirim_count (no rounding)
        if total_kirim_count > 0:
            avg_kirim = berita_muat / total_kirim_count
        else:
            avg_kirim = 0
        # integer unit version (round to nearest integer)
        try:
            avg_kirim_int = int(round(avg_kirim))
        except Exception:
            avg_kirim_int = 0

        row_data = {
            'nama': nama,
            'counts': counts,
            'berita_muat': berita_muat,
            'berita_kirim': berita_kirim,
            'avg_kirim': avg_kirim,
            'avg_kirim_int': avg_kirim_int,
            'total_points': total_points
        }
        rows.append(row_data)

        # accumulate grand totals
        for code in CODES:
            grand_totals[code] += counts.get(code, 0)
        grand_berita_muat += berita_muat
        grand_berita_kirim += berita_kirim
        grand_total_points += total_points

    # compute grand average (total muat / total_kirim_count)
    if total_kirim_count > 0:
        grand_avg_kirim = grand_berita_muat / total_kirim_count
    else:
        grand_avg_kirim = 0
    try:
        grand_avg_kirim_int = int(round(grand_avg_kirim))
    except Exception:
        grand_avg_kirim_int = 0

    return render_template('print_produktivitas.html', rows=rows,
                           grand_totals=grand_totals,
                           grand_berita_muat=grand_berita_muat,
                           grand_berita_kirim=grand_berita_kirim,
                           grand_total_points=grand_total_points,
                           total_kirim_count=total_kirim_count,
                           grand_avg_kirim=grand_avg_kirim,
                           grand_avg_kirim_int=grand_avg_kirim_int)


@app.route('/export/kontributor')
def export_kontributor():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = 'SELECT * FROM kontributor'
    conditions = []
    if date_from:
        conditions.append('tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY tanggal, id'
    rows = db.execute(query, params).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['No', 'Edisi', 'Tanggal', 'Halaman', 'Kode', 'Isi Berita', 'Nama Wartawan', 'Honor', 'Point'])
    for idx, r in enumerate(rows, 1):
        honor = HONOR_MAP.get(r['kode'], 0)
        point = POINT_MAP.get(r['kode'], 0)
        writer.writerow([idx, r['edisi'], r['tanggal'], r['halaman'], r['kode'], r['isi'], r['wartawan_nama'], honor, point])
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'kontributor_{datetime.now().strftime("%Y%m%d")}.csv'
    )


@app.route('/export/opini')
def export_opini():
    db = get_db()
    rows = db.execute('SELECT * FROM kontributor WHERE kode = ? ORDER BY tanggal DESC', ('OPIN',)).fetchall()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['No', 'Edisi', 'Tanggal', 'Halaman', 'Kode', 'Isi Berita', 'Nama Wartawan', 'Honor'])
    
    for idx, r in enumerate(rows, 1):
        honor = HONOR_MAP.get(r['kode'], 0)
        writer.writerow([idx, r['edisi'], r['tanggal'], r['halaman'], r['kode'], r['isi'], r['wartawan_nama'], honor])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'opini_{datetime.now().strftime("%Y%m%d")}.csv'
    )


@app.route('/export/iklan')
def export_iklan():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = '''
        SELECT i.*, w.nama as wartawan_nama FROM iklan i
        JOIN wartawan w ON w.id = i.wartawan_id
    '''
    conditions = []
    if date_from:
        conditions.append('i.tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('i.tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY i.tanggal DESC'
    rows = db.execute(query, params).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['No', 'Tanggal', 'Nama Wartawan', 'Iklan/ADV/Oplah', 'Ukuran'])
    for idx, r in enumerate(rows, 1):
        writer.writerow([idx, r['tanggal'], r['wartawan_nama'], r['teks'], r['ukuran']])
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'iklan_{datetime.now().strftime("%Y%m%d")}.csv'
    )


@app.route('/export/listing')
def export_listing():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = '''
        SELECT l.*, w.nama as wartawan_nama FROM listing l
        JOIN wartawan w ON w.id = l.wartawan_id
    '''
    conditions = []
    if date_from:
        conditions.append('l.tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('l.tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY l.tanggal DESC'
    rows = db.execute(query, params).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['No', 'Tanggal', 'Nama Wartawan', 'Berita', 'Waktu'])
    for idx, r in enumerate(rows, 1):
        writer.writerow([idx, r['tanggal'], r['wartawan_nama'], r['berita'], r['waktu']])
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'listing_{datetime.now().strftime("%Y%m%d")}.csv'
    )


@app.route('/export/kirim')
def export_kirim():
    db = get_db()
    date_from = request.args.get('from')
    date_to = request.args.get('to')
    params = []
    query = 'SELECT * FROM kirim'
    conditions = []
    if date_from:
        conditions.append('tanggal >= ?')
        params.append(date_from)
    if date_to:
        conditions.append('tanggal <= ?')
        params.append(date_to)
    if conditions:
        query += ' WHERE ' + ' AND '.join(conditions)
    query += ' ORDER BY tanggal DESC'
    rows = db.execute(query, params).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['No', 'Tanggal', 'Layout Selesai', 'Kirim PDF'])
    for idx, r in enumerate(rows, 1):
        writer.writerow([idx, r['tanggal'], r['layout_selesai'], r['kirim_pdf']])
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'kirim_{datetime.now().strftime("%Y%m%d")}.csv'
    )


@app.route('/clear_db', methods=['GET', 'POST'])
def clear_db():
    tables = [
        ('wartawan', 'Wartawan'),
        ('kontributor', 'Kontributor'),
        ('iklan', 'Iklan'),
        ('listing', 'Listing'),
        ('kirim', 'Kirim'),
    ]
    db = get_db()
    message = None
    if request.method == 'POST':
        selected = request.form.getlist('tables')
        if selected:
            for t in selected:
                db.execute(f'DELETE FROM {t}')
            db.commit()
            message = f"Data berhasil dihapus: {', '.join([label for name, label in tables if name in selected])}"
        else:
            message = "Tidak ada data yang dipilih untuk dihapus."
    return render_template('clear_db.html', tables=tables, message=message)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
