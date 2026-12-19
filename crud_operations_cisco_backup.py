"""
Automated Network CRUD - Network Automation Operations

Netmiko functions for Create / Read / Update / Delete operations on
Cisco IOS devices, plus shared helpers for loading the inventory,
connecting, saving, and verifying changes.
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


INVENTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "devices.yaml")
BACKUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backups")


# --------------------------------------------------------------------------
# Inventory and connection helpers
# --------------------------------------------------------------------------

def load_devices():
    """Read devices.yaml and return the list of device dictionaries."""
    if not os.path.exists(INVENTORY_FILE):
        print(f"[!] Inventory file not found: {INVENTORY_FILE}")
        return []

    with open(INVENTORY_FILE, "r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    devices = data.get("devices", [])
    if devices:
        print(f"[+] Loaded {len(devices)} device(s) from devices.yaml")
    return devices


def connect(device):
    """Open a Netmiko SSH connection to one device.

    Returns the connection object, or None when the connection failed.
    """
    if not NETMIKO_AVAILABLE:
        print("[!] Netmiko is not installed. Run: pip install netmiko")
        return None

    connection_params = {
        "device_type": device.get("device_type", "cisco_ios"),
        "host": device.get("host"),
        "port": int(device.get("port", 22)),
        "username": device.get("username"),
        "password": device.get("password"),
        "secret": device.get("secret", ""),
        "session_log": device.get("session_log"),
    }

    try:
        print(f"[*] Connecting to {device.get('name')} ({device.get('host')})...")
        connection = ConnectHandler(**connection_params)
        if connection_params["secret"]:
            connection.enable()
        print(f"[+] Connected to {device.get('name')}.")
        return connection
    except NetmikoTimeoutException:
        print(f"[!] Connection timed out for {device.get('host')}. "
              f"Check the IP address, SSH port, and reachability.")
    except NetmikoAuthenticationException:
        print(f"[!] Authentication failed for {device.get('host')}. "
              f"Check the username, password, and secret.")
    except ValueError as error:
        print(f"[!] Netmiko rejected the device parameters: {error}")
    return None


def apply_config(device, config_commands, verify_command=None):
    """Push configuration commands, save, and optionally verify the result."""
    connection = connect(device)
    if connection is None:
        return False

    try:
        output = connection.send_config_set(config_commands)
        print("[+] Configuration applied:")
        print(output)

        saved = connection.save_config()
        print("[+] Configuration saved:", saved)

        if verify_command:
            verification = connection.send_command(verify_command)
            print(f"[*] Verification ({verify_command}):")
            print(verification)

        return True
    except Exception as error:          # unexpected device-side failures
        print(f"[!] Error while applying configuration: {error}")
        return False
    finally:
        connection.disconnect()
        print(f"[*] Disconnected from {device.get('name')}.")


def show_output(device, command):
    """Run a show command and print its output."""
    connection = connect(device)
    if connection is None:
        return

    try:
        output = connection.send_command(command, use_textfsm=False)
        print(f"\n----- {device.get('name')}: {command} -----")
        print(output)
        print("-" * 50)
    except Exception as error:
        print(f"[!] Error while running '{command}': {error}")
    finally:
        connection.disconnect()
        print(f"[*] Disconnected from {device.get('name')}.")


# --------------------------------------------------------------------------
# CREATE operations
# --------------------------------------------------------------------------

def create_loopback(device, number, ip_address):
    """Add a loopback interface with the given IP and mask."""
    commands = [
        f"interface Loopback{number}",
        f"ip address {ip_address}",
        "no shutdown",
    ]
    apply_config(device, commands,
                 verify_command=f"show ip interface brief | include Loopback{number}")


def create_vlan(device, vlan_id, vlan_name=""):
    """Add a VLAN, optionally with a name."""
    commands = [f"vlan {vlan_id}"]
    if vlan_name:
        commands.append(f"name {vlan_name}")
    apply_config(device, commands,
                 verify_command=f"show vlan id {vlan_id}")


def create_static_route(device, network, next_hop):
    """Add a static route towards the given network."""
    commands = [f"ip route {network} {next_hop}"]
    apply_config(device, commands,
                 verify_command=f"show ip route static | include {network.split()[0]}")


def create_user(device, username, password, privilege="15"):
    """Add a local user account."""
    commands = [f"username {username} privilege {privilege} password {password}"]
    apply_config(device, commands,
                 verify_command=f"show running-config | include username {username}")


# --------------------------------------------------------------------------
# READ operations
# --------------------------------------------------------------------------

def read_interfaces(device):
    """Display interface status."""
    show_output(device, "show ip interface brief")


def read_routes(device):
    """Display the routing table."""
    show_output(device, "show ip route")


def read_vlans(device):
    """Display VLAN information."""
    show_output(device, "show vlan brief")


def backup_config(device):
    """Save the running configuration to a timestamped local file."""
    connection = connect(device)
    if connection is None:
        return

    try:
        running_config = connection.send_command("show running-config")
        os.makedirs(BACKUP_DIR, exist_ok=True)

        timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        safe_name = device.get("name", "device").replace(" ", "_")
        filename = os.path.join(BACKUP_DIR, f"{safe_name}-{timestamp}.cfg")

        with open(filename, "w", encoding="utf-8") as handle:
            handle.write(running_config)

        print(f"[+] Configuration backed up to {filename}")
    except Exception as error:
        print(f"[!] Error while backing up the configuration: {error}")
    finally:
        connection.disconnect()
        print(f"[*] Disconnected from {device.get('name')}.")


# --------------------------------------------------------------------------
# UPDATE operations
# --------------------------------------------------------------------------

def update_interface_ip(device, interface, ip_address):
    """Change an interface's IP address."""
    commands = [
        f"interface {interface}",
        f"ip address {ip_address}",
    ]
    apply_config(device, commands,
                 verify_command=f"show ip interface brief | include {interface}")


def update_interface_description(device, interface, description):
    """Change an interface's description."""
    commands = [
        f"interface {interface}",
        f"description {description}",
    ]
    apply_config(device, commands,
                 verify_command=f"show running-config interface {interface}")


def update_interface_status(device, interface, enable=True):
    """Enable (no shutdown) or disable (shutdown) an interface."""
    state = "no shutdown" if enable else "shutdown"
    commands = [f"interface {interface}", state]
    apply_config(device, commands,
                 verify_command=f"show ip interface brief | include {interface}")


# --------------------------------------------------------------------------
# DELETE operations
# --------------------------------------------------------------------------

def delete_loopback(device, number):
    """Remove a loopback interface."""
    apply_config(device, [f"no interface Loopback{number}"],
                 verify_command=f"show ip interface brief | include Loopback{number}")


def delete_vlan(device, vlan_id):
    """Remove a VLAN."""
    apply_config(device, [f"no vlan {vlan_id}"],
                 verify_command="show vlan brief")


def delete_static_route(device, network, next_hop):
    """Remove a static route."""
    apply_config(device, [f"no ip route {network} {next_hop}"],
                 verify_command=f"show ip route static | include {network.split()[0]}")


def delete_user(device, username):
    """Remove a local (non-default) user account."""
    apply_config(device, [f"no username {username}"],
                 verify_command=f"show running-config | include username {username}")
