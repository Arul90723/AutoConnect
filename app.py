
from flask import Flask, render_template, request
from config import Config

app = Flask(__name__)
app.config.from_object(Config)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/drivers")
def drivers():
    area = request.args.get("area", "").strip()

    if not area:
        return "Please enter an area to search.", 400

    return f"""
    <h1>AutoConnect Driver Directory</h1>
    <p>Searching for auto drivers in: {area}</p>
    <p>Driver directory implementation is coming next.</p>
    <a href="/">Back to Home</a>
    """


if __name__ == "__main__":
    app.run(debug=True)
