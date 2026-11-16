import math
def decision(episode,quantity,mark,age,entry,exit):
 if episode is None or episode['buy']<=0 or not math.isfinite(mark) or mark<=0:return False,False,None
 ret=(episode['sell']+quantity*mark)/episode['buy']-1
 return bool(entry and quantity>=1 and ret<0),bool(exit and quantity>0 and age>=20 and ret<=-.1+1e-12),ret
