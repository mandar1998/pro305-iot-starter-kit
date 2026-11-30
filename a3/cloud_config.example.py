# Copy this file to cloud_config.py and fill it in. cloud_config.py is in .gitignore.
MQTT_HOST = "xxxxxxxx.ala.asia-southeast1.emqxsl.com"   # your EMQX deployment address
MQTT_PORT = 8883
MQTT_USER = "team-gateway"          # a separate EMQX login from the devices
MQTT_PASS = "ChangeThisPassword2"
TEAM_ID = "team1"
DB = dict(host="localhost", user="gateway", password="ChangeMe123!", database="greenhouse")
TEMP_ALERT_C = 35.0                  # raise an alert at or above this temperature
SOIL_ALERT_PCT = 15                  # raise an alert at or below this soil moisture
