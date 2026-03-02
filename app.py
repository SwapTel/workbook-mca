from flask import Flask, render_template, request, jsonify
import requests
import os

app = Flask(__name__)

# Fetch API key from environment variables
OPENWEATHER_API_KEY = os.environ.get("OPENWEATHER_API_KEY", "your_api_key_here")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/weather')
def get_weather():
    city = request.args.get('city')
    if not city:
        return jsonify({'error': 'City is required'}), 400

    try:
        # 1. Get coordinates for the city
        geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=1&appid={OPENWEATHER_API_KEY}"
        geo_res = requests.get(geo_url)
        
        if geo_res.status_code != 200 or not geo_res.json():
            return jsonify({'error': 'City not found'}), 404
            
        geo_data = geo_res.json()[0]
        lat, lon, name = geo_data['lat'], geo_data['lon'], geo_data['name']

        # 2. Get current weather
        current_url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=imperial"
        current_res = requests.get(current_url).json()

        # 3. Get 5-day / 3-hour forecast
        forecast_url = f"http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={OPENWEATHER_API_KEY}&units=imperial"
        forecast_res = requests.get(forecast_url).json()

        # Process forecast to get just one reading per day
        daily_forecasts = []
        seen_dates = set()

        for item in forecast_res.get('list', []):
            date = item['dt_txt'].split(' ')[0]
            if date not in seen_dates:
                seen_dates.add(date)
                daily_forecasts.append({
                    'date': date,
                    'high': round(item['main']['temp_max']),
                    'low': round(item['main']['temp_min']),
                    'description': item['weather'][0]['description'],
                    'icon': item['weather'][0]['icon']
                })
            if len(daily_forecasts) == 5:
                break

        return jsonify({
            'city': name,
            'current': {
                'temp': round(current_res['main']['temp']),
                'description': current_res['weather'][0]['description'].title(),
                'icon': current_res['weather'][0]['icon']
            },
            'forecast': daily_forecasts
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)