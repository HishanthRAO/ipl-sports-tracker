from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from functools import wraps
import sqlite3
import os
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = 'ipl-secret-key-change-in-production'

DATABASE = 'ipl.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()

    # Users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Matches table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team1 TEXT NOT NULL,
            team2 TEXT NOT NULL,
            match_date TIMESTAMP NOT NULL,
            venue TEXT,
            status TEXT DEFAULT 'upcoming',
            winner TEXT,
            team1_score TEXT,
            team2_score TEXT,
            points INTEGER DEFAULT 15,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Predictions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            match_id INTEGER NOT NULL,
            predicted_winner TEXT NOT NULL,
            points_earned INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (match_id) REFERENCES matches (id),
            UNIQUE(user_id, match_id)
        )
    ''')

    # User scores table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            total_points INTEGER DEFAULT 0,
            matches_played INTEGER DEFAULT 0,
            matches_won INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (id),
            UNIQUE(user_id)
        )
    ''')

    # Create default admin user
    cursor.execute("SELECT * FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            ('admin', 'admin123', 1)
        )

    conn.commit()
    conn.close()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT is_admin FROM users WHERE id = ?", (session['user_id'],))
        result = cursor.fetchone()
        conn.close()
        if not result or not result['is_admin']:
            flash('Admin access required', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    conn = get_db()
    cursor = conn.cursor()

    # Get upcoming matches
    cursor.execute('''
        SELECT * FROM matches
        WHERE match_date >= datetime('now')
        ORDER BY match_date LIMIT 5
    ''')
    upcoming_matches = cursor.fetchall()

    # Get leaderboard
    cursor.execute('''
        SELECT u.username, us.total_points, us.matches_won, us.matches_played
        FROM user_scores us
        JOIN users u ON us.user_id = u.id
        ORDER BY us.total_points DESC LIMIT 10
    ''')
    leaderboard = cursor.fetchall()

    conn.close()

    return render_template('index.html',
                         upcoming_matches=upcoming_matches,
                         leaderboard=leaderboard)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?",
                      (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            flash(f'Welcome {username}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid credentials', 'danger')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db()
        cursor = conn.cursor()

        try:
            cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                         (username, password))
            user_id = cursor.lastrowid
            cursor.execute("INSERT INTO user_scores (user_id) VALUES (?)", (user_id,))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Username already exists', 'danger')
        finally:
            conn.close()

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'success')
    return redirect(url_for('index'))

@app.route('/schedule')
def schedule():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM matches
        ORDER BY match_date
    ''')
    matches = cursor.fetchall()
    conn.close()
    return render_template('schedule.html', matches=matches)

@app.route('/predict', methods=['GET', 'POST'])
@login_required
def predict():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        match_id = request.form['match_id']
        predicted_winner = request.form['predicted_winner']

        cursor.execute('''
            INSERT OR REPLACE INTO predictions (user_id, match_id, predicted_winner)
            VALUES (?, ?, ?)
        ''', (session['user_id'], match_id, predicted_winner))
        conn.commit()
        flash('Prediction saved!', 'success')
        return redirect(url_for('predict'))

    # Get upcoming matches for prediction
    cursor.execute('''
        SELECT m.*, p.predicted_winner
        FROM matches m
        LEFT JOIN predictions p ON m.id = p.match_id AND p.user_id = ?
        WHERE m.match_date >= datetime('now') AND m.status = 'upcoming'
        ORDER BY m.match_date
    ''', (session['user_id'],))
    matches = cursor.fetchall()
    conn.close()

    return render_template('predict.html', matches=matches)

@app.route('/leaderboard')
def leaderboard():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.username, us.total_points, us.matches_won, us.matches_played,
               ROUND(CAST(us.matches_won AS FLOAT) / NULLIF(us.matches_played, 0) * 100, 2) as win_percentage
        FROM user_scores us
        JOIN users u ON us.user_id = u.id
        ORDER BY us.total_points DESC
    ''')
    players = cursor.fetchall()
    conn.close()
    return render_template('leaderboard.html', players=players)

# Admin Routes
@app.route('/admin')
@admin_required
def admin():
    conn = get_db()
    cursor = conn.cursor()

    # Get stats
    cursor.execute("SELECT COUNT(*) as total_matches FROM matches")
    total_matches = cursor.fetchone()['total_matches']

    cursor.execute("SELECT COUNT(*) as total_users FROM users WHERE is_admin = 0")
    total_users = cursor.fetchone()['total_users']

    cursor.execute("SELECT COUNT(*) as upcoming FROM matches WHERE status = 'upcoming'")
    upcoming = cursor.fetchone()['upcoming']

    cursor.execute("SELECT COUNT(*) as completed FROM matches WHERE status = 'completed'")
    completed = cursor.fetchone()['completed']

    conn.close()

    return render_template('admin/dashboard.html',
                         total_matches=total_matches,
                         total_users=total_users,
                         upcoming=upcoming,
                         completed=completed)

@app.route('/admin/matches', methods=['GET', 'POST'])
@admin_required
def admin_matches():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'add':
            team1 = request.form['team1']
            team2 = request.form['team2']
            match_date = request.form['match_date']
            venue = request.form['venue']
            points = request.form.get('points', 15)

            cursor.execute('''
                INSERT INTO matches (team1, team2, match_date, venue, points)
                VALUES (?, ?, ?, ?, ?)
            ''', (team1, team2, match_date, venue, points))
            conn.commit()
            flash('Match added successfully!', 'success')

        elif action == 'update':
            match_id = request.form['match_id']
            winner = request.form['winner']
            team1_score = request.form.get('team1_score', '')
            team2_score = request.form.get('team2_score', '')

            # Update match
            cursor.execute('''
                UPDATE matches
                SET status = 'completed', winner = ?, team1_score = ?, team2_score = ?
                WHERE id = ?
            ''', (winner, team1_score, team2_score, match_id))

            # Calculate points for predictions
            cursor.execute("SELECT points FROM matches WHERE id = ?", (match_id,))
            match_points = cursor.fetchone()['points']

            # Award points to correct predictions
            cursor.execute('''
                UPDATE predictions
                SET points_earned = ?
                WHERE match_id = ? AND predicted_winner = ?
            ''', (match_points, match_id, winner))

            # Update user scores
            cursor.execute('''
                SELECT user_id, SUM(points_earned) as total,
                       COUNT(*) as played, SUM(CASE WHEN points_earned > 0 THEN 1 ELSE 0 END) as won
                FROM predictions
                GROUP BY user_id
            ''')
            for row in cursor.fetchall():
                cursor.execute('''
                    INSERT OR REPLACE INTO user_scores
                    (user_id, total_points, matches_played, matches_won)
                    VALUES (?, ?, ?, ?)
                ''', (row['user_id'], row['total'], row['played'], row['won']))

            conn.commit()
            flash('Match updated and points awarded!', 'success')

    cursor.execute('''
        SELECT m.*,
               (SELECT COUNT(*) FROM predictions WHERE match_id = m.id) as prediction_count
        FROM matches m
        ORDER BY m.match_date DESC
    ''')
    matches = cursor.fetchall()
    conn.close()

    return render_template('admin/matches.html', matches=matches)

@app.route('/admin/users')
@admin_required
def admin_users():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.*, us.total_points, us.matches_won
        FROM users u
        LEFT JOIN user_scores us ON u.id = us.user_id
        WHERE u.is_admin = 0
        ORDER BY us.total_points DESC
    ''')
    users = cursor.fetchall()
    conn.close()
    return render_template('admin/users.html', users=users)

# API for live updates
@app.route('/api/matches')
def api_matches():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, team1, team2, match_date, venue, status, winner, team1_score, team2_score
        FROM matches
        WHERE match_date >= datetime('now', '-1 day')
        ORDER BY match_date
    ''')
    matches = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(matches)

@app.route('/api/leaderboard')
def api_leaderboard():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT u.username, us.total_points, us.matches_won
        FROM user_scores us
        JOIN users u ON us.user_id = u.id
        ORDER BY us.total_points DESC
        LIMIT 20
    ''')
    players = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(players)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
