from flask import Flask, render_template_string
from flask import redirect
from flask import request
import subprocess
import os
from flask import send_from_directory

app = Flask(__name__)

# HTML template with a button
html_template = '''
<!doctype html>
<html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
        <title>Web Packet Capture</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                background-color: #343a40;
                color: #f8f9fa;
                margin: 0;
                padding: 0;
            }
            .wrapper {
                width: 80%;
                margin: 0 auto;
                padding: 20px;
                background-color: #495057;
                box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
                border-radius: 8px;
            }
            h1 {
                color: #f8f9fa;
            }
            label {
                display: block;
                margin-top: 10px;
                color: #f8f9fa;
            }
            input[type="number"], input[type="text"] {
                width: 100%;
                padding: 8px;
                margin-top: 5px;
                margin-bottom: 20px;
                border: 1px solid #ced4da;
                border-radius: 4px;
                background-color: #6c757d;
                color: #f8f9fa;
            }
            input[type="submit"] {
                background-color: #007bff;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 4px;
                cursor: pointer;
            }
            input[type="submit"]:hover {
                background-color: #0056b3;
            }
        </style>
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
                <input type="number" id="count" name="count" min="0" value="0"><br><br>
                <label for="duration">Duration (seconds):</label>
                <input type="number" id="duration" name="duration" min="1" value="5"><br><br>
                <label for="interface">Interfaces (comma-separated):</label>
                <input type="text" id="interface" name="interface" value="eth0"><br><br>
                <input type="submit" value="Execute">
            </form>
            <form action="/captures" method="get">
                <input type="submit" value="View Captures">
            </form>
        </div>
    </body>
</html>
'''

def capture(interface, count, duration):
    if count == 0 and duration == 0:
        subprocess.run(["tcpdump", "-i", interface, "-w", f"/tmp/capture_{interface}.pcap"])
    elif count == 0:
        subprocess.run(["timeout", str(duration), "tcpdump", "-i", interface, "-w", f"/tmp/capture_{interface}.pcap"])
    elif duration == 0:
        subprocess.run(["tcpdump", "-c", str(count), "-i", interface, "-w", f"/tmp/capture_{interface}.pcap"])
    else:
        print("Invalid input")

# Function to be executed
def execute_function(count, duration, interfaces):
    print("Function executed on the host!")
    print(f"Count: {count}, Duration: {duration}, Interfaces: {interfaces}")
    interfaces_list = interfaces.split(',')
    threads = []
    for interface in interfaces_list:
        interface = interface.strip()
        print(f"Capturing on interface: {interface}")
        thread = threading.Thread(target=capture, args=(interface, count, duration))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

@app.route('/')
def index():
    return render_template_string(html_template)

@app.route('/execute', methods=['POST'])
def execute():
    count = int(request.form['count'])
    duration = int(request.form['duration'])
    interfaces = request.form['interface']
    execute_function(count, duration, interfaces)
    # return "Capture started"
    return redirect('/captures')

@app.route('/captures')
def list_captures():
    files = os.listdir('/tmp')
    pcap_files = [f for f in files if f.endswith('.pcap')]
    return render_template_string('''
    <!doctype html>
    <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
            <title>Capture Files</title>
            <style>
                body {
                    font-family: Arial, sans-serif;
                    background-color: #343a40;
                    color: #f8f9fa;
                    margin: 0;
                    padding: 0;
                }
                .wrapper {
                    width: 80%;
                    margin: 0 auto;
                    padding: 20px;
                    background-color: #495057;
                    box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
                    border-radius: 8px;
                }
                h1 {
                    color: #f8f9fa;
                }
                label {
                    display: block;
                    margin-top: 10px;
                    color: #f8f9fa;
                }
                input[type="number"], input[type="text"] {
                    width: 100%;
                    padding: 8px;
                    margin-top: 5px;
                    margin-bottom: 20px;
                    border: 1px solid #ced4da;
                    border-radius: 4px;
                    background-color: #6c757d;
                    color: #f8f9fa;
                }
                input[type="submit"] {
                    background-color: #007bff;
                    color: white;
                    padding: 10px 20px;
                    border: none;
                    border-radius: 4px;
                    cursor: pointer;
                }
                input[type="submit"]:hover {
                    background-color: #0056b3;
                }
            </style>
        </head>
        <body>
            <div class="wrapper">
                <h1>Capture Files</h1>
                <ul>
                    {% for file in pcap_files %}
                        <li><a href="/download/{{ file }}">{{ file }}</a></li>
                    {% endfor %}
                </ul>
                <button onclick="location.href='/'">Back</button>
            </div>
        </body>
    </html>
    ''', pcap_files=pcap_files)

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory('/tmp', filename)

if __name__ == '__main__':
        # app.run(host='0.0.0.0', port=5000)
    from waitress import serve
    import threading
    serve(app, host="0.0.0.0", port=8080)