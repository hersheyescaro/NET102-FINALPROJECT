from netmiko import ConnectHandler
import yaml

with open("devices.yaml", "r") as file:
    inventory = yaml.safe_load(file)

device = inventory["devices"][0]

try:
    device.pop("name")
    connection = ConnectHandler(**device)
    print("SUCCESS: Connected to MikroTik!")
    print(connection.send_command("/system identity print"))
    connection.disconnect()

except Exception as error:
    print("CONNECTION FAILED:", error)