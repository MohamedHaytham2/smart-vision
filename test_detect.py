import unittest

import bench
import detect
import scenes


class DetectTests(unittest.TestCase):
    def test_every_shape_in_a_clean_scene_is_found(self):
        pixels, truth = scenes.make(7, noise=0, overlap=0.0)
        found = detect.detect(pixels)
        self.assertEqual(len(found), len(truth))
        for t in truth:
            best = max(bench.iou(t["box"], f["box"]) for f in found)
            self.assertGreaterEqual(best, 0.5)

    def test_shape_names_match_on_clean_scenes(self):
        for seed in range(1, 6):
            pixels, truth = scenes.make(seed, noise=0, overlap=0.0)
            found = detect.detect(pixels)
            for t in truth:
                match = [f for f in found if bench.iou(t["box"], f["box"]) >= 0.5]
                self.assertTrue(match, "shape missing on seed %d" % seed)
                self.assertEqual(match[0]["label"], t["label"], "seed %d" % seed)

    def test_fill_ratio_naming(self):
        self.assertEqual(detect.name_shape({"box": [0, 0, 10, 10], "area": 100}), "rect")
        self.assertEqual(detect.name_shape({"box": [0, 0, 10, 10], "area": 78}), "circle")
        self.assertEqual(detect.name_shape({"box": [0, 0, 10, 10], "area": 50}), "triangle")

    def test_noise_floor_drops_tiny_regions(self):
        self.assertGreater(detect.MIN_AREA, 100)

    def test_iou_is_symmetric_and_bounded(self):
        a = [0, 0, 10, 10]
        b = [5, 5, 10, 10]
        self.assertAlmostEqual(bench.iou(a, b), bench.iou(b, a))
        self.assertLessEqual(bench.iou(a, b), 1.0)
        self.assertEqual(bench.iou(a, [100, 100, 5, 5]), 0.0)


if __name__ == "__main__":
    unittest.main()
