
"""
Automated Network CRUD - MikroTik RouterOS Automation

CRUD operations using Python, Netmiko, and MikroTik RouterOS.
"""

import datetime
import os
import yaml

try:
    from netmiko import ConnectHandler
    from netmiko.exceptions import (
        NetmikoAuthenticationException,
        NetmikoTimeoutException,
    )
    NETMIKO_AVAILABLE = True
except ImportError:
    NETMIKO_AVAILABLE = False


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INVENTORY_FILE = os.path.join(BASE_DIR, "devices.yaml")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def load_devices():
    if not os.path.exists(INVENTORY_FILE):
        print("[!] devices.yaml not found.")
        return []

    with open(INVENTORY_FILE, "r", encoding="utf-8") as file:
        data = yaml.safe_load(file) or {}

    devices = data.get("devices", [])
    print(f"[+] Loaded {len(devices)} device(s).")
    return devices


def connect(device):
    if not NETMIKO_AVAILABLE:
        print("[!] Netmiko is not installed.")
        return None

    params = {
        "device_type": device.get("device_type", "mikrotik_routeros"),
        "host": device.get("host"),
        "port": int(device.get("port", 22)),
        "username": device.get("username"),
        "password": device.get("password"),
    }

    try:
        print(f"[*] Connecting to {device.get('name')}...")
        connection = ConnectHandler(**params)
        print(f"[+] Connected to {device.get('name')}.")
        return connection

    except NetmikoTimeoutException:
        print("[!] Connection timed out.")
    except NetmikoAuthenticationException:
        print("[!] Authentication failed.")
    except ValueError as error:
        print(f"[!] Invalid device parameters: {error}")

    return None



def apply_config(device, commands, verify_command=None):
    connection = connect(device)
    if connection is None:
        return False

    success = True

    try:
        for command in commands:
            print(f"[*] Executing: {command}")
            output = connection.send_command(command)
            print(output)

            # Detect common RouterOS command errors.
            error_markers = (
                "failure:",
                "bad command name",
                "input does not match",
                "expected end of command",
                "syntax error",
                "no such item", 
            )

            if any(marker in output.lower() for marker in error_markers):
                print("[!] RouterOS reported a command error.")
                success = False
                break

        if success:
            print("[+] RouterOS configuration command(s) completed.")
            print("[i] RouterOS saves configuration changes automatically.")

            if verify_command:
                print("[*] Verification:")
                verification = connection.send_command(verify_command)
                print(verification)

        return success

    except Exception as error:
        print(f"[!] Configuration error: {error}")
        return False

    finally:
        connection.disconnect()

def show_output(device, command):
    connection = connect(device)
    if connection is None:
        return

    try:
        output = connection.send_command(command)
        print(f"\n----- {device.get('name')} -----")
        print(output)
        print("-" * 50)

    except Exception as error:
        print(f"[!] Read error: {error}")

    finally:
        connection.disconnect()


def quote(value):
    """Escape text for a RouterOS quoted string."""
    value = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{value}"'


# --------------------------------------------------
# CREATE
# --------------------------------------------------

def create_loopback(device, number, ip_address):
    name = f"loopback{number}"

    commands = [
        f"/interface bridge add name={name} protocol-mode=none",
        f"/ip address add address={quote(ip_address)} interface={name}"
    ]

    apply_config(
        device,
        commands,
        f"/ip address print where interface={name}"
    )



def create_vlan(device, vlan_id, vlan_name=""):
    name = f"vlan{vlan_id}"
    comment = f" comment={quote(vlan_name)}" if vlan_name else ""

    # Select the correct physical interface for each router.
    interface = "ether2" if device.get("name") == "R2" else "ether1"

    command = (
        f"/interface vlan add name={name} vlan-id={vlan_id} "
        f"interface={interface}{comment}"
    )

    apply_config(
        device,
        [command],
        f"/interface vlan print where name={name}"
    )


def create_static_route(device, network, next_hop):
    command = (
        f"/ip route add dst-address={quote(network)} "
        f"gateway={quote(next_hop)}"
    )

    apply_config(
        device,
        [command],
        f"/ip route print where dst-address={quote(network)}"
    )


def create_user(device, username, password, privilege="15"):
    # RouterOS uses groups instead of Cisco privilege levels.
    group = "full" if str(privilege) == "15" else "read"

    command = (
        f"/user add name={quote(username)} "
        f"password={quote(password)} group={group}"
    )

    apply_config(
        device,
        [command],
        f"/user print where name={quote(username)}"
    )


# --------------------------------------------------
# READ
# --------------------------------------------------

def read_interfaces(device):
    show_output(device, "/interface print")


def read_routes(device):
    show_output(device, "/ip route print")


def read_vlans(device):
    show_output(device, "/interface vlan print")


def backup_config(device):
    connection = connect(device)
    if connection is None:
        return

    try:
        config = connection.send_command("/export")
        os.makedirs(BACKUP_DIR, exist_ok=True)

        timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        name = device.get("name", "device").replace(" ", "_")
        filename = os.path.join(
            BACKUP_DIR, f"{name}-{timestamp}.rsc"
        )

        with open(filename, "w", encoding="utf-8") as file:
            file.write(config)

        print(f"[+] Configuration backup saved: {filename}")

    except Exception as error:
        print(f"[!] Backup failed: {error}")

    finally:
        connection.disconnect()


# --------------------------------------------------
# UPDATE
# --------------------------------------------------

def update_interface_ip(device, interface, ip_address):
    # Updates the first existing IP on the selected interface.
    # If none exists, adds a new IP.
    command = (
        f':local a [/ip address find where interface={quote(interface)}]; '
        f':if ([:len $a] > 0) do={{'
        f'/ip address set [:pick $a 0] address={quote(ip_address)}'
        f'}} else={{'
        f'/ip address add address={quote(ip_address)} '
        f'interface={quote(interface)}'
        f'}}'
    )

    apply_config(
        device,
        [command],
        f"/ip address print where interface={quote(interface)}"
    )


def update_interface_description(device, interface, description):
    command = (
        f"/interface set [find name={quote(interface)}] "
        f"comment={quote(description)}"
    )

    apply_config(
        device,
        [command],
        f"/interface print detail where name={quote(interface)}"
    )


def update_interface_status(device, interface, enable=True):
    action = "enable" if enable else "disable"

    command = (
        f"/interface {action} [find name={quote(interface)}]"
    )

    apply_config(
        device,
        [command],
        f"/interface print where name={quote(interface)}"
    )


# --------------------------------------------------
# DELETE
# --------------------------------------------------

def delete_loopback(device, number):
    name = f"loopback{number}"

    command = (
        f"/interface bridge remove [find name={name}]"
    )

    apply_config(
        device,
        [command],
        f"/interface bridge print where name={name}"
    )


def delete_vlan(device, vlan_id):
    name = f"vlan{vlan_id}"

    command = (
        f"/interface vlan remove [find name={name}]"
    )

    apply_config(
        device,
        [command],
        f"/interface vlan print where name={name}"
    )


def delete_static_route(device, network, next_hop):
    command = (
        f"/ip route remove [find where dst-address={quote(network)} "
        f"and gateway={quote(next_hop)}]"
    )

    apply_config(
        device,
        [command],
        f"/ip route print where dst-address={quote(network)}"
    )


def delete_user(device, username):
    if username == "admin":
        print("[!] The default admin account cannot be deleted.")
        return

    command = (
        f"/user remove [find name={quote(username)}]"
    )

    apply_config(
        device,
        [command],
        f"/user print where name={quote(username)}"
    )
