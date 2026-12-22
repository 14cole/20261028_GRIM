from campaign import audit
for k in ['extreme','stack','finP3','xfer_mag','loose']:
    audit('multithread',k,['new'],threads=4,kit='extra' if k.startswith('xfer') else 'base')
