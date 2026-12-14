"""Stand-in for a GUI app: opens a TCP port after a delay, then serves until killed.
usage: fake_app.py PORT DELAY_SECONDS"""
import os
import socket
import sys
import time

port, delay = int(sys.argv[1]), float(sys.argv[2])
time.sleep(delay)
s = socket.socket()
s.bind(("127.0.0.1", port))
s.listen()
if os.environ.get('FAKE_STAMP'):  # wall-clock time the port became ready, for the benchmark
    open(os.environ['FAKE_STAMP'], 'w').write(repr(time.time()))
while True:
    s.accept()[0].close()
