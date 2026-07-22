# Web Packet Capture

# Imports
from flask import Flask, render_template_string, redirect, request, send_from_directory
from waitress import serve
import subprocess
import os
import time
import threading

# Initialize Flask app
app = Flask(__name__)

# Constants
OUTPUT_DIR = './captures'
DEFAULT_COUNT = 0
DEFAULT_DURATION = 5
DEFAULT_INTERFACES = 'eth0'

# Run a single packet capture using tcpdump
def capture_interface(interface, count, duration, output_dir, timestamp):
    '''Captures packets on a single interface
    Args:
        interface (str): Interface to capture on
        count (int): Number of packets to capture
        duration (int): Duration of capture in seconds
        output_dir (str): Directory to save the capture file
        timestamp (int): Timestamp to use in the capture file name
    Returns:
        Void
    '''
    if count > 0:
        subprocess.run(["timeout", str(duration), "tcpdump", "-c", str(count), "-i", interface, "-w", os.path.join(output_dir, f"{timestamp}_{interface}.pcap")])
    else:
        subprocess.run(["timeout", str(duration), "tcpdump", "-i", interface, "-w", os.path.join(output_dir, f"{timestamp}_{interface}.pcap")])
    return

# Captures packets on multiple interfaces
def capture_interfaces(count, duration, interfaces):
    '''Captures packets on multiple interfaces in parallel
    Args:
        count (int): Number of packets to capture
        duration (int): Duration of capture in seconds
        interfaces (list): List of interfaces to capture on
    Returns:
        str: The directory where the capture files are saved
    '''
    print(f"Scanning with:\nCount: {count}\nDuration: {duration}\nInterfaces: {interfaces}")

    timestamp = time.strftime("%Y.%m.%d-%H.%M.%S")
    output_dir = os.path.join(OUTPUT_DIR, f"capture_{timestamp}")

    os.makedirs(output_dir, exist_ok=True)
    threads = []
    for interface in interfaces:
        interface = interface.strip()
        print(f"Capturing on interface: {interface}")
        thread = threading.Thread(target=capture_interface, args=(interface, count, duration, output_dir, timestamp))
        threads.append(thread)
        thread.start()
    for thread in threads:
        thread.join()

    return output_dir


# Routes

# Main page
@app.route('/')
def index():
    return render_template_string('''
    <!doctype html>
    <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
            <title>Web Packet Capture</title>
            <link rel="stylesheet" href="/static/style.css">
            <script>
                document.addEventListener("DOMContentLoaded", function() {
                    const form = document.querySelector("form[action='/capture']");
                    form.addEventListener("submit", function(event) {
                        event.preventDefault();
                        const waitingMessage = document.createElement("div");
                        waitingMessage.textContent = "Please wait, capturing packets...";
                        waitingMessage.style.color = "#cad3f5";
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
                <form action="/capture" method="POST">
                    <label for="count">Packet Count:</label>
                    <input type="number" id="count" name="count" min="0" value="{{DEFAULT_COUNT}}"><br>
                    <label for="duration">Duration (seconds):</label>
                    <input type="number" id="duration" name="duration" min="1" value="{{DEFAULT_DURATION}}"><br>
                    <label for="interface">Interfaces (comma-separated):</label>
                    <input type="text" id="interface" name="interface" value="{{DEFAULT_INTERFACES}}"><br>
                    <input type="submit" value="Capture">
                </form><br>
                <a href="/captures">View Captures</a>
            </div>
        </body>
    </html>
    ''', DEFAULT_COUNT=DEFAULT_COUNT, DEFAULT_DURATION=DEFAULT_DURATION, DEFAULT_INTERFACES=DEFAULT_INTERFACES)

# Capture packets with form data
@app.route('/capture', methods=['POST'])
def capture():
    count = int(request.form['count'])
    if count < 0:
        return "Invalid packet count", 400

    duration = int(request.form['duration'])
    if duration < 1:
        return "Invalid duration", 400

    interfaces = [i.strip() for i in request.form['interface'].split(',')]
    for interface in interfaces:
        if not interface.isalnum():
            return f"Invalid interface name: {interface}", 400

    output_dir = capture_interfaces(count, duration, interfaces)

    return redirect(f'/captures/capture_{output_dir.split("_")[-1]}')

# List all the packet captures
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
                        <li><a href="/captures/{{ dir }}">{{ dir }}</a>
                            <ul>
                                {% for file in files %}
                                    <li><a href="/download/{{ dir }}/{{ file }}">{{ file }}</a></li>
                                {% endfor %}
                            </ul>
                        </li>
                    {% endfor %}
                </ul>
                <a href="/">Back</a>
            </div>
        </body>
    </html>
    ''', captures=captures)

# List all the files in a specific capture folder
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
                        <li>
                            <a href="/download/capture_{{ capture_id }}/{{ file }}">{{ file }}</a>
                            | <a href="/view/capture_{{ capture_id }}/{{ file }}">View</a>
                        </li>
                    {% endfor %}
                </ul>
                <a href="/captures">Back</a>
            </div>
        </body>
    </html>
    ''', capture_id=capture_id, pcap_files=pcap_files)

import os
from flask import render_template_string, send_from_directory, request
import pyshark
import asyncio


@app.route('/view/capture_<capture_id>/<filename>')
def view_pcap(capture_id, filename):
    capture_dir = os.path.join(OUTPUT_DIR, f"capture_{capture_id}")
    file_path = os.path.join(capture_dir, filename)
    if not os.path.exists(file_path):
        return "PCAP file not found", 404
    
    try:
        # Ensure an event loop exists for this thread
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        # Open the capture file and force load all packets
        capture = pyshark.FileCapture(file_path, only_summaries=True)
        packet_list = []
        
        # Force load all packets by converting to list
        all_packets = list(capture)
        print(all_packets)
        capture.close()
        
        # Convert packets to strings for display
        for pkt in all_packets:
            packet_list.append(str(pkt))
            print(packet_list) 
        print(packet_list)
    except Exception as e:
        return f"Error reading pcap: {e}", 500
    return render_template_string('''
    <!doctype html>
    <html lang="en">
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no">
            <title>View PCAP - {{ filename }}</title>
            <link rel="stylesheet" href="/static/style.css">
        </head>
        <body>
            <div class="wrapper">
                <h1>PCAP Contents: {{ filename }}</h1>
                <pre style="background:#232946;color:#cad3f5;max-height:600px;overflow:auto;">{{ packets|join('\n') }}</pre>
                <a href="/captures/capture_{{ capture_id }}">Back</a>
            </div>
        </body>
    </html>
    ''', filename=filename, packets=packet_list, capture_id=capture_id)



# Download a specific file
@app.route('/download/capture_<capture_id>/<filename>')
def download_specific_file(capture_id, filename):
    capture_dir = os.path.join(OUTPUT_DIR, f"capture_{capture_id}")
    return send_from_directory(capture_dir, filename)

if __name__ == '__main__':
    serve(app, host="0.0.0.0", port=8080)