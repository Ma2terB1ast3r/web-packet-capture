# Web Packet Capture

A simple web interface for running packet captures on a remote server using `tcpdump`. I created this to make it easier to run packet captures on my proxmox servers without having to SSH into them to manually run a capture script and copy the files off to view them.

## Features

- Run packet captures on a remote server through a web interface
- Download captures directly from the web interface
- Capture multiple interfaces simultaneously
- Specify capture duration or packet count

## Usage

1. Clone the repository
2. Install the required dependencies
3. Run the python file with appropriate permissions

## Dependencies

### Python

- [Flask](https://pypi.org/project/Flask/)
- [Waitress](https://pypi.org/project/waitress/)

### System

- [tcpdump](https://www.tcpdump.org/)

## TODO

- [X] Move styles to static file
- [ ] Handle HTTP timeout when long captures are run
- [X] Sanistize input
- [ ] Allow additional arguments
- [ ] Multiple themes?
- [ ] Option to delete old captures
- [X] Fix date formatting for better readability
- [X] Expand README
