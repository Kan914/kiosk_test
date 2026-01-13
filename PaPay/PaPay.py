
import os
import keyboard
import json

class PaPay:
	def __init__(self):
		self.savefile = 'credit.json'

		self.IN = [0,0,0,0,0]
		self.CUR = [0,0,0,0,0]
		self.prev = [0,0,0,0,0]
		self.value = [10,50,100,500,1000]
		self.in_key = ['1','2','3','4','5']
		self.add_cur_key = ['q','w','e','r','t']
		self.del_cur_key = ['a','s','d','f','g']

		self.press = {}
		for i in range(5):
			self.press[ self.in_key[i] ] = False
			self.press[ self.add_cur_key[i] ] = False
			self.press[ self.del_cur_key[i] ] = False

		self.PaymentAmount = 0
		self.Trade = False
		self.bPrintAmount = False
		
	def printAmount(self):
		if self.bPrintAmount:
			for i in range(5):
				if self.CUR[i] != self.prev[i]:
					print('%d円: %d' % (self.value[i], self.CUR[i]))
					self.prev[i] = self.CUR[i]

	def keyChk(self,key):
		ret = keyboard.is_pressed( key )
		#print( key + ':' +  str(ret) )
		prev = self.press[key]
		if ret != prev:
			self.press[key] = ret
			if ret:
				return True
		return False

	def idle(self):
		update = False

		for i in range(5):
			if self.keyChk( self.in_key[i] ):
				self.IN[i] += 1
				self.CUR[i] += 1
				update = True

		for i in range(5):
			if self.keyChk( self.add_cur_key[i] ):
				self.CUR[i] += 1
				update = True

		for i in range(5):
			if self.keyChk( self.del_cur_key[i] ):
				if self.CUR[i] > 0:
					self.CUR[i] -= 1
					update = True

		if update:
			self.printAmount()

	def getRemainAmount_(self):
		return self.IN[4] * 1000 + self.IN[3] * 500 + self.IN[2] * 100 + self.IN[1] * 50 + self.IN[0] * 10

	def clearRemainAmount_(self):
		self.IN = [0,0,0,0,0]

	def start(self):
		if os.path.exists( self.savefile ):
			file = open(self.savefile, mode="r", encoding='utf8')
			data = json.load(file)
			file.close()

			self.CUR[0] = data['C10']
			self.CUR[1] = data['C50']
			self.CUR[2] = data['C100']
			self.CUR[3] = data['C500']
			self.CUR[4] = data['B1000']
			self.printAmount()

		return 1

	def end(self):
		data = {}
		data['C10'] = self.CUR[0]
		data['C50'] = self.CUR[1]
		data['C100'] = self.CUR[2]
		data['C500'] = self.CUR[3]
		data['B1000'] = self.CUR[4]

		file = open(self.savefile, mode="w")
		json.dump(data, file)
		file.close()

		return 1

	def getInt(self,name):
		ret = 0
		if name == 'RemainAmount':
			if self.Trade:
				self.idle()
				ret = self.getRemainAmount_()
		elif name == 'ReturnLever':
			if keyboard.is_pressed('escape'):
				ret = 1
		elif name == 'C10':
			ret = self.CUR[0]
		elif name == 'C50':
			ret = self.CUR[1]
		elif name == 'C100':
			ret = self.CUR[2]
		elif name == 'C500':
			ret = self.CUR[3]
		elif name == 'B1000':
			ret = self.CUR[4]
		elif name == 'INC10':
			ret = self.IN[0]
		elif name == 'INC50':
			ret = self.IN[1]
		elif name == 'INC100':
			ret = self.IN[2]
		elif name == 'INC500':
			ret = self.IN[3]
		elif name == 'INB1000':
			ret = self.IN[4]
		#print( 'getInt(%s)=%d' % (name, ret) )
		return ret

	def payOut_(self,payout):
		#1枚だけ 返却可能
		if payout >= 1000 and self.IN[4] != 0:
			payout -= 1000
			self.CUR[4] -= 1
			self.printAmount()

		while( payout > 0 ):
			if payout >= 500 and self.CUR[3] != 0:
				payout -= 500
				self.CUR[3] -= 1
			elif payout >= 100 and self.CUR[2] != 0:
				payout -= 100
				self.CUR[2] -= 1
			elif payout >= 50 and self.CUR[1] != 0:
				payout -= 50
				self.CUR[1] -= 1
			elif payout >= 10 and self.CUR[0] != 0:
				payout -= 10
				self.CUR[0] -= 1
			self.printAmount()

		self.clearRemainAmount_()
		self.Trade = False
		return 1

	def exec(self,name):
		ret = 0
		if name == 'TradeStart':
			self.clearRemainAmount_()
			self.Trade = True
			ret = 1

		elif name == 'PayBack':
			if self.Trade:
				RemainAmount = self.getRemainAmount_()
				ret = self.payOut_( RemainAmount )

		elif name == 'Pay':
			if self.Trade:
				RemainAmount = self.getRemainAmount_()
				if RemainAmount >= self.PaymentAmount:
					ret = self.payOut_( RemainAmount - self.PaymentAmount )

		return ret

data = PaPay()

def start():
	global data
	return data.start()

def end():
	global data
	return data.end()

def getInt(name):
	global data
	return data.getInt(name)

def setInt(name,value):
	global data
	if name == 'PaymentAmount':
		data.PaymentAmount = value
	return 1

def getString(name):
	return ""

def setString(name,value):
	return 1

def exec(name):
	global data
	return data.exec(name)

