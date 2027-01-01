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
AIRCRAFT = {
    'ClosedAA.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Closed-Duct_PRIME_model_meshAA.zip',
        '73dff96001ae086c022a840e248af230e86603e6'),
    'ClosedAB.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Closed-Duct_PRIME_model_meshAB.zip',
        '4fc1aced08e010530dccc5fb5aae54f35577f2e1'),
    'IVA.pdf': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/Problem Set IVA-PEC Closed-Duct PRIME Aircrafts/IVA-ProblemDescription.pdf',
        'ebacf684ca4a95e8a805e22bd96dca6b608acbcf'),
    'IVA.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/Problem Set IVA-PEC Closed-Duct PRIME Aircrafts/IVA-Reference Data.zip',
        '32bd938b46aca9d0a35b4a0d04a0a5de3ad09324'),
    'IVAmesh.pdf': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/Problem Set IVA-PEC Closed-Duct PRIME Aircrafts/IVA-Model_mesh_file_descriptor.pdf',
        'c3f71e621937ef50a9e0f70779a5e56d29360211'),
    'IVB.pdf': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/Problem Set IVB-Resin Closed-Duct PRIME Aircrafts/IVB-ProblemDescription.pdf',
        'bcd2bc85213691dfa6c70445fb974f5b735cc575'),
    'IVB.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/Problem Set IVB-Resin Closed-Duct PRIME Aircrafts/IVB-Reference Data.zip',
        '16278b86269835c64b30d294ed8e8547c0a947f4'),
    'IVBmesh.pdf': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/Problem Set IVB-Resin Closed-Duct PRIME Aircrafts/IVB-Model_mesh_file_descriptor.pdf',
        '3093d527250d8b9dbebe987440de4cb01e607c01'),
    'IVC.pdf': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/Problem Set IVC-PEC Open-Duct PRIME Aircrafts/IVC-ProblemDescription.pdf',
        'ed4249b1a67027e478fd11c957a3e119c2f46f5b'),
    'IVC.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/Problem Set IVC-PEC Open-Duct PRIME Aircrafts/IVC-Reference Data.zip',
        '7f604ed700baf447419932dc2bb920c6cf925b59'),
    'IVCmesh.pdf': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/Problem Set IVC-PEC Open-Duct PRIME Aircrafts/IVC-Model_mesh_file_descriptor.pdf',
        'df76a382c6c8d4e1e512e3002f9341e1cc2130df'),
    'OpenAA.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Open-Duct_PRIME_model_meshAA.zip',
        'fcedd185f6623d60b2c00c1b55216e5d0846beb5'),
    'OpenAB.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Open-Duct_PRIME_model_meshAB.zip',
        '312f1980a11b2fa943d685ea730b5c9690f6746c'),
    'ClosedBB.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Closed-Duct_PRIME_model_meshBB.zip',
        '144f7e8b72e14f0adbdba4412830bf9f11555e43'),
    'ClosedBC.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Closed-Duct_PRIME_model_meshBC.zip',
        'fbb27872831848cc8b76e119c6366419281f826d'),
    'ClosedCC.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Closed-Duct_PRIME_model_meshCC.zip',
        '6de061c20c412ae9f8072dcc157d87bd59e416ea'),
    'OpenBB.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Open-Duct_PRIME_model_meshBB.zip',
        '187df1d94d3f6b78bf31b3d5bc3ebe8fc386979e'),
    'OpenBC.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Open-Duct_PRIME_model_meshBC.zip',
        '0960d98a2b0659114422629316d18e1a7edc0d92'),
    'OpenCC.zip': (
        'Austin-RCS-Benchmarks/Problem IV-PRIME Aircrafts/INP_Meshes/Open-Duct_PRIME_model_meshCC.zip',
        '5ddced68e57d327e69ecd1960ad485a725cd88f3'),
}
FILES.update(AIRCRAFT)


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
    parser.add_argument('--aircraft',action='store_true',help='Get the separate PRIME controls and meshes')
    parser.add_argument('cases',nargs='*',help="Only these problem sets, e.g., IIA IIIA")
    args = parser.parse_args()
    for name in args.cases:
        if name+'.zip' not in FILES:
            parser.error('Unknown problem set '+name)
    for name in FILES:
        if name!='LICENSE.txt' and not args.cases and args.aircraft!=(name in AIRCRAFT):
            continue
        if name=='LICENSE.txt' or ((not args.cases or Path(name).stem in args.cases)
                                    and (args.descriptions or name.endswith('.zip'))):
            print(fetch(name,offline=args.offline))
