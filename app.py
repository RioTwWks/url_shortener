from flask import Flask, render_template, request, redirect, flash, jsonify
import string
import random
import sqlite3

# Добавлено создание экземпляра Flask
app = Flask(__name__)
app.secret_key = "your_secret_key"  # Set a secret key for flash messages

# Подключиться к базе данных SQLite
conn = sqlite3.connect("urls.db", check_same_thread=False)
db = conn.cursor()

# Создать таблицу urls, если она не существует
db.execute(
    """CREATE TABLE IF NOT EXISTS urls
              (id INTEGER PRIMARY KEY AUTOINCREMENT,
               original_url TEXT NOT NULL,
               short_url TEXT NOT NULL,
               created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"""
)
conn.commit()

def generate_short_url():
    characters = string.ascii_letters + string.digits
    short_url = "".join(random.choice(characters) for _ in range(6))
    return short_url

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        original_url = request.form["original_url"]
        if not original_url:
            flash("Пожалуйста, введите URL.", "error")  # Use flash for error messages
            return render_template("index.html")  # Render the template again to show the error
        short_url = generate_short_url()

        # Вставить исходную и сокращенную ссылки в базу данных
        db.execute(
            "INSERT INTO urls (original_url, short_url) VALUES (?,?)",
            (original_url, short_url),
        )
        conn.commit()

        return render_template("index.html", short_url=short_url)

    return render_template("index.html")

@app.route("/<short_url>")
def redirect_to_url(short_url):
    # Получить исходную ссылку из базы данных на основе сокращенной ссылки
    db.execute("SELECT original_url FROM urls WHERE short_url=?", (short_url,))
    result = db.fetchone()

    if result:
        original_url = result[0]
        return redirect(original_url)

    return render_template("index.html")

@app.route("/history")
def history():
    # Получить все ссылки из базы данных, отсортированные по самой свежей
    db.execute(
        "SELECT original_url, short_url, created_at FROM urls ORDER BY created_at DESC"
    )
    results = db.fetchall()
    return render_template("history.html", results=results)

@app.route("/api/shorten", methods=["POST"])
def shorten_api():
    """
    API endpoint to shorten a URL.
    Expects a JSON payload with "url" key.
    Returns a JSON response with the shortened URL.
    """
    if request.method == "POST":
        try:
            data = request.get_json()
            original_url = data.get("url")

            if not original_url:
                return jsonify({"error": "URL is required"}), 400  # Bad Request

            short_url = generate_short_url()
            db.execute(
                "INSERT INTO urls (original_url, short_url) VALUES (?,?)",
                (original_url, short_url),
            )
            conn.commit()

            shortened_url = request.host_url + short_url  # Construct full URL

            return jsonify({"short_url": shortened_url}), 201  # Created
        except Exception as e:
            print(f"Error shortening URL: {e}")  # Log the error
            return jsonify({"error": "Internal server error"}), 500  # Internal Server Error


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=8080)
