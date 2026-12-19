# 2026-12-16 14:56:51 by RouterOS 7.25.3
# system id = 6W6SohpJsNA
#
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no name=ether2
/ip address
add address=192.168.56.3/24 interface=ether2 network=192.168.56.0
/system identity
set name=R2
/ip dhcp-client
# Interface not active
add interface=*2 name=client1