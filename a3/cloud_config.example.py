# Copy this file to cloud_config.py and fill it in. cloud_config.py is in .gitignore.
MQTT_HOST = "xxxxxxxx.ala.asia-southeast1.emqxsl.com"   # your EMQX deployment address
MQTT_PORT = 8883
MQTT_USER = "pair1-gateway"         # the gateway login from your lecturer's email
MQTT_PASS = "ChangeThisPassword2"
TEAM_ID = "pair1"                    # your team ID from the email
DB = dict(host="localhost", user="gateway", password="ChangeMe123!", database="greenhouse")
TEMP_ALERT_C = 35.0                  # raise an alert at or above this temperature
SOIL_ALERT_PCT = 15                  # raise an alert at or below this soil moisture
