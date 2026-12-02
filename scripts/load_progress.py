"""Small, nonblocking status snapshots; separate from the expensive reader lock."""
from collections import OrderedDict
from threading import Lock

class RegistryProgress:
 def __init__(self):self.lock=Lock();self.states=OrderedDict()
 def update(self,key,percent,label):
  with self.lock:
   self.states[key]={'percent':max(0,min(100,int(percent))),'phase':label}
   self.states.move_to_end(key)
   while len(self.states)>16:self.states.popitem(last=False)
 def snapshot(self,key,cached=False):
  if cached:return {'percent':100,'phase':'Registraties geladen'}
  with self.lock:value=dict(self.states.get(key,{'percent':0,'phase':'Wachten op het laden van de registraties'}))
  # A completed graph may since have been evicted from the bounded cache.
  return value if value['percent']<100 else {'percent':0,'phase':'Registraties opnieuw voorbereiden'}
