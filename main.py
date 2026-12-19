"""
Automated Network CRUD - Main Program / User Interface

Displays the main menu, lets the user pick a device from devices.yaml,
and calls the matching CRUD functions in crud_operations.py.
"""

import crud_operations as crud
from getpass import getpass


def show_banner():
    print("=" * 50)
    print("   AUTOMATED NETWORK CRUD - MikroTik (Netmiko)")
    print("=" * 50)


def list_devices(devices):
    """Print the device inventory and return the number of devices found."""
    if not devices:
        print("\n[!] devices.yaml is empty or missing device entries.")
        print("    Fill in your EVE-NG device details first (see devices.yaml).")
        return 0

    print("\nAvailable devices:")
    print("-" * 30)
    for index, device in enumerate(devices, start=1):
        print(f"  {index}. {device.get('name', 'unnamed')}"
              f" ({device.get('host', 'no IP')})")
    print("-" * 30)
    return len(devices)


def select_device(devices):
    """Ask the user to choose a device. Returns the device dict or None."""
    count = list_devices(devices)
    if count == 0:
        return None

    choice = input("Select a device by number (or press Enter to go back): ").strip()
    if choice == "":
        return None

    if not choice.isdigit() or not (1 <= int(choice) <= count):
        print("[!] Invalid selection. Please enter a number from the list.")
        return None

    return devices[int(choice) - 1]


def menu_create(device):
    """Create menu: loopbacks, VLANs, static routes, local users."""
    print("\n--- CREATE ---")
    print(" 1. Add a loopback interface")
    print(" 2. Add a VLAN")
    print(" 3. Add a static route")
    print(" 4. Add a local user")
    print(" 0. Back to main menu")

    choice = input("Select an option: ").strip()
    if choice == "1":
        number = input("Loopback number (e.g. 5): ").strip()
        ip = input("Loopback IP and prefix (e.g. 5.5.5.5/32): ").strip()
        crud.create_loopback(device, number, ip)
    elif choice == "2":
        vlan_id = input("VLAN ID (1-4094): ").strip()
        name = input("VLAN name (optional): ").strip()
        crud.create_vlan(device, vlan_id, name)
    elif choice == "3":
        network = input("Destination network (e.g. 192.168.50.0/24): ").strip()
        next_hop = input("Next hop or exit interface (e.g. 10.0.0.2): ").strip()
        crud.create_static_route(device, network, next_hop)
    elif choice == "4":
        username = input("Username: ").strip()
        password = getpass("Password: ").strip()
        privilege = input("Privilege level (0-15, default 15): ").strip() or "15"
        crud.create_user(device, username, password, privilege)
    elif choice == "0":
        return
    else:
        print("[!] Invalid selection.")


def menu_read(device):
    """Read menu: interface status, routing table, VLANs, config backup."""
    print("\n--- READ ---")
    print(" 1. Show interface status")
    print(" 2. Show routing table")
    print(" 3. Show VLAN information")
    print(" 4. Back up the running configuration")
    print(" 0. Back to main menu")

    choice = input("Select an option: ").strip()
    if choice == "1":
        crud.read_interfaces(device)
    elif choice == "2":
        crud.read_routes(device)
    elif choice == "3":
        crud.read_vlans(device)
    elif choice == "4":
        crud.backup_config(device)
    elif choice == "0":
        return
    else:
        print("[!] Invalid selection.")


def menu_update(device):
    """Update menu: interface IP, description, and admin status."""
    print("\n--- UPDATE ---")
    print(" 1. Change an interface IP address")
    print(" 2. Change an interface description")
    print(" 3. Enable / disable an interface")
    print(" 0. Back to main menu")

    choice = input("Select an option: ").strip()
    if choice == "1":
        interface = input("Interface (e.g. ether1): ").strip()
        ip = input("New IP and prefix (e.g. 192.168.56.10/24): ").strip()
        crud.update_interface_ip(device, interface, ip)
    elif choice == "2":
        interface = input("Interface (e.g. ether1): ").strip()
        description = input("New description: ").strip()
        crud.update_interface_description(device, interface, description)
    elif choice == "3":
        interface = input("Interface (e.g. ether1): ").strip()
        state = input("Enable or disable? (e/d): ").strip().lower()
        crud.update_interface_status(device, interface, enable=(state == "e"))
    elif choice == "0":
        return
    else:
        print("[!] Invalid selection.")


def menu_delete(device):
    """Delete menu: loopbacks, VLANs, static routes, non-default users."""
    print("\n--- DELETE ---")
    print(" 1. Remove a loopback interface")
    print(" 2. Remove a VLAN")
    print(" 3. Remove a static route")
    print(" 4. Remove a local user")
    print(" 0. Back to main menu")

    choice = input("Select an option: ").strip()
    if choice == "1":
        number = input("Loopback number to remove (e.g. 5): ").strip()
        crud.delete_loopback(device, number)
    elif choice == "2":
        vlan_id = input("VLAN ID to remove: ").strip()
        crud.delete_vlan(device, vlan_id)
    elif choice == "3":
        network = input("Destination network (e.g. 192.168.50.0/24): ").strip()
        next_hop = input("Next hop or exit interface: ").strip()
        crud.delete_static_route(device, network, next_hop)
    elif choice == "4":
        username = input("Username to remove: ").strip()
        crud.delete_user(device, username)
    elif choice == "0":
        return
    else:
        print("[!] Invalid selection.")


def main():
    devices = crud.load_devices()

    while True:
        show_banner()
        print("\nMain menu:")
        print(" 1. Create (add loopback / VLAN / route / user)")
        print(" 2. Read  (show interfaces / routes / VLANs, backup config)")
        print(" 3. Update (change IP / description / interface status)")
        print(" 4. Delete (remove loopback / VLAN / route / user)")
        print(" 5. Exit")

        choice = input("Select an option: ").strip()

        if choice == "5":
            print("Goodbye.")
            break

        if choice not in ("1", "2", "3", "4"):
            print("[!] Invalid selection. Please choose 1-5.")
            continue

        device = select_device(devices)
        if device is None:
            continue

        if choice == "1":
            menu_create(device)
        elif choice == "2":
            menu_read(device)
        elif choice == "3":
            menu_update(device)
        elif choice == "4":
            menu_delete(device)

        input("\nPress Enter to return to the main menu...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted. Goodbye.")
