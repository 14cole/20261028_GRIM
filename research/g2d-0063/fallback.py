"""Use real tile assembly after injected fit refusal. Dense reference is in an independent process."""
from campaign import audit
import os
if __name__=='__main__':
    for k in ('insert','shield','stack','extreme'):
        audit('fallback',k,['new'],kit='q/force')
