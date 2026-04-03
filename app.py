from dotenv import load_dotenv
load_dotenv()

from flask import Flask, request, jsonify, render_template_string
import pymysql
import os

app = Flask(__name__)

# ── Database connection ────────────────────────────────────────────────────────
def get_db():
    return pymysql.connect(
        host=os.environ.get("MYSQLHOST", "localhost"),
        user=os.environ.get("MYSQLUSER", "root"),
        password=os.environ.get("MYSQLPASSWORD", ""),
        database=os.environ.get("MYSQLDATABASE", "railway"),
        port=int(os.environ.get("MYSQLPORT", 3306)),
        cursorclass=pymysql.cursors.DictCursor,
    )

# ── Auto-create table on startup ───────────────────────────────────────────────
def init_db():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS movies (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(255) NOT NULL,
                    genre VARCHAR(100) DEFAULT '',
                    release_year INT,
                    rating DECIMAL(3,1),
                    status ENUM('watchlist','watching','watched') DEFAULT 'watchlist',
                    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
        conn.commit()
    finally:
        conn.close()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🎬 Movie Watchlist</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Arial, sans-serif; background: #0f0f1a; color: #eee; }
        
        /* ── Header ── */
        .header { background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
                  padding: 32px 40px; border-bottom: 2px solid #f39c12; }
        .header h1 { font-size: 2.4em; color: #f39c12; }
        .header p  { color: #aaa; margin-top: 6px; font-size: 0.95em; }

        /* ── Layout ── */
        .container { max-width: 1100px; margin: 0 auto; padding: 32px 20px; }

        /* ── Add movie form ── */
        .add-section { background: #1a1a2e; border-radius: 14px; padding: 28px;
                       margin-bottom: 32px; border: 1px solid #2a2a3e; }
        .add-section h2 { color: #f39c12; margin-bottom: 18px; font-size: 1.2em; }
        .form-grid { display: grid; grid-template-columns: 2fr 1fr 1fr 1fr 1fr auto; gap: 10px; align-items: end; }
        .form-group { display: flex; flex-direction: column; gap: 5px; }
        .form-group label { font-size: 12px; color: #aaa; text-transform: uppercase; letter-spacing: 0.5px; }
        input, select { background: #0f0f1a; border: 1px solid #3a3a5e; color: #eee;
                        padding: 10px 12px; border-radius: 8px; font-size: 14px; width: 100%; }
        input:focus, select:focus { outline: none; border-color: #f39c12; }
        .btn { padding: 10px 20px; border-radius: 8px; border: none; cursor: pointer;
               font-size: 14px; font-weight: 600; transition: all 0.2s; }
        .btn-primary { background: #f39c12; color: #0f0f1a; }
        .btn-primary:hover { background: #e67e22; }
        .btn-danger  { background: #e74c3c; color: white; padding: 6px 12px; font-size: 12px; }
        .btn-danger:hover  { background: #c0392b; }
        .btn-edit    { background: #3498db; color: white; padding: 6px 12px; font-size: 12px; }
        .btn-edit:hover    { background: #2980b9; }

        /* ── Table ── */
        .table-section { background: #1a1a2e; border-radius: 14px; overflow: hidden;
                         border: 1px solid #2a2a3e; }
        .table-header { padding: 20px 24px; border-bottom: 1px solid #2a2a3e;
                        display: flex; justify-content: space-between; align-items: center; }
        .table-header h2 { color: #f39c12; font-size: 1.1em; }
        .count-badge { background: #f39c12; color: #0f0f1a; padding: 4px 12px;
                       border-radius: 20px; font-size: 13px; font-weight: bold; }
        table { width: 100%; border-collapse: collapse; }
        th { background: #16213e; color: #f39c12; padding: 14px 16px;
             text-align: left; font-size: 12px; text-transform: uppercase; letter-spacing: 1px; }
        td { padding: 14px 16px; border-bottom: 1px solid #1e1e35; font-size: 14px; }
        tr:last-child td { border-bottom: none; }
        tr:hover td { background: #16213e55; }

        /* ── Status badges ── */
        .badge { padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; }
        .badge-watched   { background: #1a5c3a; color: #2ecc71; }
        .badge-watching  { background: #5c3d00; color: #f39c12; }
        .badge-watchlist { background: #1a3a5c; color: #3498db; }

        /* ── Stars ── */
        .stars { color: #f39c12; }

        /* ── Modal ── */
        .modal-overlay { display: none; position: fixed; inset: 0; background: #000000aa;
                         z-index: 1000; align-items: center; justify-content: center; }
        .modal-overlay.active { display: flex; }
        .modal { background: #1a1a2e; border-radius: 14px; padding: 28px;
                 width: 480px; border: 1px solid #3a3a5e; }
        .modal h3 { color: #f39c12; margin-bottom: 20px; }
        .modal-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
        .modal-grid .full { grid-column: 1 / -1; }
        .modal-actions { margin-top: 20px; display: flex; gap: 10px; justify-content: flex-end; }
        .btn-secondary { background: #2a2a3e; color: #eee; }
        .btn-secondary:hover { background: #3a3a5e; }

        /* ── Toast ── */
        .toast { position: fixed; bottom: 24px; right: 24px; background: #2ecc71;
                 color: white; padding: 14px 20px; border-radius: 10px; font-weight: 600;
                 transform: translateY(100px); transition: transform 0.3s; z-index: 2000; }
        .toast.show { transform: translateY(0); }
        .toast.error { background: #e74c3c; }

        /* ── API docs ── */
        .api-section { margin-top: 40px; background: #1a1a2e; border-radius: 14px;
                       padding: 24px; border: 1px solid #2a2a3e; }
        .api-section h2 { color: #f39c12; margin-bottom: 16px; }
        .endpoint { background: #0f0f1a; padding: 10px 14px; border-radius: 8px;
                    margin-bottom: 8px; font-family: monospace; font-size: 13px;
                    display: flex; align-items: center; gap: 12px; }
        .method { font-weight: bold; min-width: 60px; }
        .get { color: #2ecc71; } .post { color: #3498db; }
        .put { color: #f39c12; } .delete { color: #e74c3c; }

        @media(max-width: 768px) {
            .form-grid { grid-template-columns: 1fr; }
            .header { padding: 20px; }
            .header h1 { font-size: 1.6em; }
        }
    </style>
</head>
<body>

<div class="header">
    <h1>🎬 Movie Watchlist</h1>
    <p>Track what you've watched, what you're watching, and what's next</p>
</div>

<div class="container">

    <!-- ── Add Movie Form ── -->
    <div class="add-section">
        <h2>➕ Add a Movie</h2>
        <div class="form-grid">
            <div class="form-group">
                <label>Title *</label>
                <input id="f-title" type="text" placeholder="e.g. Inception">
            </div>
            <div class="form-group">
                <label>Genre</label>
                <input id="f-genre" type="text" placeholder="e.g. Sci-Fi">
            </div>
            <div class="form-group">
                <label>Year</label>
                <input id="f-year" type="number" placeholder="2024" min="1900" max="2099">
            </div>
            <div class="form-group">
                <label>Rating (0–10)</label>
                <input id="f-rating" type="number" step="0.1" min="0" max="10" placeholder="8.5">
            </div>
            <div class="form-group">
                <label>Status</label>
                <select id="f-status">
                    <option value="watchlist">Watchlist</option>
                    <option value="watching">Watching</option>
                    <option value="watched">Watched</option>
                </select>
            </div>
            <button class="btn btn-primary" onclick="addMovie()">Add</button>
        </div>
    </div>

    <!-- ── Movies Table ── -->
    <div class="table-section">
        <div class="table-header">
            <h2>🎥 Your Collection</h2>
            <span class="count-badge" id="count-badge">0 movies</span>
        </div>
        <table>
            <thead>
                <tr>
                    <th>#</th>
                    <th>Title</th>
                    <th>Genre</th>
                    <th>Year</th>
                    <th>Rating</th>
                    <th>Status</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody id="movies-tbody">
                <tr><td colspan="7" style="text-align:center;color:#666;padding:32px">Loading…</td></tr>
            </tbody>
        </table>
    </div>

    <!-- ── API Docs ── -->
    <div class="api-section">
        <h2>📡 REST API Endpoints</h2>
        <div class="endpoint"><span class="method get">GET</span> /movies — List all movies</div>
        <div class="endpoint"><span class="method post">POST</span> /movies — Add a movie (JSON body)</div>
        <div class="endpoint"><span class="method get">GET</span> /movies/&lt;id&gt; — Get one movie</div>
        <div class="endpoint"><span class="method put">PUT</span> /movies/&lt;id&gt; — Update a movie (JSON body)</div>
        <div class="endpoint"><span class="method delete">DELETE</span> /movies/&lt;id&gt; — Delete a movie</div>
    </div>

</div>

<!-- ── Edit Modal ── -->
<div class="modal-overlay" id="edit-modal">
    <div class="modal">
        <h3>✏️ Edit Movie</h3>
        <input type="hidden" id="edit-id">
        <div class="modal-grid">
            <div class="form-group full">
                <label>Title *</label>
                <input id="edit-title" type="text">
            </div>
            <div class="form-group">
                <label>Genre</label>
                <input id="edit-genre" type="text">
            </div>
            <div class="form-group">
                <label>Year</label>
                <input id="edit-year" type="number" min="1900" max="2099">
            </div>
            <div class="form-group">
                <label>Rating (0–10)</label>
                <input id="edit-rating" type="number" step="0.1" min="0" max="10">
            </div>
            <div class="form-group">
                <label>Status</label>
                <select id="edit-status">
                    <option value="watchlist">Watchlist</option>
                    <option value="watching">Watching</option>
                    <option value="watched">Watched</option>
                </select>
            </div>
        </div>
        <div class="modal-actions">
            <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
            <button class="btn btn-primary" onclick="saveEdit()">Save Changes</button>
        </div>
    </div>
</div>

<!-- ── Toast ── -->
<div class="toast" id="toast"></div>

<script>
    // ── Utilities ──
    function showToast(msg, isError = false) {
        const t = document.getElementById('toast');
        t.textContent = msg;
        t.className = 'toast' + (isError ? ' error' : '');
        t.classList.add('show');
        setTimeout(() => t.classList.remove('show'), 3000);
    }

    function starsHtml(rating) {
        if (!rating) return '<span style="color:#666">N/A</span>';
        const full = Math.round(parseFloat(rating));
        return '<span class="stars">' + '⭐'.repeat(Math.min(full, 10)) + '</span> <small style="color:#aaa">(' + rating + ')</small>';
    }

    function badgeHtml(status) {
        const map = { watched: 'badge-watched', watching: 'badge-watching', watchlist: 'badge-watchlist' };
        return `<span class="badge ${map[status] || ''}">${status}</span>`;
    }

    // ── Load movies ──
    async function loadMovies() {
        const res = await fetch('/movies');
        const movies = await res.json();
        const tbody = document.getElementById('movies-tbody');
        const badge = document.getElementById('count-badge');
        badge.textContent = movies.length + ' movie' + (movies.length !== 1 ? 's' : '');

        if (movies.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" style="text-align:center;color:#666;padding:32px">No movies yet. Add one above!</td></tr>';
            return;
        }

        tbody.innerHTML = movies.map(m => `
            <tr>
                <td style="color:#666">${m.id}</td>
                <td><strong>${m.title}</strong></td>
                <td style="color:#aaa">${m.genre || '—'}</td>
                <td style="color:#aaa">${m.release_year || '—'}</td>
                <td>${starsHtml(m.rating)}</td>
                <td>${badgeHtml(m.status)}</td>
                <td>
                    <button class="btn btn-edit" onclick="openEdit(${m.id}, '${m.title.replace(/'/g,"\\'")}', '${m.genre || ''}', '${m.release_year || ''}', '${m.rating || ''}', '${m.status}')">Edit</button>
                    &nbsp;
                    <button class="btn btn-danger" onclick="deleteMovie(${m.id}, '${m.title.replace(/'/g,"\\'")}')">Delete</button>
                </td>
            </tr>
        `).join('');
    }

    // ── Add movie ──
    async function addMovie() {
        const title = document.getElementById('f-title').value.trim();
        if (!title) { showToast('Title is required!', true); return; }
        const body = {
            title,
            genre: document.getElementById('f-genre').value.trim(),
            release_year: parseInt(document.getElementById('f-year').value) || null,
            rating: parseFloat(document.getElementById('f-rating').value) || null,
            status: document.getElementById('f-status').value
        };
        const res = await fetch('/movies', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        });
        if (res.ok) {
            showToast('🎬 Movie added!');
            ['f-title','f-genre','f-year','f-rating'].forEach(id => document.getElementById(id).value = '');
            loadMovies();
        } else {
            const err = await res.json();
            showToast(err.error || 'Error adding movie', true);
        }
    }

    // ── Delete movie ──
    async function deleteMovie(id, title) {
        if (!confirm(`Delete "${title}"?`)) return;
        const res = await fetch('/movies/' + id, { method: 'DELETE' });
        if (res.ok) {
            showToast('🗑️ Movie deleted!');
            loadMovies();
        } else {
            showToast('Error deleting movie', true);
        }
    }

    // ── Edit modal ──
    function openEdit(id, title, genre, year, rating, status) {
        document.getElementById('edit-id').value = id;
        document.getElementById('edit-title').value = title;
        document.getElementById('edit-genre').value = genre;
        document.getElementById('edit-year').value = year;
        document.getElementById('edit-rating').value = rating;
        document.getElementById('edit-status').value = status;
        document.getElementById('edit-modal').classList.add('active');
    }

    function closeModal() {
        document.getElementById('edit-modal').classList.remove('active');
    }

    async function saveEdit() {
        const id = document.getElementById('edit-id').value;
        const title = document.getElementById('edit-title').value.trim();
        if (!title) { showToast('Title is required!', true); return; }
        const body = {
            title,
            genre: document.getElementById('edit-genre').value.trim(),
            release_year: parseInt(document.getElementById('edit-year').value) || null,
            rating: parseFloat(document.getElementById('edit-rating').value) || null,
            status: document.getElementById('edit-status').value
        };
        const res = await fetch('/movies/' + id, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        });
        if (res.ok) {
            showToast('✅ Movie updated!');
            closeModal();
            loadMovies();
        } else {
            showToast('Error updating movie', true);
        }
    }

    // Close modal on overlay click
    document.getElementById('edit-modal').addEventListener('click', function(e) {
        if (e.target === this) closeModal();
    });

    // ── Enter key on add form ──
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !document.getElementById('edit-modal').classList.contains('active')) {
            addMovie();
        }
    });

    // ── Initial load ──
    loadMovies();
</script>

</body>
</html>
"""
with app.app_context():
    init_db()
# ── Home ──────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

# ── API: GET all ──────────────────────────────────────────────────────────────
@app.route("/movies", methods=["GET"])
def get_movies():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM movies ORDER BY added_at DESC")
            movies = cur.fetchall()
    finally:
        conn.close()
    # Convert Decimal to float for JSON serialization
    for m in movies:
        if m.get("rating") is not None:
            m["rating"] = float(m["rating"])
    return jsonify(movies)

# ── API: POST ─────────────────────────────────────────────────────────────────
@app.route("/movies", methods=["POST"])
def add_movie():
    data = request.get_json()
    if not data or not data.get("title"):
        return jsonify({"error": "title is required"}), 400
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO movies (title, genre, release_year, rating, status) VALUES (%s, %s, %s, %s, %s)",
                (
                    data["title"],
                    data.get("genre", ""),
                    data.get("release_year"),
                    data.get("rating"),
                    data.get("status", "watchlist"),
                )
            )
            movie_id = cur.lastrowid
        conn.commit()
    finally:
        conn.close()
    return jsonify({"message": "Movie added!", "id": movie_id}), 201

# ── API: GET one ──────────────────────────────────────────────────────────────
@app.route("/movies/<int:movie_id>", methods=["GET"])
def get_movie(movie_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM movies WHERE id = %s", (movie_id,))
            movie = cur.fetchone()
    finally:
        conn.close()
    if not movie:
        return jsonify({"error": "Movie not found"}), 404
    if movie.get("rating") is not None:
        movie["rating"] = float(movie["rating"])
    return jsonify(movie)

# ── API: PUT ──────────────────────────────────────────────────────────────────
@app.route("/movies/<int:movie_id>", methods=["PUT"])
def update_movie(movie_id):
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    allowed = {"title", "genre", "release_year", "rating", "status"}
    fields = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return jsonify({"error": "Nothing to update"}), 400
    set_clause = ", ".join(f"{k} = %s" for k in fields)
    values = list(fields.values()) + [movie_id]
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(f"UPDATE movies SET {set_clause} WHERE id = %s", values)
            updated = cur.rowcount
        conn.commit()
    finally:
        conn.close()
    if updated == 0:
        return jsonify({"error": "Movie not found"}), 404
    return jsonify({"message": "Movie updated!"})

# ── API: DELETE ───────────────────────────────────────────────────────────────
@app.route("/movies/<int:movie_id>", methods=["DELETE"])
def delete_movie(movie_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM movies WHERE id = %s", (movie_id,))
            deleted = cur.rowcount
        conn.commit()
    finally:
        conn.close()
    if deleted == 0:
        return jsonify({"error": "Movie not found"}), 404
    return jsonify({"message": "Movie deleted!"})

# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
