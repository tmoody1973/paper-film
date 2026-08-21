import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import captions
from PIL import Image

class Captions(unittest.TestCase):
    def test_renders_one_png_per_line_with_text_pixels(self):
        out = Path(tempfile.mkdtemp())
        files = captions.render(["A fox wakes.", "It walks to the river."], out)
        self.assertEqual([f.name for f in files], ["cap_01.png", "cap_02.png"])
        im = Image.open(files[0]); self.assertEqual(im.size, (1920, 1080)); self.assertEqual(im.mode, "RGBA")
        self.assertGreater(im.getpixel((960, 1000))[3], 0)
        self.assertEqual(im.getpixel((960, 100))[3], 0)

if __name__ == "__main__":
    unittest.main()
