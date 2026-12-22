from harness import audit
for rep in (1,2):
    for k in ['ecc','pecnear','xfer_loss']:
        audit('seed'+str(rep),k,rep)
