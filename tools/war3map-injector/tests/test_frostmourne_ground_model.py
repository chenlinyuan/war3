from __future__ import annotations

import struct
import sys
import unittest
from pathlib import Path


INJECTOR = Path(__file__).resolve().parents[1]
ROOT = INJECTOR.parents[1]
DOCTOR = ROOT / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"
sys.path.insert(0, str(INJECTOR))
sys.path.insert(0, str(DOCTOR))

import build_frostmourne_ground_model as BUILD  # noqa: E402
from doctor.data import objects  # noqa: E402
from doctor.models import mdxdeep  # noqa: E402
from doctor.models import mdxgroups  # noqa: E402
from doctor.models import mdxnodes as MN  # noqa: E402
from doctor.viewers.map_files import model_info  # noqa: E402


class FrostmourneGroundModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.base = BUILD.DEFAULT_BASE.read_bytes()
        cls.halo = BUILD.DEFAULT_HALO.read_bytes()
        cls.output = BUILD.DEFAULT_OUTPUT.read_bytes()
        cls.chunks = MN.parse_chunks(cls.output)

    def test_generated_model_is_current_and_idempotent(self) -> None:
        self.assertEqual(
            BUILD.build_model(self.base, self.halo),
            self.output,
        )

    def test_model_keeps_sword_and_adds_one_aura_plane(self) -> None:
        info = model_info(self.output, None)
        self.assertEqual(info["version"], 800)
        self.assertIsNone(info["problem"])
        self.assertEqual(info["geosets"], 6)
        self.assertEqual(info["vertices"], 1742)
        self.assertEqual(info["materials"], 5)
        self.assertEqual(
            info["textures"][-1]["path"],
            r"Textures\AuraRune8.blp",
        )
        self.assertEqual(info["nodes"]["bones"], 4)
        self.assertEqual(info["nodes"]["particle emitters 2"], 4)

        deep = mdxdeep.deep(self.output)
        self.assertEqual(deep["nodes"], 8)
        self.assertEqual(deep["pivots"], 8)
        self.assertEqual(deep["bad_parent"], 0)
        self.assertEqual(deep["parent_cycles"], 0)
        self.assertEqual(deep["geo_issues"], ["g5:unselectable"])
        self.assertEqual(deep["bone_bad_geosetId"], 0)
        self.assertEqual(deep["bone_bad_geosetAnimId"], 0)

    def test_halo_geometry_is_scaled_and_sword_geometry_is_unchanged(self) -> None:
        base_geosets = MN.split_geosets(
            next(
                body for tag, body in MN.parse_chunks(self.base)
                if tag == b"GEOS"
            )
        )
        halo_geosets = MN.split_geosets(
            next(
                body for tag, body in MN.parse_chunks(self.halo)
                if tag == b"GEOS"
            )
        )
        output_geosets = MN.split_geosets(
            next(body for tag, body in self.chunks if tag == b"GEOS")
        )
        self.assertEqual(
            [bytes(value) for value in output_geosets[:len(base_geosets)]],
            [bytes(value) for value in base_geosets],
        )
        for output, source in zip(
            output_geosets[len(base_geosets):],
            [
                halo_geosets[index]
                for index in BUILD.HALO_GEOSET_IDS
            ],
        ):
            actual = mdxgroups.geoset_full(output)["vrtx"]
            expected = mdxgroups.geoset_full(source)["vrtx"]
            for left, right in zip(actual, expected):
                self.assertAlmostEqual(
                    left,
                    right * BUILD.HALO_SCALE,
                    places=5,
                )

    def test_aura_is_static_and_bound_to_existing_sword_bone(self) -> None:
        self.assertNotIn(
            b"GLBS",
            [bytes(tag) for tag, _body in self.chunks],
        )
        geosets = MN.split_geosets(
            next(body for tag, body in self.chunks if tag == b"GEOS")
        )
        self.assertEqual(
            mdxgroups.geoset_full(geosets[-1])["groups"],
            [(0,)],
        )

    def test_aura_plane_is_horizontal_unshaded_and_fully_mapped(self) -> None:
        geosets = MN.split_geosets(
            next(body for tag, body in self.chunks if tag == b"GEOS")
        )
        full = mdxgroups.geoset_full(geosets[-1])
        vertices = full["vrtx"]
        normals = full["nrms"]
        uvs = [
            value
            for uv in full["uvs"]
            for value in uv
        ]
        z_values = vertices[2::3]
        self.assertLess(max(z_values) - min(z_values), 1e-4)
        for offset in range(0, len(normals), 3):
            self.assertAlmostEqual(normals[offset], 0.0, places=6)
            self.assertAlmostEqual(normals[offset + 1], 0.0, places=6)
            self.assertAlmostEqual(normals[offset + 2], 1.0, places=6)
        self.assertAlmostEqual(min(uvs), 0.0005, places=3)
        self.assertAlmostEqual(max(uvs), 0.9995, places=3)

        materials = BUILD._split_entries(
            next(body for tag, body in self.chunks if tag == b"MTLS")
        )
        material = materials[-1]
        self.assertEqual(struct.unpack_from("<I", material, 16)[0], 1)
        layer_size = struct.unpack_from("<I", material, 20)[0]
        self.assertEqual(layer_size, 28)
        self.assertEqual(struct.unpack_from("<I", material, 24)[0], 4)
        self.assertEqual(struct.unpack_from("<I", material, 28)[0], 1)
        self.assertEqual(struct.unpack_from("<I", material, 32)[0], 3)
        self.assertEqual(struct.unpack_from("<f", material, 44)[0], 1.0)

    def test_aura_geoset_animation_removes_zero_alpha_track(self) -> None:
        entries = BUILD._split_entries(
            next(body for tag, body in self.chunks if tag == b"GEOA")
        )
        entry = entries[-1]
        self.assertEqual(len(entry), 28)
        self.assertEqual(struct.unpack_from("<I", entry, 0)[0], 28)
        self.assertEqual(struct.unpack_from("<f", entry, 4)[0], 1.0)
        self.assertEqual(struct.unpack_from("<I", entry, 8)[0], 2)
        color = struct.unpack_from("<3f", entry, 12)
        for actual, expected in zip(color, BUILD.HALO_COLORS[8]):
            self.assertAlmostEqual(actual, expected, places=6)
        self.assertEqual(struct.unpack_from("<I", entry, 24)[0], 5)
        self.assertNotIn(b"KGAO", entry)
        self.assertNotIn(b"KGAC", entry)

    def test_full_frostmourne_item_uses_bound_ground_model(self) -> None:
        path = ROOT / "heroes" / "frostmourne" / "item.w3t"
        _version, entries, _consumed = objects.read_objects_bytes(
            path.read_bytes(),
            False,
            str(path),
            with_end=True,
        )
        item = next(
            entry
            for entry in entries
            if entry[2].rstrip("\0") == "I105"
        )
        fields = {mod[0]: mod[4] for mod in item[3]}
        self.assertEqual(
            fields["ifil"],
            b"war3campImported\\FrostmourneAuraBuiltInBlue.mdx",
        )


if __name__ == "__main__":
    unittest.main()
