from win import *
tab = W.main_tabs; tab.setCurrentIndex([tab.tabText(k) for k in range(tab.count())].index('PPT')); p.pump(); wait(); ppt = W.ppt_workspace
edits = [e for e in ppt.findChildren(QtWidgets.QLineEdit) if e.text().endswith('.pptx') and 'Template' in e.text()]; print('template field', [e.text()[-40:] for e in edits]); edits[0].setText(''); p.pump()
button = [b for b in ppt.findChildren(QtWidgets.QPushButton) if 'Check PowerPoint' in b.text()][0]; print('button', button.text(), button.isEnabled()); button.click()
import time; end = time.monotonic() + 20
while time.monotonic() < end and 'Checking' in ppt.status_label.text(): p.pump(); time.sleep(.05)
p.pump(); print('status:', ppt.status_label.text()[:300]); done()
