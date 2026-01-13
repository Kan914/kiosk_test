
import socket
import json
import datetime
import time

Enable_Socket = True
tag = None
so = None
ip = None
port = 0
RecvTimeout = 1

def start(name):
	global so
	global ip
	global port
	global tag

	file = open('../system.json', 'r',encoding="utf-8")
	root = json.load(file)
	file.close()

	tag = root.get(name, name)

	so = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	so.setblocking(False)

	data = root['log']
	ip = data['ip']
	port = data['port']

def init():
	global so
	global ip
	global port
	global tag

	file = open('node.json', 'r',encoding="utf-8")
	root = json.load(file)
	file.close()

	tag = root['name']

	so = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
	so.setblocking(False)

	file = open('../network.json', 'r',encoding="utf-8")
	root = json.load(file)
	file.close()

	data = root['log']
	ip = data['ip']
	port = data['port']

def Print(msg):
	global Enable_Socket
	global so
	global ip
	global port
	global tag
	global RecvTimeout

	if Enable_Socket:
		if so == None:
			init()

		str = ''
		if tag is not None:
			str += tag
			str += ':'
		str += msg

		data = {}
		data['set_msg'] = str
		st = json.dumps( data )

		so.sendto( st.encode('utf-8'), (ip, port) )

		try:
			data, addr = so.recvfrom(4096)

		except BlockingIOError:
			print('socket block')

	else:
		now = datetime.datetime.now().strftime("%H:%M:%S ")
		print(now + msg)
