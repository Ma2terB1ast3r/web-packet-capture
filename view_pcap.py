import os
from flask import render_template_string, send_from_directory, request
import pyshark
import asyncio
from main import app, OUTPUT_DIR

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
        capture.close()
        
        # Convert packets to strings for display
        for pkt in all_packets:
            packet_list.append(str(pkt))
            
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
