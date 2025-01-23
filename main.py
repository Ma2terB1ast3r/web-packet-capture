from flask import Flask, render_template_string
from flask import redirect
from flask import request
import subprocess
import os
from flask import send_from_directory
import time

app = Flask(__name__)

# Constants
OUTPUT_DIR = './captures'

# HTML template with a button
html_template = '''
<!doctype html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
        <title>Web Packet Capture</title>
        <link rel="stylesheet" href="/static/style.css">
        <script>
            document.addEventListener("DOMContentLoaded", function() {
                const form = document.querySelector("form[action='/execute']");
                form.addEventListener("submit", function(event) {
                    event.preventDefault();
                    const waitingMessage = document.createElement("div");
                    waitingMessage.textContent = "Please wait, capturing packets...";
                    waitingMessage.style.color = "#f8f9fa";
                    waitingMessage.style.marginTop = "20px";
                    form.appendChild(waitingMessage);
                    setTimeout(() => {
                        form.submit();
                    }, 100);
                });
            });
        </script>
    </head>
    <body>
        <div class="wrapper">
            <h1>Web Packet Capture</h1>
            <form action="/execute" method="POST">
                <label for="count">Packet Count:</label>
                <input type="number" id="count" name="count" min="0" value="0"><br>
                <label for="duration">Duration (seconds):</label>
                <input type="number" id="duration" name="duration" min="1" value="5"><br>
                <label for="interface">Interfaces (comma-separated):</label>
                <input type="text" id="interface" name="interface" value="eth0"><br>
                <input type="submit" value="Execute">
            </form><br>
            <form action="/captures" method="get">
                <input type="submit" value="View Captures">
            </form>
        </div>
    </body>
</html>
'''

# Run a single tcpdump capture
def capture(interface, count, duration, output_dir, timestamp):
    if count == 0 and duration == 0:
        subprocess.run(["tcpdump", "-i", interface, "-w", os.path.join(output_dir, f"{timestamp}_{interface}.pcap")])
    elif count == 0:
        subprocess.run(["timeout", str(duration), "tcpdump", "-i", interface, "-w", os.path.join(output_dir, f"{timestamp}_{interface}.pcap")])
    elif duration == 0:
        subprocess.run(["tcpdump", "-c", str(count), "-i", interface, "-w", os.path.join(output_dir, f"{timestamp}_{interface}.pcap")])
    else:
        print("Invalid input")

# Function to be executed
def execute_function(count, duration, interfaces):
    print("Function executed on the host!")
    print(f"Count: {count}, Duration: {duration}, Interfaces: {interfaces}")
    interfaces_list = interfaces.split(',')
    timestamp = int(time.time())
    output_dir = os.path.join(OUTPUT_DIR, f"capture_{timestamp}")
    os.makedirs(output_dir, exist_ok=True)
    threads = []
    for interface in interfaces_list:
        interface = interface.strip()
        print(f"Capturing on interface: {interface}")
        thread = threading.Thread(target=capture, args=(interface, count, duration, output_dir, timestamp))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    return output_dir

@app.route('/')
def index():
    return render_template_string(html_template)

@app.route('/execute', methods=['POST'])
def execute():
    count = int(request.form['count'])
    duration = int(request.form['duration'])
    interfaces = request.form['interface']
    output_dir = execute_function(count, duration, interfaces)
    # return "Capture started"
    return redirect(f'/captures/capture_{output_dir.split("_")[-1]}')

@app.route('/captures')
def list_captures():
    capture_dirs = [d for d in os.listdir(OUTPUT_DIR) if os.path.isdir(os.path.join(OUTPUT_DIR, d))]
    captures = {}
    for capture_dir in capture_dirs:
        pcap_files = [f for f in os.listdir(os.path.join(OUTPUT_DIR, capture_dir)) if f.endswith('.pcap')]
        captures[capture_dir] = pcap_files
    return render_template_string('''
    <!doctype html>
    <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
            <title>Capture Folders</title>
            <link rel="stylesheet" href="/static/style.css">
        </head>
        <body>
            <div class="wrapper">
                <h1>Capture Folders</h1>
                <ul>
                    {% for dir, files in captures.items() %}
                        <li>{{ dir }}
                            <ul>
                                {% for file in files %}
                                    <li><a href="/download/capture_{{ dir }}/{{ file }}">{{ file }}</a></li>
                                {% endfor %}
                            </ul>
                        </li>
                    {% endfor %}
                </ul>
                <button onclick="location.href='/'">Back</button>
            </div>
        </body>
    </html>
    ''', captures=captures)

@app.route('/captures/capture_<capture_id>')
def specific_capture(capture_id):
    capture_dir = os.path.join(OUTPUT_DIR, f"capture_{capture_id}")
    if not os.path.exists(capture_dir):
        return "Capture not found", 404

    files = os.listdir(capture_dir)
    pcap_files = [f for f in files if f.endswith('.pcap')]
    return render_template_string('''
    <!doctype html>
    <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
            <title>Capture Files</title>
            <link rel="stylesheet" href="/static/style.css">
        </head>
        <body>
            <div class="wrapper">
                <h1>Capture Files for {{ capture_id }}</h1>
                <ul>
                    {% for file in pcap_files %}
                        <li><a href="/download/capture_{{ capture_id }}/{{ file }}">{{ file }}</a></li>
                    {% endfor %}
                </ul>
                <button onclick="location.href='/captures'">Back</button>
            </div>
        </body>
    </html>
    ''', capture_id=capture_id, pcap_files=pcap_files)

@app.route('/download/capture_<capture_id>/<filename>')
def download_specific_file(capture_id, filename):
    capture_dir = os.path.join(OUTPUT_DIR, f"capture_{capture_id}")
    return send_from_directory(capture_dir, filename)

# @app.route('/download/<filename>')
# def download_file(filename):
#     return send_from_directory('/tmp', filename)

if __name__ == '__main__':
        # app.run(host='0.0.0.0', port=5000)
    from waitress import serve
    import threading
    serve(app, host="0.0.0.0", port=8080)