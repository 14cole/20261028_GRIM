"""Standalone test prototype for the pinned FREDDY window. No installed files changed.
Run as venv/bin/python proto/optverify.py ui (or keep). The temporary module is
used only by this interpreter. See the separate unmodified window replays.
"""
import sys,importlib.util,tempfile
from pathlib import Path
sys.path.insert(0,'src/tools/FREDDY')
from ibc import compute as c, robust_ui
print(c.__file__,flush=True)
assert Path(c.__file__).resolve()==Path('src/tools/FREDDY/ibc/compute.py').resolve()
def changed(text,anchor,replacement):
    assert text.count(anchor)==1
    return text.replace(anchor,replacement)
def build(text):
    text=changed(text,'    def showEvent(self, event):', '''    def signature(self):
        return (self.host._inverse_result_identity,
                self.host.inverse_result_metadata.get('score_mode'),
                tuple((tuple(x.thickness_in),tuple(x.sheet_resistance_ohm))
                      for x in self.host.inverse_candidates))

    def showEvent(self, event):
        if self.result and self.signature()!=self.verified_list:
            self.select_button.setEnabled(False)
            self.export_button.setEnabled(False)
            self.result=None
            self.table.setRowCount(0)
            self.details.clear()''')
    text=changed(text,'            all_candidates = copy.deepcopy', '''            captured=self.signature()
            all_candidates = copy.deepcopy''')
    text=changed(text,'            self.result = result', '''            self.verified_list=captured
            self.result = result''')
    text=changed(text,'''            self.table.sortItems(1, Qt.DescendingOrder)
            self.table.selectRow(0)''','''            from .ui_options import INVERSE_SCORE_ROBUST, INVERSE_SCORE_WHOLE_BAND, INVERSE_SCORE_YIELD
            objective=captured[1]
            def priority(i):
                item=result['candidates'][i]
                if objective==INVERSE_SCORE_YIELD:
                    return -item['yield_estimate']['mean_pass_pct'],indices[i]
                if objective in (INVERSE_SCORE_ROBUST, INVERSE_SCORE_WHOLE_BAND):
                    return -item['worst_margin_db'],indices[i]
                return 0,indices[i]
            column=3 if objective==INVERSE_SCORE_YIELD else 1 if objective in (INVERSE_SCORE_ROBUST,INVERSE_SCORE_WHOLE_BAND) else 0
            self.table.sortItems(column, Qt.DescendingOrder if column else Qt.AscendingOrder)
            # Determine identity at full precision, independent of the displayed rounding.
            winner=min(range(len(indices)),key=priority)
            self.table.selectRow(next(i for i in range(len(indices)) if self.table.item(i,0).data(Qt.UserRole)==winner))''')
    text=changed(text,'''            self.host.inv_results_list.setCurrentRow(self.result['search_candidate_indices'][index])''','''            from .robust_design import candidate_configs
            if self.signature()!=self.verified_list:
                self.select_button.setEnabled(False)
                return
            k=self.result['search_candidate_indices'][index]
            if not 0<=k<len(self.host.inverse_candidates):return
            layers=candidate_configs(self.host.layers,self.host.inverse_candidates[k])
            design=self.result['candidates'][index]['design']
            for current,verified in zip(layers,design,strict=True):
                key='sheet_resistance' if current.is_sheet else 'thickness_in'
                if getattr(current,key)!=verified[key]:return
            self.host.inv_results_list.setCurrentRow(k)
            if self.host._selected_inverse_index()!=k:return''')
    return text
if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('ui','keep')
    with tempfile.TemporaryDirectory(dir='out') as tmp:
        module=Path(tmp)/'robust_ui.py'
        module.write_text(build(Path(robust_ui.__file__).read_text()))
        spec=importlib.util.spec_from_file_location('ibc.optverify_private',module)
        obj=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=obj
        spec.loader.exec_module(obj)
        robust_ui.VerificationDialog=obj.VerificationDialog
        sys.argv=['optyield_'+mode+'.py','tm']
        driver=Path('proto')/sys.argv[0]
        replay=driver.read_text()
        if mode=='ui':
            replay=changed(replay,"apply('default')", "assert dialog.current_result()==0, 'default candidate is not the highest-yield design'\napply('default')")
        ctx={'__name__':'__main__','__file__':str(driver)}
        exec(compile(replay,str(driver),'exec'),ctx)
        dialog=ctx['dialog']
        if mode=='keep':
            assert dialog.table.rowCount()==0 and not dialog.select_button.isEnabled()
        else:
            assert ctx['w'].layers[1].thickness_in==.38
        print('guard passed',mode)
