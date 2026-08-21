import json, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import assemble, captions

def mk_clip(path, color, secs):
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"color=c={color}:s=640x360:d={secs}:r=30",
                    "-c:v","libx264","-pix_fmt","yuv420p",str(path)], check=True)
def mk_tone(path, secs):
    subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",f"sine=frequency=440:duration={secs}",
                    "-c:a","libmp3lame",str(path)], check=True)
def duration(path):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(path)],
                                capture_output=True,text=True).stdout.strip())

class Assemble(unittest.TestCase):
    def test_stitches_beats_with_audio_and_captions(self):
        work = Path(tempfile.mkdtemp())
        (work/"beats").mkdir(); (work/"narration").mkdir()
        plan = {"beats":[{"id":1,"narration":"one","clip_seconds":4,"start":0},
                         {"id":2,"narration":"two","clip_seconds":4,"start":4}],"total_seconds":8}
        json.dump(plan, open(work/"plan.json","w"))
        mk_clip(work/"beats/01.mp4","red",5); mk_clip(work/"beats/02.mp4","blue",4)
        mk_tone(work/"narration/01.mp3",2); mk_tone(work/"narration/02.mp3",2); mk_tone(work/"music.mp3",8)
        captions.render(["one","two"], work/"captions", size=(640,360))
        out = assemble.assemble(work, size=(640,360))
        self.assertTrue(out.exists())
        self.assertAlmostEqual(duration(out), 8.0, delta=0.3)
        streams = subprocess.run(["ffprobe","-v","error","-show_entries","stream=codec_type","-of","csv=p=0",str(out)],
                                 capture_output=True,text=True).stdout
        self.assertIn("video", streams); self.assertIn("audio", streams)

    def test_assembles_without_music_or_narration(self):
        work = Path(tempfile.mkdtemp()); (work/"beats").mkdir()
        json.dump({"beats":[{"id":1,"narration":"x","clip_seconds":4,"start":0}],"total_seconds":4}, open(work/"plan.json","w"))
        mk_clip(work/"beats/01.mp4","green",4)
        out = assemble.assemble(work, size=(640,360), captions_on=False)
        self.assertAlmostEqual(duration(out), 4.0, delta=0.3)

if __name__ == "__main__":
    unittest.main()
