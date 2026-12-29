import csv, math, os
from pathlib import Path
ROOT = Path(__file__).resolve().parent
out = ROOT / os.environ.get('REVIEW_OUT','out')
out.mkdir(exist_ok=True)
header = ('grim_csv_schema azimuth azimuth_unit elevation elevation_unit frequency frequency_unit '
          'polarization rcs_linear_quantity rcs_log_unit angular_coordinate_system '
          'great_circle_coordinate_convention angular_roll_deg angular_tilt_deg polarization_basis '
          'time_convention phase_reference phase_wrap magnitude_power_linear phase_deg').split()

def make(name='base',az=(0,10,70,180,350,360),p=(1,0,4,9,100,10000),
         fs=(1,),els=(0,),pols=('VV',),unit='dBsm',turned=False,wrap='0_360',phase=True):
    path=out/(name+'.csv')
    path.parent.mkdir(exist_ok=True)
    q={'dBsm':'sigma_3d','dBke':'sigma_2d','dB':'power_ratio'}[unit]
    with path.open('w',newline='') as stream:
        w=csv.writer(stream)
        w.writerow(header)
        for pol in pols:
            for el in els:
                for f in fs:
                    for i,a in enumerate(az):
                        if p[i] is None: continue
                        power=p[i]*f**2*(10 if pol=='HH' else 1)*(100 if el==5 else 1)
                        ang=(10*i-10)%360
                        if wrap=='-180_180' and ang>=180: ang-=360
                        w.writerow(['grim.flat-rcs.v1',math.radians(a) if turned else a,'rad' if turned else 'deg',
                                    el,'deg',f*1000 if turned else f,'MHz' if turned else 'GHz',pol,q,unit,
                                    'conic','',0,0,'linear','exp(+jwt)','origin',wrap,power,ang if phase else ''])
    return path

def base():
    return make(fs=range(1,8),els=(0,5),pols=('VV','HH'))
