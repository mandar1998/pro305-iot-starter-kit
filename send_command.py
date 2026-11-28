"""Send a command to the node: FAN_ON, FAN_OFF, PUMP_ON, PUMP_OFF or AUTO.
  python send_command.py A240224 FAN_ON
"""
import sys
import paho.mqtt.publish as publish

student, cmd = sys.argv[1], sys.argv[2].upper()
publish.single(f"aiat/pro305/{student}/greenhouse/cmd", cmd, hostname="broker.hivemq.com")
print("sent", cmd)
