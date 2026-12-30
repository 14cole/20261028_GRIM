"""Surface mesh files with blocks: Exodus as Cubit exports it, and facet files."""
import base64
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import zlib

import numpy as np
from scipy.io import netcdf_file

from GRIM_Backend.geometry.surface import read_surface_blocks, read_surface_mesh

# A box with sides of 1 in two blocks, "skin" of quads and "top of box" of triangles, as the
# Exodus library (6.02) wrote it in three forms of storage.
CLASSIC = (
    "c-qBNy-ve05N?`;^bZ(V7#PYUv>;ZHD2Pf7{OwlSx?qvmQR33V%$vZ-$iT>3@ESY<cgeXmLBN8<NvE^F`|{oSV(<43ol"
    "0R1@MVk<mn_q%ke4~W30^}i5|YFE6x<uDNs7_rWEgYe*0qQ^2=Jsbw?Ix}HWD$eUF6_isu9nMd<`8j9&scE*hjHvgXlW"
    "vRKZsW6B6N0j{D%Nq{kATLOxG;U-;d*PKn<&eYL1|GfV`#;b|t6G&P*P*M~REe}k`&BNb|x8cURrnoU(YVwt$()Qdyst"
    "dB*+O~T5dt;OL?#Mm3mlfhsw^_9(OV~-%dvke0d^&~5O?`xqW(yiuuo@vT8seU8>KhrBkM29qtEfqZf9((13MIq}9#=K"
    "(hK4JuJlB%R*@mfZo?g#ed_IsbceZoG63Z`ZCO?}usy#n`{>Y!Xk+#3BmV~9Zo56|5|-8p-qUFJh+?*+AnN=iP|9m4DM"
    "F3dUVct4rGO{^IQ=SK&}$J_HWoj{2VORGz~Ch7d7<zJljx2)N&0~8V8cwideeg7QG_FMk1b-v@5V|Fd%j{;gHZ8dHW)U"
    "5K)X5NNN|Hq-YME9slxqvWtaj$dCyiK1lbFTwhW2}7u2Ck*k"
)
LARGE = (
    "c-qBOJ#X7E5Viazf3+F9cyzW5S?n5JYoKnB03O;VJ0aV2Ohh6DiLRaeivEW#{TcZeT{C9Pn6W(hQD&UPUIO$0;>f$l$E"
    "Q0|Uxp{e!rB^UydxiS$x@vNd6~rz&8Sf<6q1|ycQeW}wMfX@oD3okY+Z|p8v-5|a`WXPVp9>(yhIpUOEu-`I$xtfF&=U"
    "P`J`jLX5;WG!;sGRhzUvIZWgbYaR5FR^Tgz{MEM!Mm-B4ldsbHqXE%dbu%A3hg_8CRZ*cqjFXdl}w`ZXWw5b}4m5`b(R"
    "WfC%xZ%*^;XCUy5ptVwax^|f!AeA=&D4{b!d~jRi|LR?L;k663LNM~>f|y#TIdkG#ca(}ja(BwZe;yg&J}<jIILBnleR"
    "ySUOwI&=6r{>@@8Fb)7;?WM8#bP+p_22o{+ZE+3?wZ`o8K!naZv5v#ML#2EZQW*z3L6d5*o=i~WOdAgL*|)^I<pQEUkO"
    "J=K)B^Bt)D3wx%h>oIXol$3m;yU5kiA6u(By#=PPW2c|~`RUiusGryE8~A=Xd_7>B;M&Dkx%hGR(dlCwe0R>B^zbG!`~"
    "2|KZ`;27Tl2hz-}dR1kUI&qiaTo78LL&{Kbw7zCG^OHui{P>k@FENId8~!{s$GrD!}=eldt^)9QmwG"
)
HDF5 = (
    "c-rk;32;-#8QztiEXkH_d|{03B69@__%@i+HnxOqjC{y}!nje5EkKPdxz;n-9FvAHg*FL=G$D<dOgp574v>VDA#^wzno"
    "Js68XB5u31!-n(6k*OlpZNzN=n~e&w4BQkS&>b@^(C|_I$hF|Lwo~|8F1PtgNucMvsry7z}`gdo-BsB%Mq1V_yH$cWWy"
    "v8Z@!#8qGwUrA?(}-$^F%)hH5A){!_`10af1GJt^U8-a#C=xG|CU=Mx+f&oHQ`al&@`zaJO1GM&bc3jl;TVo6ufglXEp"
    "{Wc2-SD4pnkNA{jP|;>-aAZa0wBb+&_D>YXeo=e$%q&USrh1d%^=kPQXfI>F=e#ThD2NsGCFRfEg6-xGEw<pnt@wNvoN"
    "5l<uzq?J4mAPLoBGMT4u4?t7>fydwE%n1&qOhJ)$KKSjT{vfof|(95A7795$!e(z>Rw!qw(#1!D|A9=S{`6OYBqKRtW9"
    "w!CsFc>r4!OJ%<LQ8yF)3uWO)yPY0~Pwa4c)~=xauk3lN2z6#!B~_Hhr6bd`l`XU2*_G1SHLi2{%+g=8+2a(;E3D>LSD"
    "Vx0b9p`H)t#c*;}v_0);D*!npeA>*=8CF3P8=v_p$;7SWgF5KV$(`zz7S_s~d&@VNd~HSXsSwabsnLG!&^)yp+>AZ3@*"
    "gseq}QBi%U%taiHv?ADVED2?R5s7F{0!K<kI*WNw(ljr6{TztiOK=>fT6DU4`(=MTlZ%m}u-*o*j#HR@=zF9qv=~#R^R"
    "3V0lFNGK1sVz1y7T*=R7r_r9NXI?yI(}w4xU=Zl84;J9xe!=3R-d)nrO|>~x>T5E(FE)fb)ZX{Ii)SArp%uNl(A{|jxH"
    "rJr8ZYkn{)Htxtm+@_Jr%!hRQl%z|Zj8-k2yqqyu5d03rA;WgPtGCbuMAPm^Nze3rM<cgchWW<YaJzyixRvS+ZTTr*5N"
    "g=-m6tyoekhOd=e_0VksCz}NX%2)~KG`Yk`(PHNf7N5#{Vb|iu8mlzAucP!rBAFG&%rW2?YH9@lHFX#KVHVhgGU#5qy`"
    "{5IT1wKdIRpU5(#)k`9?GDbcGeZ+CQt%M2FiDAwmwR9h$J$Ee*M-rw}G*Eq0n>LKjwT3oCf5vXzxmYJ@aa6&fltm8X_0"
    "4{EZ4hDCDMKhC)0F0w{#9;EIAt3I@FR&Y3q<0o><6w$|cd9c|Hmrv<+(CiVAm8>=pS8*8MGiXm;$<aj;#pU?ORhI9Qe<"
    "oBHcF^nN+h9&vb{^T$eMhS-I+|V$jo9CgWAMXz&qLvXbBq9P(Oo{l^XazAuB9g<>(e?Uqff%xLjv*ur1#qi~)c-MuVbo"
    "~BusAdfiRo%i>uL|gke;4^e#o{)M&xXb$f7tWG!zj+Pw(lRA84=fC;!2&<-&sCYdI?1*4mV`VOVQ;b;Sj4u8sTmFUJOn"
    "zAuAh3bk~YK?C|QOi~ALkZ6<!iCKytDq=Y|Upl%IANh2q8<*q2GHeahz4Wyda7_A{0d{RJ&Hxv1?yX}x&0x0F+eC1oXY"
    "&KVDD{^K_Vpad0aGEWdo=rWE?5jv-8<K>&j&XEs&Hb<uS>v}rQ9^I)s|BR9>M))B^(sNw{dRbQy)JDQt%_jTAQ|kAK@M"
    "ry>@K}cFksj_y65+2)j=+!KdACp9CoybQm$5vHc2k<KaxLyLbug)u3kY9yt3~YyqZ&34h=7AFx;IVLUkZxOf|U2{-#$)"
    "AmoWP*XvD)A>7KJs!h1e)C88xjph>`S<$j2<S2#gc34|2y|=<rgD>QULsuCOH0s~yC#&<%g!g<R(8x2y2zF`p;t6Z5{k"
    "vhW5yzu9U_EZu`Ef1Dlb67vv`&y1d|sZVOD}XBTSP-mL!BvVo5@+WR@hHN?}Pt$FcJCF(q%lvgiC~`^X=0-%mcccHt|F"
    "0(XHvj>YB@%8F7@7y}CLY2{r&Z@`k!YBa0~8lAy!Bhd7{5tNaQAX%bKa<2w2_j)^8U7lvq=~L=)*gHVzr+mrw@Da6!R>"
    "}MvJl@Yglknmoc0?0;tpA8822t!ZA(kn(h!KInAVcu`d=7$~A#ktp@L#gSfrYydEVPlv!j!34IG*M<Ctf&OI{c~%3fIp"
    "IIJg45xnj@nZU$n}$BDh~H6mlOnPO5plKhC0`Ejt2oA3i6@S^n9xW;f|aq9kJv8QMlSTyaJD1;M>yZ09hVK`XaNnXBE#"
    "$qzYLer}+vN*jVyQ~ao97%LIJRUz-OwSa9$HNjb9=u93P#r-q**BZyewEF0!XU8d`RG$^AQoDF?jd2pX4o>4Sm+d3m<x"
    "x1g*Ek(9iL-rh&qm!&UeZFwp~q?y%D5QvoDnjAQ(|mykuhU@0jzuE-xvst$}_wBp|o;*2e`37lrLfN*VC^0+-KTLhAa+"
    "kLn}e&`1A9E<c~1kYl*~lkv(eiLW2W<-1Er9M9)hkvM_NPqL9Xk;`9EtCZsR<5UN{8q}Z$HK;)iYEXk3)Sw16sNwzv<X"
    "H%K^8l#<Z*n68AGsWIk;|dMVzo3_Y~>c>azO8okd@xrEH?X`Vz2K(et`lE1NqLLOj8c$oUUPZ_?;cdd2z>HnuI6Ixr3O"
    "&PHuLY=8#km8_@E|K_7GZ#-G_-HDQ}8a>!&Pr@C>^O`)R5`>*_aj^WbCr83Vp{={G?7G8NGM%j*EofQ6_ksE5pCf~Ex%"
    "Bsckr%~AdGne{%YDmoc3RCKOk|Hu!<S_f<CvVmV<F1+3H$8#sg>#+q7t&tIP|EalrZWADFDTQ8e6}s&XP|*gBPU?`-38"
    "0>lOm46bK{kB{2}*I+iy8<uI2Fm9uFop_If_@+Vx1aGF^W!#~N%zrV$&_`(`CZ&#!#&(O@HDpNyF{qyEA<BA#DNYWxUU"
    "dPVF4!CG0N)CR{B^Yu`Wec$MdFZ6npIhFhU7z_%~zn$CVagGyM5gV1T#_yX(D6syFqBJq7KW97h%R_;A)b*auHitBE=J"
    "AFC^QjwAiO1XO^fB&1LB52A%A9UzTX`ZYVmo3qDRQiKKg_)DP+)%dXgrb)>%49!+ry#2uCy4PtEE9Ui=95UW}qND=B2X"
    "s4sUxNTRu==^owdiZ&tdPu7N_VqM(~89Vo;p3N|wB1BH0Mryz;=Wbq1Y*+ru^q)?W%z;3}9TD%^Qvqj81;{PoMmcPc}m"
    "-8>v#VYBvKyS=>S_-g`Tg0Frr)lx~BZ)rE?Jmc9X9p%`f;sR)V6YW)@r5&`T8Y%SgP}D}Bk!-)xV_DyL_|ls*X0o%8zk"
    "f$KG#O)pe_SwK{V~f<#rCP8JRkLdDhn4<!VDTlyG-Qyk9G>8?Xa2?jV+QAPsqTA!XHoEs5HWBNrDOw(>fOaLx|V<@Dj#"
    "gOlj`r*JOJpXtG`_7)aq&&|%Axvq6h(Zam!yj<x|zFjH0L^rwrprfrtr%zN3h|h(QgkMD;^t+<KlrD=yzbMUilTmkNzb"
    "Lc|!^ROk>9DYD)x7QDlRtWjp2mTfX>XM%<50`P-A`Zjdt+wbvzuIy#!-ISO-tt-MSlxaD0=!E(z*s3N6|7JjZwbuVV9@"
    "hA&TC1vv-YowYN)EGHOtR8q}bM&*=HDcv$}_2e|>bpZb?a?FXBMp`HGSM_|LuT{8)WEBvl=>NpJf^uSl+7tnjHbsU=7N"
    "M7kQ(rKBd5}cz6&d7)25WCxnji{#$?3I?98VR$eP+k1}xk2N&G;(?@>)u_YbW=$!Kd|k24+`wcVjT77xID<ElgDm4LV?"
    "{~jHiAghh!^D74z7gM<^r*?INFDeuP3w@GkP%HApCo<vc9;d+Sui5@|Ix)NfJm){k;El^>d#BF;(Olh<0q_ig^phEa}T"
    "h~MT@FYfnhuMrF%4DuC&mgnQ3Rs9oG)sGuVRUbpAWt!ZNs%HjsV?$Lzm=%2jmqu8uZMz`$_Z~a)z7}3_-|}Q^yT5Oh*o"
    "atq?X0z@{|}Ul8PW"
)

CORNERS = np.array([[x, y, z] for z in (0, 1) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))], float)
QUADS = np.array([[0, 3, 2, 1], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
TOP = np.array([[4, 5, 6], [4, 6, 7]])


def write_exodus(path, nodes, blocks, names=None):
    """An Exodus file with ``blocks`` of (id, element type, nodes of each element from 0)."""
    with netcdf_file(str(path), "w", version=2) as file:
        file.title = "test"
        for name, size in (("len_name", 33), ("num_dim", 3), ("num_nodes", len(nodes)),
                           ("num_el_blk", len(blocks))):
            file.createDimension(name, size)
        for axis, values in zip("xyz", np.transpose(nodes)):
            file.createVariable(f"coord{axis}", "d", ("num_nodes",))[:] = values
        file.createVariable("eb_prop1", "i", ("num_el_blk",))[:] = [block[0] for block in blocks]
        if names is not None:
            table = file.createVariable("eb_names", "c", ("num_el_blk", "len_name"))
            table[:] = np.array([list(name.ljust(33, "\0")) for name in names], "S1")
        for index, (_id, kind, cells) in enumerate(blocks, 1):
            if not len(cells):
                continue            # the library leaves an empty block without a variable
            cells = np.asarray(cells)
            sizes = f"num_el_in_blk{index}", f"num_nod_per_el{index}"
            for name, size in zip(sizes, cells.shape):
                file.createDimension(name, size)
            connect = file.createVariable(f"connect{index}", "i", sizes)
            connect[:] = cells + 1
            connect.elem_type = kind


def volume(triangles):
    """Enclosed, above zero when the normals point out of a closed skin."""
    return np.einsum("ij,ij->", triangles[:, 0], np.cross(triangles[:, 1], triangles[:, 2])) / 6.0


def area(triangles):
    return 0.5 * np.linalg.norm(np.cross(
        triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]), axis=1).sum()


class SurfaceFile(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def stored(self, text, name="box.exo"):
        (self.dir / name).write_bytes(zlib.decompress(base64.b85decode("".join(text))))
        return self.dir / name

    def mesh(self, nodes, blocks, names=None):
        write_exodus(self.dir / "mesh.e", nodes, blocks, names)
        return read_surface_blocks(self.dir / "mesh.e")

    def assert_box(self, found):
        triangles, block, names = found
        self.assertEqual((names, np.bincount(block).tolist()), (("skin", "top of box"), [10, 2]))
        self.assertAlmostEqual(volume(triangles), 1.0)
        self.assertAlmostEqual(area(triangles), 6.0)
        np.testing.assert_array_equal(triangles[block == 1][..., 2], 1.0)


class Exodus(SurfaceFile):
    def test_files_of_the_exodus_library(self):
        for name, text in (("classic", CLASSIC), ("64-bit offset", LARGE)):
            with self.subTest(name):
                self.assert_box(read_surface_blocks(self.stored(text)))

    def test_a_file_in_the_hdf5_form(self):
        path = self.stored(HDF5)
        if importlib.util.find_spec("h5py") is not None:
            self.assert_box(read_surface_blocks(path))
        with mock.patch.dict("sys.modules", h5py=None), self.assertRaisesRegex(
                ValueError, "set exodus netcdf4 off.*-m pip install h5py"):
            read_surface_blocks(path)

    def test_blocks_by_name_or_number(self):
        shells = [(7, "SHELL4", QUADS), (3, "SHELL4", QUADS[:0]), (9, "TRISHELL3", TOP),
                  (12, "BAR2", [[0, 1]]), (13, "SPRING", [[0, 1]])]
        self.assertEqual(self.mesh(CORNERS, shells)[2], ("Block 7", "Block 9"))
        self.assertEqual(self.mesh(CORNERS, shells, ["skin", "", "skin", "", ""])[2], ("skin (7)", "skin (9)"))
        np.testing.assert_array_equal(
            read_surface_mesh(self.dir / "mesh.e"), read_surface_blocks(self.dir / "mesh.e")[0])

    def test_the_skin_of_solids(self):
        """Each kind of solid: its sides face out, and a side between two solids is no skin."""
        low, high = CORNERS[:4], CORNERS[4:]
        two = np.concatenate([low, high, high + [0.0, 0.0, 1.0]])
        roof = np.concatenate([low, high, [[0.5, 0.5, 2.0]]])
        cases = {
            "two hexes": (two, [(1, "HEX8", [range(8)]), (2, "HEX8", [range(4, 12)])], 2.0, 10.0, [10, 10]),
            "hex and pyramid": (roof, [(1, "HEX", [range(8)]), (2, "PYRAMID", [range(4, 9)])],
                                4.0 / 3.0, 5.0 + np.sqrt(5.0), [10, 4]),
            "wedge": (CORNERS, [(1, "WEDGE", [[0, 1, 2, 4, 5, 6]])], 0.5, 3.0 + np.sqrt(2.0), [8]),
            "tetra": (CORNERS, [(1, "TETRA4", [[0, 1, 3, 4]])], 1.0 / 6.0, 1.5 + np.sqrt(0.75), [4]),
        }
        for name, (nodes, blocks, size, skin, counts) in cases.items():
            with self.subTest(name):
                triangles, block, _names = self.mesh(nodes, blocks)
                self.assertAlmostEqual(volume(triangles), size)
                self.assertAlmostEqual(area(triangles), skin)
                self.assertEqual(np.bincount(block).tolist(), counts)
        # A block of shells on a solid names that side; one between two solids is no skin.
        shell = [(5, "SHELL4", [[8, 9, 10, 11]]), (6, "SHELL4", [[4, 5, 6, 7]])]
        triangles, block, names = self.mesh(two, cases["two hexes"][1] + shell)
        self.assertEqual((names, np.bincount(block).tolist()),
                         (("Block 1", "Block 2", "Block 5"), [10, 8, 2]))
        self.assertAlmostEqual(volume(triangles), 2.0)

    def test_each_block_has_a_name_of_its_own(self):
        """Whatever the numbers of the blocks are, and whatever their names look like already."""
        for numbers, given, wanted in (
                ((16, 26, 36), ("fin", "fin", "body"), ("fin (16)", "fin (26)", "body")),
                ((16, 26, 36), ("fin", "fin", "fin (16)"), ("fin (16) (16)", "fin (26)", "fin (16)")),
                ((36, 16, 26), ("fin (16)", "fin", "fin"), ("fin (16)", "fin (16) (16)", "fin (26)")),
                ((5, 7, 5), ("", "Block 5", "fin"), ("Block 5 (5)", "Block 5 (7)", "fin"))):
            with self.subTest(given=given):
                blocks = [(number, "SHELL4", QUADS[2 * k:2 * k + 2]) for k, number in enumerate(numbers)]
                self.assertEqual(self.mesh(CORNERS, blocks, given)[2], wanted)

    def test_triangles_on_the_quads_of_solids(self):
        """A lid of triangles, or tets on a hex: also where the nodes are numbered in another order."""
        halves = np.array([[4, 5, 6], [4, 6, 7]]), np.array([[4, 5, 7], [5, 6, 7]])
        tips = np.concatenate([CORNERS, [[0.5, 0.5, 2.0]]])
        rng = np.random.default_rng(1)
        for order in [np.arange(9), np.r_[:6, 7, 6, 8], *(rng.permutation(9) for _ in range(10))]:
            nodes = tips[np.argsort(order)]     # the node order[k] stands at corner k
            hexa = (1, "HEX8", order[None, :8])
            for lid in halves:
                with self.subTest(order=order.tolist(), lid=lid[0].tolist()):
                    triangles, block, names = self.mesh(nodes, [hexa, (2, "TRISHELL3", order[lid])], ["box", "lid"])
                    self.assertEqual((names, np.bincount(block).tolist()), (("box", "lid"), [10, 2]))
                    self.assertAlmostEqual(area(triangles), 6.0)
                    np.testing.assert_allclose(triangles[block == 1][..., 2], 1.0)
                    # Two solids that meet there have no skin between them, whatever they are made of.
                    tets = order[np.c_[lid, [8, 8]]]
                    triangles = self.mesh(nodes, [hexa, (2, "TETRA4", tets)])[0]
                    self.assertAlmostEqual(volume(triangles), 4.0 / 3.0)
                    self.assertAlmostEqual(area(triangles), 5.0 + np.sqrt(5.0))
                    # A quad on two tets gives them its material.
                    triangles, block, _names = self.mesh(nodes, [(1, "TETRA4", tets), (2, "SHELL4", order[None, 4:8])])
                    self.assertEqual(np.bincount(block).tolist(), [4, 2])
                    self.assertAlmostEqual(area(triangles), 1.0 + np.sqrt(5.0))
                    # The two halves can have two materials, but not one of them and the whole.
                    parts = [(k, "TRISHELL3", order[half][None]) for k, half in enumerate(lid, 2)]
                    self.assertEqual(np.bincount(self.mesh(nodes, [hexa, *parts])[1]).tolist(), [10, 1, 1])
                    with self.assertRaisesRegex(ValueError, "the blocks Block 4 and Block 2 hold the same surface"):
                        self.mesh(nodes, [parts[0], (4, "SHELL4", order[None, 4:8])])

    def test_triangles_and_solids_written_with_a_node_twice(self):
        """Cubit can write a triangle as a quad, and a tetra as a hex, with nodes repeated."""
        quads = np.concatenate([QUADS, TOP[:, [0, 1, 2, 2]]])
        triangles, block, _names = self.mesh(CORNERS, [(1, "SHELL4", quads)])
        self.assertEqual(len(triangles), 12)
        self.assertAlmostEqual(volume(triangles), 1.0)
        tetra = [0, 1, 3, 3, 4, 4, 4, 4]
        for name, blocks, size, sides in (
                ("one", [(1, "HEX8", [tetra])], 1.0 / 6.0, 4),
                # They meet at the side of the nodes 0, 1, 3; the second one lies below it.
                ("beside a tetra", [(1, "HEX8", [tetra]), (2, "TETRA4", [[1, 0, 3, 8]])], 1.0 / 3.0, 6)):
            with self.subTest(name):
                found = self.mesh(np.concatenate([CORNERS, [[0.0, 0.0, -1.0]]]), blocks)[0]
                self.assertEqual(len(found), sides)
                self.assertAlmostEqual(volume(found), size)

    def test_curved_elements_keep_their_curve(self):
        """Nodes between the corners are used; here they lie on a sphere of radius 1."""
        edges = {  # the corners that each further node lies between, counted from 1
            "TETRA10": "12 23 31 14 24 34", "WEDGE15": "12 23 31 14 25 36 45 56 64",
            "HEX20": "12 23 34 41 15 26 37 48 56 67 78 85", "PYRAMID13": "12 23 34 41 15 25 35 45"}
        ball = lambda points: points / np.linalg.norm(points, axis=1)[:, None]
        cube = ball(CORNERS - 0.5)
        corners = {
            "TETRA10": ball(np.array([[1, 1, 1], [-1, 1, -1], [1, -1, -1], [-1, -1, 1]], float)),
            "WEDGE15": ball(np.array([[np.cos(t), np.sin(t), z] for z in (-0.7, 0.7)
                                      for t in np.radians([0, 120, 240])])),
            "HEX20": cube, "PYRAMID13": np.concatenate([cube[:4], [[0.0, 0.0, 1.0]]])}
        for kind, between in edges.items():
            with self.subTest(kind):
                nodes = corners[kind]
                middles = ball(np.array([nodes[int(a) - 1] + nodes[int(b) - 1] for a, b in between.split()]))
                curved = np.concatenate([nodes, middles])
                found = self.mesh(curved, [(1, kind, [range(len(curved))])])[0]
                coarse = self.mesh(curved, [(1, kind, [range(len(nodes))])])[0]
                np.testing.assert_allclose(np.linalg.norm(found, axis=2), 1.0)
                # Further nodes, here one in the middle of the body, change nothing.
                more = np.concatenate([curved, [[0.0, 0.0, 0.0]]])
                np.testing.assert_array_equal(
                    self.mesh(more, [(1, kind[:-2], [range(len(more))])])[0], found)
                self.assertGreater(volume(found), 1.3 * volume(coarse))
                self.assertGreater(volume(coarse), 0.0)
        # The same for shells: a dome over a triangle, over a quad and one with a middle node.
        for kind, corner, between, middle in (("TRI6", [0, 1, 2], "12 23 31", False),
                                              ("SHELL8", [0, 1, 2, 3], "12 23 34 41", False),
                                              ("SHELL9", [0, 1, 2, 3], "12 23 34 41", True)):
            with self.subTest(kind):
                nodes = cube[corner]
                points = [nodes, ball(np.array([nodes[int(a) - 1] + nodes[int(b) - 1]
                                                for a, b in between.split()]))]
                points += [ball(nodes.sum(axis=0)[None])] if middle else []
                points = np.concatenate(points)
                found = self.mesh(points, [(1, kind, [range(len(points))])])[0]
                flat = self.mesh(points, [(1, kind[:-1], [range(len(nodes))])])[0]
                self.assertEqual(len(found), {"TRI6": 4, "SHELL8": 6, "SHELL9": 8}[kind])
                self.assertEqual(np.sign(volume(found)), np.sign(volume(flat)))
                self.assertGreater(area(found), 1.05 * area(flat))
                used = np.unique(np.round(found.reshape(-1, 3), 9), axis=0)
                self.assertEqual(len(used), len(points))

    def test_what_is_wrong_with_a_file(self):
        cases = {
            "holds no surface": [(1, "BAR2", [[0, 1]])],
            "a node that the file does not hold": [(1, "TRI3", [[0, 1, 8]])],
            "type NSIDED with 5 nodes": [(1, "NSIDED", [[0, 1, 2, 3, 4]])],
            "the blocks Block 1 and Block 3 hold the same surface": [
                (1, "SHELL4", QUADS), (2, "TRISHELL3", TOP), (3, "SHELL4", QUADS[2:3, ::-1])],
        }
        for text, blocks in cases.items():
            with self.subTest(text), self.assertRaisesRegex(ValueError, text):
                self.mesh(CORNERS, blocks)
        with netcdf_file(str(self.dir / "flat.e"), "w") as file:
            file.createDimension("num_nodes", 3)
            for name in ("coordx", "coordy"):
                file.createVariable(name, "d", ("num_nodes",))[:] = 0.0
        with self.assertRaisesRegex(ValueError, "type TRISHELL3 or SHELL4, or .* \"dimension 3\""):
            read_surface_blocks(self.dir / "flat.e")
        whole = self.stored(LARGE).read_bytes()
        for text, data in (("is damaged or not complete", whole[:900]), ("not an Exodus II file", b"solid x"),
                           ("stored with 64-bit numbers", b"CDF\x05" + whole[4:])):
            (self.dir / "bad.e").write_bytes(data)
            with self.subTest(text), self.assertRaisesRegex(ValueError, text):
                read_surface_blocks(self.dir / "bad.e")


class Facet(SurfaceFile):
    CUBIT = "8 7\n" + "".join(f"{i} {x:g} {y:g} {z:g}\n" for i, (x, y, z) in enumerate(CORNERS, 1)) + "".join(
        f"{i} {' '.join(str(node + 1) for node in nodes)}\n" for i, nodes in enumerate([*QUADS, *TOP], 1))

    @staticmethod
    def with_materials(*pieces):
        """The form that starts with FACET FILE: each piece a (name, nodes, material number)."""
        points = "\n".join("%g %g %g" % tuple(corner) for corner in CORNERS)
        text = f"FACET FILE V3.0\n1\nbox\n0\n8 0 0\n{points}\n{len(pieces)}\n"
        for name, nodes, material in pieces:
            text += f"{name}\n{len(nodes)} {len(nodes[0])}\n" + "".join(
                f"{' '.join(str(node + 1) for node in row)} {material} 1\n" for row in nodes)
        return text

    def read(self, text, name="box.facet"):
        (self.dir / name).write_text(text)
        return read_surface_blocks(self.dir / name)

    def test_the_facets_that_cubit_exports(self):
        for name in ("box.facet", "box.fac"):
            triangles, block, names = self.read(self.CUBIT, name)
            self.assertEqual((names, set(block)), (("",), {0}))
            self.assertAlmostEqual(volume(triangles), 1.0)

    def test_facets_with_materials_or_parts(self):
        for materials, wanted in (((0, 4), ("Material 0", "Material 4")), ((2, 2), ("sides", "lid"))):
            triangles, block, names = self.read(self.with_materials(
                ("sides", QUADS, materials[0]), ("lid", TOP, materials[1])))
            self.assertEqual((names, np.bincount(block).tolist()), (wanted, [10, 2]))
            self.assertAlmostEqual(volume(triangles), 1.0)

    def test_what_is_wrong_with_a_file(self):
        good = self.with_materials(("sides", QUADS, 0))
        for text, data in (("is to be mirrored on reading", good.replace("box\n0\n", "box\n1\n")),
                           ("the file ends before the facets", good[:-12]),
                           ("a point that the file does not hold", good.replace("8 0 0\n0 0 0\n", "7 0 0\n")),
                           ("facets need 3 or 4 corners, not 5", good.replace("5 4\n", "5 5\n"))):
            with self.subTest(text), self.assertRaisesRegex(ValueError, text):
                self.read(data)


if __name__ == "__main__":
    unittest.main()
