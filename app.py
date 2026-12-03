from flask import Flask, request, render_template_string, jsonify, send_file
from pyngrok import ngrok
import datetime
import csv
import os

app = Flask(__name__)

tank_height = None
latest_distance = None
data_points = []

CSV_FILE = 'data.csv'

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Depo Su Seviyesi</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <style>
        body {
            font-family: Arial, sans-serif;
            background-color: #f4f6f8;
            margin: 20px;
            color: #333;
        }
        h2, h3 {
            color: #2c3e50;
        }
        form {
            margin-bottom: 20px;
        }
        input[type="number"] {
            padding: 8px;
            margin-right: 10px;
            border: 1px solid #ccc;
            border-radius: 6px;
        }
        button {
            padding: 8px 16px;
            background-color: #3498db;
            color: white;
            border: none;
            border-radius: 6px;
            cursor: pointer;
        }
        button:hover {
            background-color: #2980b9;
        }
        table {
            border-collapse: collapse;
            width: 100%;
            background-color: #fff;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
            border-radius: 6px;
        }
        thead {
            display: table;
            width: 100%;
            table-layout: fixed;
        }
        tbody {
            display: block;
            max-height: 250px;
            overflow-y: auto;
            width: 100%;
        }
        thead tr {
            position: sticky;
            top: 0;
            background-color: #3498db;
            color: white;
        }
        tbody tr {
            display: table;
            width: 100%;
            table-layout: fixed;
        }
        th, td {
            width: 33%;
            text-align: center;
            padding: 8px 10px;
            white-space: nowrap;
            box-sizing: border-box;
        }
        tbody tr:nth-child(even) {
            background-color: #f2f2f2;
        }
        #chart {
            margin-top: 30px;
            padding: 20px;
            background-color: #fff;
            border: 2px solid #3498db;
            border-radius: 10px;
        }
        .gauge-container {
            margin-top: 10px;
            width: 100%;
            max-width: 400px;
            position: relative;
        }
        .gauge-bar {
            width: 100%;
            background-color: #ddd;
            border-radius: 25px;
            overflow: hidden;
            height: 25px;
            position: relative;
        }
        .gauge-fill {
            height: 25px;
            line-height: 25px;
            color: white;
            text-align: center;
            white-space: nowrap;
            transition: width 0.5s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            position: relative;
            z-index: 1;
        }
        .gauge-fill span {
            position: absolute;
            width: 100%;
            left: 0;
        }
    </style>
</head>
<body>
    <h2>Depo Su Seviyesi Takibi</h2>
    <form method="POST" action="/set_height">
        Depo Yüksekliğini Girin (cm): <input type="number" name="height" required>
        <button type="submit">Ayarla</button>
    </form>
    <form method="GET" action="/download_data" style="margin-bottom:20px;">
        <button type="submit">Verileri İndir (CSV)</button>
    </form>

    <hr>
    <h3>Son Ölçüm:</h3>
    <div id="measurement-info">
        {% if tank_height and latest_distance %}
            <p>Depo Yüksekliği: <strong id="tank-height">{{ tank_height }}</strong> cm</p>
            <p>Ölçülen Mesafe: <strong id="latest-distance">{{ latest_distance }}</strong> cm</p>
            <p><strong>Doluluk: %<span id="fill-percentage">{{ percentage }}</span></strong></p>

            <div class="gauge-container">
                <div class="gauge-bar">
                    <div class="gauge-fill" id="gauge-fill" style="width: {{ percentage }}%; background-color: {% if percentage < 30 %}#e74c3c{% elif percentage < 70 %}#f1c40f{% else %}#2ecc71{% endif %};">
                        <span id="gauge-text">{{ percentage }}%</span>
                    </div>
                </div>
            </div>
        {% else %}
            <p>Henüz veri girilmedi.</p>
        {% endif %}
    </div>

    <h3>Ölçüm Verileri</h3>
    <table>
        <thead>
            <tr>
                <th>Zaman</th>
                <th>Mesafe (cm)</th>
                <th>Doluluk (%)</th>
            </tr>
        </thead>
        <tbody id="data-table-body">
            {% for entry in data_points %}
                <tr>
                    <td>{{ entry['time'] }}</td>
                    <td>{{ entry['distance'] }}</td>
                    <td>{{ entry['fill_percentage'] }}</td>
                </tr>
            {% endfor %}
        </tbody>
    </table>

    <hr>
    <h3>Grafik</h3>
    <div id="chart"></div>

    <script>
        function fetchData() {
            $.get('/get_data', function(data) {
                var timestamps = data.timestamps;
                var distances = data.distances;

                var trace = {
                    x: timestamps,
                    y: distances,
                    type: 'scatter',
                    mode: 'lines+markers',
                    line: { color: '#3498db' }
                };

                var layout = {
                    title: 'Depo Su Seviyesi Zaman Grafiği',
                    xaxis: { title: 'Zaman' },
                    yaxis: { title: 'Mesafe (cm)' }
                };

                Plotly.newPlot('chart', [trace], layout);
            });
        }

        function updateMeasurements() {
            $.get('/latest_data', function(data) {
                if (data.tank_height !== null && data.latest_distance !== null) {
                    $('#tank-height').text(data.tank_height);
                    $('#latest-distance').text(data.latest_distance);
                    $('#fill-percentage').text(data.percentage);

                    let fillPercent = data.percentage;
                    $('#gauge-fill').css('width', fillPercent + '%');
                    $('#gauge-text').text(fillPercent + '%');

                    if (fillPercent < 30) {
                        $('#gauge-fill').css('background-color', '#e74c3c');
                        $('#gauge-text').css('color', 'white');
                    } else if (fillPercent < 70) {
                        $('#gauge-fill').css('background-color', '#f1c40f');
                        $('#gauge-text').css('color', 'black');
                    } else {
                        $('#gauge-fill').css('background-color', '#2ecc71');
                        $('#gauge-text').css('color', 'white');
                    }

                    let tbody = $('#data-table-body');
                    tbody.empty();

                    data.data_points.forEach(function(entry) {
                        tbody.append(
                            `<tr>
                                <td>${entry.time}</td>
                                <td>${entry.distance}</td>
                                <td>${entry.fill_percentage}</td>
                            </tr>`
                        );
                    });
                }
            });
        }

        $(document).ready(function() {
            fetchData();
            updateMeasurements();
            setInterval(fetchData, 5000);
            setInterval(updateMeasurements, 5000);
        });
    </script>
</body>
</html>
"""

def save_to_csv(entry):
    file_exists = os.path.isfile(CSV_FILE)
    with open(CSV_FILE, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['time', 'distance', 'fill_percentage'])
        if not file_exists:
            writer.writeheader()
        writer.writerow(entry)

@app.route('/', methods=['GET'])
def index():
    if tank_height is not None and latest_distance is not None:
        filled = tank_height - latest_distance
        percentage = max(0, min(100, int((filled / tank_height) * 100)))
    else:
        percentage = None

    return render_template_string(HTML_TEMPLATE,
                                  tank_height=tank_height,
                                  latest_distance=latest_distance,
                                  percentage=percentage,
                                  data_points=data_points)

@app.route('/set_height', methods=['POST'])
def set_height():
    global tank_height
    tank_height = int(request.form['height'])
    return ('Yükseklik ayarlandı. <a href="/">Geri dön</a>')

@app.route('/get_data', methods=['GET'])
def get_data():
    timestamps = [entry['time'] for entry in data_points]
    distances = [entry['distance'] for entry in data_points]
    return jsonify({'timestamps': timestamps, 'distances': distances})

@app.route('/latest_data', methods=['GET'])
def latest_data():
    if tank_height is not None and latest_distance is not None:
        filled = tank_height - latest_distance
        percentage = max(0, min(100, int((filled / tank_height) * 100)))
    else:
        percentage = None

    return jsonify({
        'tank_height': tank_height,
        'latest_distance': latest_distance,
        'percentage': percentage,
        'data_points': data_points
    })

@app.route('/send_data', methods=['POST'])
def receive_data():
    global latest_distance
    data = request.get_json()
    latest_distance = float(data.get('distance'))

    if tank_height is not None:
        filled = tank_height - latest_distance
        percentage = max(0, min(100, int((filled / tank_height) * 100)))
        time_stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = {
            'time': time_stamp,
            'distance': latest_distance,
            'fill_percentage': percentage
        }
        data_points.append(entry)
        save_to_csv(entry)

    return {'status': 'ok'}

@app.route('/download_data', methods=['GET'])
def download_data():
    if not os.path.exists(CSV_FILE):
        return "Henüz veri kaydedilmedi.", 404
    return send_file(CSV_FILE, mimetype='text/csv', as_attachment=True, download_name='depo_su_seviyesi.csv')

if __name__ == '__main__':
    public_url = ngrok.connect(5000)
    print("Genel erişim URL'si:", public_url)
    app.run(port=5000)
