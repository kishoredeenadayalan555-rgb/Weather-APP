from flask import Flask, render_template, request
import requests

app = Flask(__name__)

API_KEY = "1740a81ca7f5c3c60db15e3c920c2315"


def get_coordinates(city):
    # Try 1: Geocoding API (global, no country restriction)
    url = f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=5&appid={API_KEY}"
    res = requests.get(url)

    if res.status_code == 200 and res.json():
        return res.json()[0]

    # Try 2: Direct weather search — better fuzzy matching
    url2 = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={API_KEY}&units=metric"
    res2 = requests.get(url2)

    if res2.status_code == 200:
        data = res2.json()
        return {
            "lat":     data["coord"]["lat"],
            "lon":     data["coord"]["lon"],
            "name":    data["name"],
            "country": data["sys"].get("country", "")
        }

    return None


def get_weather(lat, lon):
    url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
    res = requests.get(url)
    if res.status_code != 200:
        return None
    return res.json()


def build_weather_dict(geo, wdata):
    visibility_km = round(wdata.get("visibility", 0) / 1000, 1) if "visibility" in wdata else None
    wind_speed    = wdata.get("wind", {}).get("speed")

    weather = {
        "city":        geo.get("name") or wdata.get("name", ""),
        "country":     geo.get("country", ""),
        "state":       geo.get("state", ""),
        "temp":        wdata["main"]["temp"],
        "feels_like":  wdata["main"]["feels_like"],
        "humidity":    wdata["main"]["humidity"],
        "description": wdata["weather"][0]["description"] if wdata.get("weather") else "N/A",
        "icon":        wdata["weather"][0]["icon"]        if wdata.get("weather") else "01d",
    }

    if wind_speed is not None:
        weather["wind_speed"] = wind_speed
    if visibility_km is not None:
        weather["visibility"] = visibility_km

    return weather


@app.route("/", methods=["GET", "POST"])
def home():
    weather = None
    error   = None

    if request.method == "POST":
        city = request.form.get("city", "").strip()

        if not city:
            error = "Please enter a city name."
            return render_template("index.html", weather=None, error=error)

        geo = get_coordinates(city)
        if not geo:
            error = f'"{city}" not found. Check the spelling or try a nearby larger town.'
            return render_template("index.html", weather=None, error=error)

        wdata = get_weather(geo["lat"], geo["lon"])
        if not wdata:
            error = "Weather data unavailable for this location."
            return render_template("index.html", weather=None, error=error)

        weather = build_weather_dict(geo, wdata)

    return render_template("index.html", weather=weather, error=error)


@app.route("/location")
def location():
    lat = request.args.get("lat")
    lon = request.args.get("lon")

    if not lat or not lon:
        return "Missing coordinates", 400

    wdata = get_weather(lat, lon)
    if not wdata:
        return "Weather not found", 404

    geo = {
        "name":    wdata.get("name", "Your Location"),
        "country": wdata.get("sys", {}).get("country", ""),
        "state":   "",
    }

    weather = build_weather_dict(geo, wdata)
    return render_template("index.html", weather=weather)


if __name__ == "__main__":
    app.run(debug=True)