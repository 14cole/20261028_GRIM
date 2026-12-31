"""Verify or fetch optional UT Austin RCS benchmark data. No network at solve time."""
import argparse
import hashlib
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

REV = "300010c59ce905326220843cfb39a1326a0dfdd1"
URL = "https://raw.githubusercontent.com/UTAustinCEMGroup/AustinCEMBenchmarks/"
ROOT = Path("scratch/austin")
# Git blob ids at REV, not hashes of decoded or unzipped text.
FILES = {
    'LICENSE.txt': (
        'Austin-RCS-Benchmarks/LICENSE.txt',
        'ed058273bca85749fb5fb94237535a95c202c455'),
    'IIA.pdf': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIA-Zero-thickness PEC Plates/IIA-ProblemDescription.pdf',
        '1fd55c4955153230f98b4ab8fdfd7d39a5f8a5ae'),
    'IIA.zip': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIA-Zero-thickness PEC Plates/IIA-Reference Data.zip',
        '7d21d1358296dacd6be67eb4c6b73d90a9e53681'),
    'IIB.pdf': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIB-Thin PEC Plates/IIB-ProblemDescription .pdf',
        'e29ecd19884a8886a2f19c3e5bf070fe0ba78040'),
    'IIB.zip': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIB-Thin PEC Plates/IIB-Reference Data.zip',
        '085289e96451c38c0b8cca96ebe705715754ccbf'),
    'IIC.pdf': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIC-Thin Dielectric Plates/IIC-ProblemDescription.pdf',
        '7f8799bfb909520ef63f6148161915d7caf4d185'),
    'IIC.zip': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIC-Thin Dielectric Plates/IIC-Reference Data.zip',
        'b07bf422ff64c72f16ec46305cc436743522574c'),
    'IID.pdf': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IID-Thin MagRAM Plates/IID-ProblemDescription.pdf',
        'c32785ca9172d21e0793b5c24f2421ff0315bcd0'),
    'IID.zip': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IID-Thin MagRAM Plates/IID-Reference Data.zip',
        '314dfc735533e608fca8158988ca39ecb3e2c8a8'),
    'IIE.pdf': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIE-Thin MagRAM-Coated PEC Plates/IIE-ProblemDescription.pdf',
        'c6956e374755253103782a07a209d6ce9d47e495'),
    'IIE.zip': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIE-Thin MagRAM-Coated PEC Plates/IIE-Reference Data.zip',
        '85257660cba4cf8927a97792822c1056e90dfefc'),
    'IIF.pdf': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIF-Thin MagRAM-Coated Dielectric Plates/IIF-ProblemDescription.pdf',
        '4a596ece3b3c2051b0d440e1713805b44b5da9c4'),
    'IIF.zip': (
        'Austin-RCS-Benchmarks/Problem II-Plates/Problem Set IIF-Thin MagRAM-Coated Dielectric Plates/IIF-Reference Data.zip',
        '43043bec4cd4254a4ba3a22b72d88124a607e264'),
    'IIIA.pdf': (
        'Austin-RCS-Benchmarks/Problem III-Almonds/Problem Set IIIA-PEC Almonds/IIIA-ProblemDescription.pdf',
        '42e4904e520504b64e08bb233dbc3ee043e000d1'),
    'IIIA.zip': (
        'Austin-RCS-Benchmarks/Problem III-Almonds/Problem Set IIIA-PEC Almonds/IIIA-Reference Data.zip',
        '4c39d5e91ac0075aea303a05fb1c7e14efaa1654'),
    'IIIB.pdf': (
        'Austin-RCS-Benchmarks/Problem III-Almonds/Problem Set IIIB-Solid Resin Almonds/IIIB-ProblemDescription.pdf',
        '9042ba132403adc47c9677f2e3b9411030f1234e'),
    'IIIB.zip': (
        'Austin-RCS-Benchmarks/Problem III-Almonds/Problem Set IIIB-Solid Resin Almonds/IIIB-Reference Data.zip',
        '5827104417c1c290457a91e72bc019fd83e36a5f'),
    'IIIC.pdf': (
        'Austin-RCS-Benchmarks/Problem III-Almonds/Problem Set IIIC-Closed Tail-Coated Almonds/IIIC-ProblemDescription.pdf',
        'b56cf70a2b826b22241e1228f61aec189d1224b8'),
    'IIIC.zip': (
        'Austin-RCS-Benchmarks/Problem III-Almonds/Problem Set IIIC-Closed Tail-Coated Almonds/IIIC-Reference Data.zip',
        '94ddad5418e1fc4b8b8d3938bcff7de6352caaf9'),
    'IIID.pdf': (
        'Austin-RCS-Benchmarks/Problem III-Almonds/Problem Set IIID-Open Tail-Coated Almonds/IIID-ProblemDescription.pdf',
        '4cd26bd087934f508a92e55d3b16f8962c6b149a'),
    'IIID.zip': (
        'Austin-RCS-Benchmarks/Problem III-Almonds/Problem Set IIID-Open Tail-Coated Almonds/IIID-Reference Data.zip',
        '05a1e4584359bb09b18cf9309d298c1dcf152f57'),
}


def fetch(name, *, offline=False):
    path, sha = FILES[name]
    dest = ROOT/name
    present = dest.is_file()
    if present:
        blob = dest.read_bytes()
    elif offline:
        raise FileNotFoundError(f"Get the UT Austin reference with python -m checks.austin_download ({name})")
    else:
        with urlopen(URL+REV+'/'+quote(path), timeout=120) as response:
            blob = response.read()
    check = hashlib.sha1(f"blob {len(blob)}\0".encode()+blob).hexdigest()
    if check!=sha:
        raise ValueError(f"Unexpected data for {name}. Check against the pinned Austin suite revision")
    if not present:
        ROOT.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as out:
            out.write(blob)
    return dest


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline',action='store_true')
    parser.add_argument('--descriptions',action='store_true',help="Include original problem PDFs")
    parser.add_argument('cases',nargs='*',help="Only these problem sets, e.g., IIA IIIA")
    args = parser.parse_args()
    for name in args.cases:
        if name+'.zip' not in FILES:
            parser.error('Unknown problem set '+name)
    for name in FILES:
        if name=='LICENSE.txt' or ((not args.cases or Path(name).stem in args.cases)
                                    and (args.descriptions or name.endswith('.zip'))):
            print(fetch(name,offline=args.offline))
