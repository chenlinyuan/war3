from __future__ import annotations

import math
import struct
import sys
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import scale_frostmourne_ground_model as SCALE  # noqa: E402
from doctor.models import mdxdeep  # noqa: E402
from doctor.models import mdxgroups  # noqa: E402
from doctor.models import mdxnodes as MN  # noqa: E402
from doctor.viewers.map_files import model_info  # noqa: E402


ORIGINAL_MIN = (-6.322143077850342, -9.196507453918457, -31.68191146850586)
ORIGINAL_MAX = (6.421641826629639, 27.26526641845703, 94.88510131835938)
ORIGINAL_MODL_EXTENTS = (
    50.848201751708984,
    -18.326000213623047,
    -4.826449871063232,
    -13.866900444030762,
    79.03160095214844,
    4.826449871063232,
    13.890700340270996,
)
ORIGINAL_SEQUENCE_EXTENTS = (
    63.37409973144531,
    -11.715100288391113,
    -53.825401306152344,
    -53.518699645996094,
    113.62000274658203,
    53.3119010925293,
    53.61899948120117,
)
ORIGINAL_PIVOTS = (
    (-18.326000213623047, 0.0, 0.011767500080168247),
    (45.0, 0.0, 0.0),
    (5.0, 0.0, 0.0),
    (45.0, 0.0, 0.0),
    (0.0, 10.0, 58.0),
    (0.0, 10.0, 60.0),
    (0.0, 0.0, 0.0),
    (0.0, 0.0, 0.0),
)


class FrostmourneGroundScaleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.path = (
            ROOT
            / "heroes"
            / "frostmourne"
            / "assets"
            / "Frostmourne.mdx"
        )
        cls.data = cls.path.read_bytes()
        cls.chunks = MN.parse_chunks(cls.data)

    def assertFloatTupleAlmostEqual(
        self,
        actual: tuple[float, ...],
        expected: tuple[float, ...],
    ) -> None:
        self.assertEqual(len(actual), len(expected))
        for left, right in zip(actual, expected):
            self.assertTrue(
                math.isclose(left, right, rel_tol=1e-5, abs_tol=1e-4),
                (left, right),
            )

    def test_mist_reverted_and_sword_is_scaled_to_1_5(self) -> None:
        info = model_info(self.data, None)
        self.assertEqual(info["version"], 800)
        self.assertIsNone(info["problem"])
        self.assertEqual(info["geosets"], 5)
        self.assertEqual(info["vertices"], 1738)
        self.assertEqual(info["materials"], 4)
        self.assertEqual(info["nodes"]["bones"], 4)
        self.assertEqual(info["nodes"]["particle emitters 2"], 4)
        self.assertEqual(len(info["textures"]), 3)
        self.assertNotIn(
            b"BlizParticle05 IcyMist",
            self.data,
        )
        self.assertNotIn(
            b"ReplaceableTextures\\Weather\\Clouds8x8.blp",
            self.data,
        )
        self.assertEqual(self.data.count(b"KGRT"), 1)

        vertices = []
        geos = next(body for tag, body in self.chunks if tag == b"GEOS")
        for raw in MN.split_geosets(geos):
            full = mdxgroups.geoset_full(raw)
            vertices.extend(
                zip(
                    full["vrtx"][0::3],
                    full["vrtx"][1::3],
                    full["vrtx"][2::3],
                )
            )
        minimum = tuple(min(point[i] for point in vertices) for i in range(3))
        maximum = tuple(max(point[i] for point in vertices) for i in range(3))
        self.assertFloatTupleAlmostEqual(
            minimum,
            tuple(value * 1.5 for value in ORIGINAL_MIN),
        )
        self.assertFloatTupleAlmostEqual(
            maximum,
            tuple(value * 1.5 for value in ORIGINAL_MAX),
        )
        self.assertAlmostEqual(
            SCALE._model_z_span(self.data),
            SCALE.ORIGINAL_Z_SPAN * 1.5,
            places=4,
        )

        pivots_body = next(
            body for tag, body in self.chunks if tag == b"PIVT"
        )
        pivots = tuple(
            struct.unpack_from("<3f", pivots_body, index * 12)
            for index in range(len(pivots_body) // 12)
        )
        self.assertEqual(len(pivots), len(ORIGINAL_PIVOTS))
        for actual, original in zip(pivots, ORIGINAL_PIVOTS):
            self.assertFloatTupleAlmostEqual(
                actual,
                tuple(value * 1.5 for value in original),
            )

        modl = next(body for tag, body in self.chunks if tag == b"MODL")
        self.assertFloatTupleAlmostEqual(
            struct.unpack_from("<7f", modl, 340),
            tuple(value * 1.5 for value in ORIGINAL_MODL_EXTENTS),
        )
        sequences = next(body for tag, body in self.chunks if tag == b"SEQS")
        self.assertFloatTupleAlmostEqual(
            struct.unpack_from("<7f", sequences, 104),
            tuple(value * 1.5 for value in ORIGINAL_SEQUENCE_EXTENTS),
        )

        pre2 = next(body for tag, body in self.chunks if tag == b"PRE2")
        entries = list(MN.iter_entries(b"PRE2", pre2))
        self.assertEqual(len(entries), 4)
        fixed = entries[0][2] + 96
        values = struct.unpack_from("<8f", pre2, fixed)
        self.assertFloatTupleAlmostEqual(
            (values[0], values[3], values[6], values[7]),
            (30.0, 30.0, 15.0, 15.0),
        )
        self.assertFloatTupleAlmostEqual(
            struct.unpack_from("<3f", pre2, fixed + 95),
            (15.0, 7.5, 3.0),
        )
        self.assertEqual(mdxdeep.deep(self.data)["geo_issues"], [])

    def test_generator_is_idempotent(self) -> None:
        self.assertEqual(SCALE.patch_model(self.data), self.data)


if __name__ == "__main__":
    unittest.main()
